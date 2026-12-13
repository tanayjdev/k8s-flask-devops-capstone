#!/usr/bin/env bash
# Usage: VAULT_ADMIN_TOKEN=... APP_PORT=5000 VMOD=vault_secrets LAB_IMAGE=flask-capstone:vault-lab \
#        scripts/vault-validation-tests.sh [auth|availability|all]      (run from the repo root)
# LAB ONLY. Seeds non-production data, runs short-lived probe pods that use the app's own client code and,
# for the availability phase, temporarily detaches the vault Service from its pod. Prints no secret values,
# JWTs or tokens. Cleans up on exit, including on failure.
set -uo pipefail
CTX=${KCTX:-kind-vault-lab}; NS=${VAULT_NS:-vault}; APP_NS=${APP_NS:-flask-app}
INTRUDER_NS=vault-intruder; LP=${LOCAL_PORT:-18081}; PHASE=${1:-all}
: "${VAULT_ADMIN_TOKEN:?set VAULT_ADMIN_TOKEN}" "${APP_PORT:?set APP_PORT}" "${VMOD:?set VMOD}" "${LAB_IMAGE:?set LAB_IMAGE}"
case "$PHASE" in auth|availability|all) ;; *) echo "usage: $0 [auth|availability|all]"; exit 2 ;; esac
K="kubectl --context ${CTX}"
npass=0; nfail=0
ok()     { echo "PASS  $1"; npass=$((npass+1)); }
bad()    { echo "FAIL  $1"; nfail=$((nfail+1)); }
chk()    { local n=$1; shift; if "$@" >/dev/null 2>&1; then ok "$n"; else bad "$n"; fi; }
expect() { if [ "$3" = "$2" ]; then ok "$1 -> $3"; else bad "$1 (expected $2, got $3)"; fi; }

vault()    { $K -n "$NS" exec -i vault-0 -c vault -- env VAULT_ADDR=http://127.0.0.1:8200 VAULT_TOKEN="$VAULT_ADMIN_TOKEN" vault "$@"; }
vault_ni() { vault "$@" </dev/null; }
seed()     { printf %s "$2" | vault kv put "secret/$1" - >/dev/null 2>&1; }

APPLOG=/tmp/dec-d14-applogs.txt; : > "$APPLOG"
ORIG_SEL=""; STALE_SET=0
LIVE=$(vault_ni kv get -field=demo_token secret/flask-app/config 2>/dev/null)
[ -n "$LIVE" ] || { echo "FAIL  cannot read secret/flask-app/config as admin (Vault restarted? re-run the setup script and store the secret)"; exit 1; }
LIVE_SHA=$(printf %s "$LIVE" | sha256sum | cut -d' ' -f1)

break_vault()    { $K -n "$NS" patch svc vault --type merge -p '{"spec":{"selector":{"app.kubernetes.io/name":"vault-down"}}}' >/dev/null; }
restore_vault()  { [ -n "$ORIG_SEL" ] && $K -n "$NS" patch svc vault --type merge -p "{\"spec\":{\"selector\":{\"app.kubernetes.io/name\":\"${ORIG_SEL}\"}}}" >/dev/null; }
wait_endpoints() { local i; for i in $(seq 1 40); do [ -n "$($K -n "$NS" get endpoints vault -o jsonpath='{.subsets[0].addresses[0].ip}' 2>/dev/null)" ] && { sleep 2; return 0; }; sleep 1; done; return 1; }

cleanup() {
  restore_vault 2>/dev/null
  [ "$STALE_SET" = 1 ] && $K -n "$APP_NS" set env deploy/flask-app VAULT_STALE_GRACE_SECONDS- >/dev/null 2>&1
  $K delete pod --all-namespaces -l purpose=vault-validation --ignore-not-found --wait=false >/dev/null 2>&1
  $K delete ns "$INTRUDER_NS" --ignore-not-found --wait=false >/dev/null 2>&1
  for p in other-app/config flask-app/keyless flask-app/nested flask-app/empty flask-app/deleted; do
    vault_ni kv metadata delete "secret/$p" >/dev/null 2>&1
  done
}
trap cleanup EXIT

probe() {  # name namespace serviceaccount audience|- path   ->  prints exactly one result word
  local name=$1 ns=$2 sa=$3 aud=$4 path=$5 phase="" i logs out
  {
    cat <<YAML
apiVersion: v1
kind: Pod
metadata:
  name: ${name}
  namespace: ${ns}
  labels: {purpose: vault-validation}
spec:
  restartPolicy: Never
  serviceAccountName: ${sa}
  automountServiceAccountToken: false
  containers:
    - name: probe
      image: ${LAB_IMAGE}
      imagePullPolicy: Never
      command: ["python", "-m", "${VMOD}", "--key", "demo_token", "--expect-sha256", "${LIVE_SHA}", "--path", "${path}"]
      env:
        - {name: PYTHONUNBUFFERED, value: "1"}
        - {name: VAULT_ADDR, value: "http://vault.vault.svc.cluster.local:8200"}
        - {name: VAULT_ALLOW_INSECURE_HTTP, value: "true"}
        - {name: VAULT_ROLE, value: "flask-app"}
        - {name: VAULT_TIMEOUT_SECONDS, value: "3"}
      securityContext:
        allowPrivilegeEscalation: false
        capabilities: {drop: ["ALL"]}
        seccompProfile: {type: RuntimeDefault}
YAML
    if [ "$aud" != "-" ]; then
      cat <<YAML
      volumeMounts:
        - {name: vault-token, mountPath: /var/run/secrets/vault, readOnly: true}
  volumes:
    - name: vault-token
      projected:
        sources:
          - serviceAccountToken: {path: token, audience: ${aud}, expirationSeconds: 600}
YAML
    fi
  } | $K apply -f - >/dev/null 2>&1 || { echo "APPLY_FAILED"; return; }
  for i in $(seq 1 90); do
    phase=$($K -n "$ns" get pod "$name" -o jsonpath='{.status.phase}' 2>/dev/null)
    case "$phase" in Succeeded|Failed) break ;; esac
    sleep 1
  done
  logs=$($K -n "$ns" logs "$name" 2>&1)
  printf '%s\n' "$logs" >> "$APPLOG"
  out=$(grep -E '^(MATCH|MISMATCH|ERROR:[a-z_]+)$' <<<"$logs" | tail -1)
  $K -n "$ns" delete pod "$name" --wait=true --timeout=30s >/dev/null 2>&1
  echo "${out:-NO_RESULT}"
}

no_probe_pods() { [ -z "$($K get pod --all-namespaces -l purpose=vault-validation -o name 2>/dev/null)" ]; }

phase_auth() {
  echo "--- seed non-production validation data ---"
  $K create ns "$INTRUDER_NS" --dry-run=client -o yaml | $K apply -f - >/dev/null
  $K -n "$INTRUDER_NS" create sa flask-app --dry-run=client -o yaml | $K apply -f - >/dev/null
  seed other-app/config  '{"demo_token":"other-app-lab-value"}'
  seed flask-app/keyless '{"other_key":"lab-value"}'
  seed flask-app/nested  '{"demo_token":{"nested":"lab-value"}}'
  seed flask-app/empty   '{"demo_token":""}'
  seed flask-app/deleted '{"demo_token":"lab-value"}'
  vault_ni kv delete secret/flask-app/deleted >/dev/null 2>&1

  echo "--- identity ---"
  expect "S1  authorized ServiceAccount reads flask-app/config"            MATCH                     "$(probe p-s1 "$APP_NS" flask-app vault flask-app/config)"
  expect "S2  default ServiceAccount, correct audience"                    ERROR:auth_denied         "$(probe p-s2 "$APP_NS" default vault flask-app/config)"
  expect "S3  ServiceAccount named flask-app in another namespace"         ERROR:auth_denied         "$(probe p-s3 "$INTRUDER_NS" flask-app vault flask-app/config)"
  expect "S4  correct ServiceAccount, wrong audience"                      ERROR:auth_denied         "$(probe p-s4 "$APP_NS" flask-app not-vault flask-app/config)"
  expect "S5  correct ServiceAccount, no token mounted"                    ERROR:jwt_unavailable     "$(probe p-s5 "$APP_NS" flask-app - flask-app/config)"

  echo "--- authorization and path handling ---"
  expect "S6  path outside the policy (exists in Vault)"                   ERROR:permission_denied   "$(probe p-s6 "$APP_NS" flask-app vault other-app/config)"
  expect "S7  path containing .."                                          ERROR:config_invalid_path "$(probe p-s7 "$APP_NS" flask-app vault flask-app/../other-app/config)"

  echo "--- missing and invalid secrets ---"
  expect "S8  path that does not exist"                                    ERROR:secret_missing      "$(probe p-s8 "$APP_NS" flask-app vault flask-app/does-not-exist)"
  expect "S9  soft-deleted secret"                                         ERROR:secret_missing      "$(probe p-s9 "$APP_NS" flask-app vault flask-app/deleted)"
  expect "S10 key absent from an existing secret"                          ERROR:key_missing         "$(probe p-s10 "$APP_NS" flask-app vault flask-app/keyless)"
  expect "S11 non-string (nested object) value"                            ERROR:secret_invalid      "$(probe p-s11 "$APP_NS" flask-app vault flask-app/nested)"
  expect "S12 empty value"                                                 ERROR:secret_invalid      "$(probe p-s12 "$APP_NS" flask-app vault flask-app/empty)"
  chk    "S13 no probe pods left behind" no_probe_pods
}

newest_pod()   { $K -n "$APP_NS" get pod -l app=flask-app --sort-by=.metadata.creationTimestamp -o jsonpath='{.items[-1:].metadata.name}' 2>/dev/null; }
app_status() {  # sets CODE and BODY from /vault/status of the newest app pod (one request, one port-forward)
  local pod pf i resp
  pod=$(newest_pod)
  $K -n "$APP_NS" port-forward --address 127.0.0.1 "$pod" "${LP}:${APP_PORT}" >/dev/null 2>&1 &
  pf=$!
  for i in $(seq 1 30); do (echo >"/dev/tcp/127.0.0.1/${LP}") 2>/dev/null && break; sleep 0.3; done
  resp=$(curl -s -m 8 -w '\n%{http_code}' "http://127.0.0.1:${LP}/vault/status")
  kill "$pf" 2>/dev/null; wait "$pf" 2>/dev/null
  CODE=${resp##*$'\n'}; BODY=${resp%$'\n'*}
}
code_is()            { [ "$CODE" = "$1" ]; }
body_is()            { jq -e "$1" <<<"$BODY" >/dev/null 2>&1; }
status_ok()          { code_is 200 && body_is '.ok==true'; }
status_unreachable() { code_is 503 && body_is '.ok==false and .error=="vault_unreachable"'; }
status_stale_served(){ code_is 200 && body_is '.ok==true and .loaded_age_seconds>5'; }
logs_have()          { $K -n "$APP_NS" logs "$(newest_pod)" 2>&1 | grep -q -- "$1"; }
capture_logs()       { $K -n "$APP_NS" logs "$(newest_pod)" >> "$APPLOG" 2>&1; }
pod_stable()         { [ "$($K -n "$APP_NS" get pod "$POD0" -o jsonpath='{.status.containerStatuses[0].restartCount}')" = "$RESTARTS0" ] \
                       && [ "$($K -n "$APP_NS" get pod "$POD0" -o jsonpath='{.status.containerStatuses[0].ready}')" = true ]; }
same_pod_ok()        { status_ok && [ "$(newest_pod)" = "$POD0" ]; }
selector_restored()  { [ "$($K -n "$NS" get svc vault -o jsonpath='{.spec.selector.app\.kubernetes\.io/name}')" = "$ORIG_SEL" ]; }
no_stale_env()       { [ -z "$($K -n "$APP_NS" get deploy flask-app -o json | jq -r '.spec.template.spec.containers[0].env[]?|select(.name=="VAULT_STALE_GRACE_SECONDS")|.name')" ]; }

phase_availability() {
  ORIG_SEL=$($K -n "$NS" get svc vault -o jsonpath='{.spec.selector.app\.kubernetes\.io/name}' 2>/dev/null)
  [ -n "$ORIG_SEL" ] || { bad "cannot read the vault Service selector"; return; }
  $K -n "$APP_NS" rollout status deploy/flask-app --timeout=120s >/dev/null 2>&1

  echo "--- A. healthy baseline ---"
  app_status
  chk "A1  app reads the secret (HTTP 200, ok=true)" status_ok

  echo "--- B. Vault unavailable after the value was cached (fail closed) ---"
  POD0=$(newest_pod)
  RESTARTS0=$($K -n "$APP_NS" get pod "$POD0" -o jsonpath='{.status.containerStatuses[0].restartCount}')
  break_vault; sleep 8                      # the lab cache TTL is 5 s
  app_status
  chk "B1  cache expired and Vault down: HTTP 503" code_is 503
  chk "B2  body is only ok=false and error=vault_unreachable (no value fields)" body_is '(keys|sort)==["error","ok"] and .ok==false and .error=="vault_unreachable"'
  chk "B3  app pod stays Ready with no container restart" pod_stable
  chk "B4  logs record category=vault_unreachable" logs_have 'category=vault_unreachable'
  capture_logs
  restore_vault; wait_endpoints; sleep 3
  app_status
  chk "B5  Vault back: the same pod serves the secret again (no restart, no redeploy)" same_pod_ok

  echo "--- C. cold start while Vault is down ---"
  break_vault; sleep 4
  $K -n "$APP_NS" rollout restart deploy/flask-app >/dev/null 2>&1
  chk "C1  new pod becomes Ready without Vault (lazy loading)" $K -n "$APP_NS" rollout status deploy/flask-app --timeout=120s
  app_status
  chk "C2  cold start: HTTP 503 with error=vault_unreachable" status_unreachable
  capture_logs
  restore_vault; wait_endpoints; sleep 3
  app_status
  chk "C3  Vault back: the new pod loads the secret (HTTP 200)" status_ok

  echo "--- D. opt-in stale grace (20 s beyond the 5 s cache) ---"
  STALE_SET=1
  $K -n "$APP_NS" set env deploy/flask-app VAULT_STALE_GRACE_SECONDS=20 >/dev/null 2>&1
  $K -n "$APP_NS" rollout status deploy/flask-app --timeout=120s >/dev/null 2>&1
  app_status
  chk "D1  value loaded before the outage (HTTP 200)" status_ok
  break_vault; sleep 8
  app_status
  chk "D2  inside the grace window the cached value is served (HTTP 200, age beyond the cache TTL)" status_stale_served
  chk "D3  logs record the stale-grace event" logs_have 'serving cached secret within the stale grace window'
  sleep 18
  app_status
  chk "D4  after the window the app fails closed again (HTTP 503, vault_unreachable)" status_unreachable
  capture_logs
  restore_vault; wait_endpoints
  $K -n "$APP_NS" set env deploy/flask-app VAULT_STALE_GRACE_SECONDS- >/dev/null 2>&1; STALE_SET=0
  $K -n "$APP_NS" rollout status deploy/flask-app --timeout=120s >/dev/null 2>&1
  sleep 3
  app_status
  chk "D5  grace removed and Vault restored: HTTP 200" status_ok

  echo "--- E. state restored ---"
  chk "E1  vault Service selector restored to its original value" selector_restored
  chk "E2  no stale-grace variable left on the Deployment" no_stale_env
}

no_leak() { [ -s "$APPLOG" ] && ! grep -qF -- "$LIVE" "$APPLOG" \
            && ! grep -Eq 'eyJ[A-Za-z0-9_-]{10,}\.|hv[sbr]\.[A-Za-z0-9_-]{10,}' "$APPLOG"; }

$K delete pod --all-namespaces -l purpose=vault-validation --ignore-not-found --wait=true >/dev/null 2>&1
[ "$PHASE" = availability ] || phase_auth
[ "$PHASE" = auth ]         || phase_availability
echo "--- log hygiene ---"
chk "F1  no secret value, JWT or Vault token pattern in any captured log" no_leak
echo "RESULT: ${npass} PASS / ${nfail} FAIL"
[ "$nfail" -eq 0 ]

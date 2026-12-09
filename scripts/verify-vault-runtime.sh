#!/usr/bin/env bash
# Usage: VAULT_ADMIN_TOKEN=... APP_PORT=5000 VMOD=vault_secrets scripts/verify-vault-runtime.sh   (repo root)
# LAB ONLY. Reads the stored test secret as admin into memory to prove it appears nowhere it should not.
# Never prints the value. Needs a deployed flask-app (secrets/k8s/flask-deployment.yaml).
set -uo pipefail
CTX=${KCTX:-kind-vault-lab}; NS=${VAULT_NS:-vault}; APP_NS=${APP_NS:-flask-app}; LP=${LOCAL_PORT:-18080}
: "${VAULT_ADMIN_TOKEN:?set VAULT_ADMIN_TOKEN}" "${APP_PORT:?set APP_PORT}" "${VMOD:?set VMOD}"
K="kubectl --context ${CTX}"
npass=0; nfail=0
ok()  { echo "PASS  $1"; npass=$((npass+1)); }
bad() { echo "FAIL  $1"; nfail=$((nfail+1)); }
chk() { local n=$1; shift; if "$@" >/dev/null 2>&1; then ok "$n"; else bad "$n"; fi; }
vault() { $K -n "$NS" exec -i vault-0 -c vault -- env VAULT_ADDR=http://127.0.0.1:8200 VAULT_TOKEN="$VAULT_ADMIN_TOKEN" vault "$@"; }

LIVE=$(vault kv get -field=demo_token secret/flask-app/config </dev/null 2>/dev/null)
[ -n "$LIVE" ] || { echo "FAIL  cannot read the test secret as admin (is it stored in Vault?)"; exit 1; }
LIVE_SHA=$(printf %s "$LIVE" | sha256sum | cut -d' ' -f1)
SPEC=$($K -n "$APP_NS" get deploy flask-app -o json 2>/dev/null)
POD=$($K -n "$APP_NS" get pod -l app=flask-app -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)
[ -n "$SPEC" ] && [ -n "$POD" ] || { echo "FAIL  flask-app deployment or pod not found"; exit 1; }
sj() { jq -e "$@" <<<"$SPEC"; }

echo "--- Kubernetes wiring ---"
chk "deployment rolled out"                              $K -n "$APP_NS" rollout status deploy/flask-app --timeout=60s
chk "pod runs as ServiceAccount flask-app"               sj '.spec.template.spec.serviceAccountName=="flask-app"'
chk "no API token auto-mounted"                          sj '.spec.template.spec.automountServiceAccountToken==false'
chk "projected token audience is exactly vault"          sj '[.spec.template.spec.volumes[]?|select(.projected)|.projected.sources[]?|select(.serviceAccountToken)|.serviceAccountToken.audience]==["vault"]'
chk "projected token lifetime 600-3600 seconds"          sj '[.spec.template.spec.volumes[]?|select(.projected)|.projected.sources[]?|select(.serviceAccountToken)|.serviceAccountToken.expirationSeconds][0] as $e | $e>=600 and $e<=3600'
chk "no credential-like env var names"                   sj '[.spec.template.spec.containers[].env[]?|.name|select(test("^VAULT_TOKEN$|password|api[_-]?key|access[_-]?key|secret[_-]?key";"i"))]|length==0'
chk "no secretKeyRef or secretRef env sources"           sj '([.spec.template.spec.containers[].env[]?|select(.valueFrom.secretKeyRef)]|length)==0 and ([.spec.template.spec.containers[]|(.envFrom//[])[]|select(.secretRef)]|length)==0'
spec_clean() { ! grep -qF -- "$LIVE" <<<"$SPEC"; }
env_clean()  { local e; e=$($K -n "$APP_NS" exec "$POD" -- env 2>/dev/null) && [ -n "$e" ] && ! grep -qF -- "$LIVE" <<<"$e"; }
chk "secret value absent from the deployment spec"       spec_clean
chk "secret value absent from the container environment" env_clean

echo "--- Runtime behavior ---"
$K -n "$APP_NS" port-forward --address 127.0.0.1 "$POD" "${LP}:${APP_PORT}" >/dev/null 2>&1 &
PF=$!; trap 'kill "$PF" 2>/dev/null' EXIT
for _ in $(seq 1 20); do curl -s -o /dev/null -m 2 "http://127.0.0.1:${LP}/vault/status" && break; sleep 0.5; done
RESP=$(curl -s -m 5 -w '\n%{http_code}' "http://127.0.0.1:${LP}/vault/status")
CODE=${RESP##*$'\n'}; BODY=${RESP%$'\n'*}
status_ok()     { [ "$CODE" = 200 ] && jq -e '.ok==true' <<<"$BODY"; }
status_shape()  { jq -e '(keys|sort)==["keys_loaded","loaded_age_seconds","ok","version"] and (.version|type=="number") and .keys_loaded>=1' <<<"$BODY"; }
status_clean()  { [ -n "$BODY" ] && ! grep -qF -- "$LIVE" <<<"$BODY"; }
cli_match()     { [ "$($K -n "$APP_NS" exec "$POD" -- python -m "$VMOD" --key demo_token --expect-sha256 "$LIVE_SHA" 2>/dev/null)" = MATCH ]; }
cli_mismatch()  { [ "$($K -n "$APP_NS" exec "$POD" -- python -m "$VMOD" --key demo_token --expect-sha256 "$(printf '%064d' 0)" 2>/dev/null)" = MISMATCH ]; }
chk "/vault/status returns 200 and ok=true"              status_ok
chk "/vault/status exposes metadata fields only"         status_shape
chk "/vault/status body does not contain the value"      status_clean
chk "in-pod client reads the stored value (hash MATCH)"  cli_match
chk "in-pod check rejects a wrong hash (MISMATCH)"       cli_mismatch

echo "--- Logs ---"
LOGS=$($K -n "$APP_NS" logs "$POD" 2>&1)
chk "logs record the load event (check is not vacuous)"  grep -q "secret loaded" <<<"$LOGS"
logs_clean() { [ -n "$LOGS" ] && ! grep -qF -- "$LIVE" <<<"$LOGS"; }
logs_nojwt() { ! grep -Eq 'eyJ[A-Za-z0-9_-]{10,}\.|hv[sbr]\.[A-Za-z0-9_-]{10,}' <<<"$LOGS"; }
chk "logs do not contain the secret value"               logs_clean
chk "logs contain no JWT or Vault token patterns"        logs_nojwt

echo "--- Repository ---"
git_clean()  { ! git grep -qF -- "$LIVE"; }
reqs_same()  { [ -z "$(git diff origin/main --name-only -- 'requirements*.txt' 'pyproject.toml' 'Pipfile*' 2>/dev/null)" ]; }
no_vt_app()  { ! git grep -Eiq 'VAULT_TOKEN|vault_token' -- . ':!scripts' ':!docs' ':!secrets'; }
chk "secret value absent from tracked files"             git_clean
chk "no dependency files changed"                        reqs_same
chk "no VAULT_TOKEN usage in application code"           no_vt_app

unset LIVE
echo "RESULT: ${npass} PASS / ${nfail} FAIL"
[ "$nfail" -eq 0 ]

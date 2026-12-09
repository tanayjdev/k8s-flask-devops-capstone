#!/usr/bin/env bash
# Usage: VAULT_ADMIN_TOKEN=... scripts/verify-vault-k8s-auth.sh   (run from the repo root)
# Read-only checks of the Kubernetes Auth setup. LAB: the admin token is passed in argv of local commands.
# Opens a temporary loopback port-forward. Never prints JWTs, Vault tokens or the admin token.
set -uo pipefail
CTX=${KCTX:-kind-vault-lab}; NS=${VAULT_NS:-vault}
APP_NS=${APP_NS:-flask-app}; APP_SA=${APP_SA:-flask-app}
ROLE=${VAULT_ROLE:-flask-app}; POLICY=flask-app-read; AUD=${VAULT_AUDIENCE:-vault}
LP=${LOCAL_PORT:-18201}
: "${VAULT_ADMIN_TOKEN:?set VAULT_ADMIN_TOKEN (dev root token, lab only)}"
K="kubectl --context ${CTX}"
npass=0; nfail=0
ok()  { echo "PASS  $1"; npass=$((npass+1)); }
bad() { echo "FAIL  $1"; nfail=$((nfail+1)); }
chk() { local n=$1; shift; if "$@" >/dev/null 2>&1; then ok "$n"; else bad "$n"; fi; }
vault() { $K -n "$NS" exec -i vault-0 -c vault -- env VAULT_ADDR=http://127.0.0.1:8200 VAULT_TOKEN="$VAULT_ADMIN_TOKEN" vault "$@"; }

AUTHS=$(vault auth list -format=json 2>/dev/null </dev/null)
CONF_JSON=$(vault read -format=json auth/kubernetes/config 2>/dev/null </dev/null | jq -c .data)
ROLE_JSON=$(vault read -format=json "auth/kubernetes/role/${ROLE}" 2>/dev/null </dev/null | jq -c .data)
POL=$(vault policy read "$POLICY" 2>/dev/null </dev/null)
rj() { jq -e "$@" <<<"$ROLE_JSON"; }

echo "--- Kubernetes side ---"
sa_noautomount()  { [ "$($K -n "$APP_NS" get sa "$APP_SA" -o jsonpath='{.automountServiceAccountToken}')" = false ]; }
sa_nosecrets()    { [ -z "$($K -n "$APP_NS" get sa "$APP_SA" -o jsonpath='{.secrets}')" ]; }
no_token_secrets(){ [ "$($K -n "$APP_NS" get secrets -o json | jq '[.items[]|select(.type=="kubernetes.io/service-account-token")]|length')" = 0 ]; }
delegator()       { $K get clusterrolebinding -o json | jq -e --arg ns "$NS" '[.items[]|select(.roleRef.name=="system:auth-delegator")|.subjects[]?|select(.kind=="ServiceAccount" and .namespace==$ns)]|length>=1'; }
chk "ServiceAccount ${APP_NS}/${APP_SA} exists"                $K -n "$APP_NS" get sa "$APP_SA"
chk "ServiceAccount does not auto-mount an API token"          sa_noautomount
chk "ServiceAccount references no static token Secret"         sa_nosecrets
chk "no long-lived SA-token Secrets in ${APP_NS}"              no_token_secrets
chk "Vault's ServiceAccount has system:auth-delegator"         delegator

echo "--- Vault auth method and role ---"
auth_enabled() { jq -e '."kubernetes/".type=="kubernetes"' <<<"$AUTHS"; }
conf_host()    { jq -e '.kubernetes_host|startswith("https://")' <<<"$CONF_JSON"; }
conf_local()   { jq -e '(.disable_local_ca_jwt // false)==false' <<<"$CONF_JSON"; }
role_names()   { rj --arg v "$APP_SA" '.bound_service_account_names==[$v]'; }
role_ns()      { rj --arg v "$APP_NS" '.bound_service_account_namespaces==[$v]'; }
role_nowild()  { rj '[.bound_service_account_names[], .bound_service_account_namespaces[]]|map(contains("*"))|any|not'; }
role_aud()     { rj --arg v "$AUD" '.audience==$v'; }
role_pol()     { rj --arg v "$POLICY" '.token_policies==[$v]'; }
role_nodef()   { rj '.token_no_default_policy==true'; }
role_ttl()     { rj '.token_ttl>0 and .token_ttl<=900 and .token_max_ttl<=1800'; }
chk "kubernetes auth method enabled"                           auth_enabled
chk "config: kubernetes_host is https"                         conf_host
chk "config: Vault uses its own pod token and CA (no stored reviewer JWT)" conf_local
chk "role: bound to exactly ServiceAccount ${APP_SA}"          role_names
chk "role: bound to exactly namespace ${APP_NS}"               role_ns
chk "role: no wildcard in any binding"                         role_nowild
chk "role: audience is exactly ${AUD}"                         role_aud
chk "role: policies are exactly [${POLICY}]"                   role_pol
chk "role: default policy is not attached"                     role_nodef
chk "role: token TTL <= 15m and max TTL <= 30m"                role_ttl

echo "--- Policy text ---"
pol_one_path() { [ "$(grep -c '^path ' <<<"$POL")" = 1 ] && grep -q '^path "secret/data/flask-app/\*"' <<<"$POL"; }
pol_read_only(){ grep -Eq 'capabilities *= *\["read"\]' <<<"$POL" && ! grep -Eiq 'sudo|"create"|"update"|"delete"|"list"|"patch"|"root"' <<<"$POL"; }
pol_no_admin() { ! grep -Eq 'sys/|auth/|"\*"' <<<"$POL"; }
chk "policy: exactly one path, the app's KV v2 data prefix"    pol_one_path
chk "policy: read is the only capability"                      pol_read_only
chk "policy: no sys/, auth/ or wildcard capability"            pol_no_admin

echo "--- Live login and enforcement (temporary port-forward 127.0.0.1:${LP}) ---"
$K -n "$NS" port-forward --address 127.0.0.1 svc/vault "${LP}:8200" >/dev/null 2>&1 &
PF=$!
trap 'kill "$PF" 2>/dev/null' EXIT
for _ in $(seq 1 20); do curl -s -o /dev/null "http://127.0.0.1:${LP}/v1/sys/health" && break; sleep 0.5; done
login() { printf %s "$1" | jq -Rn --arg r "$ROLE" '{role:$r, jwt:input}' \
  | curl -s -X POST -H 'Content-Type: application/json' --data @- "http://127.0.0.1:${LP}/v1/auth/kubernetes/login"; }
caps()  { printf %s "$1" | jq -Rn --arg p "$2" '{token:input, paths:[$p]}' \
  | curl -s -H "X-Vault-Token: ${VAULT_ADMIN_TOKEN}" --data @- "http://127.0.0.1:${LP}/v1/sys/capabilities" \
  | jq -c --arg p "$2" '(.data // .)[$p]'; }
GOOD=$(login "$($K -n "$APP_NS" create token "$APP_SA" --audience "$AUD" --duration 10m 2>/dev/null)")
CT=$(jq -r '.auth.client_token // empty' <<<"$GOOD")
login_ok()   { [ -n "$CT" ]; }
login_pol()  { jq -e --arg v "$POLICY" '.auth.policies==[$v] and .auth.token_policies==[$v]' <<<"$GOOD"; }
login_ttl()  { jq -e '.auth.lease_duration>0 and .auth.lease_duration<=900' <<<"$GOOD"; }
login_meta() { jq -e --arg n "$APP_SA" --arg s "$APP_NS" '.auth.metadata.service_account_name==$n and .auth.metadata.service_account_namespace==$s' <<<"$GOOD"; }
cap_is()     { [ -n "$CT" ] && [ "$(caps "$CT" "$1")" = "$2" ]; }
rejected()   { local r; [ -n "$1" ] || return 1; r=$(login "$1"); ! jq -e '(.auth.client_token // "")|length>0' <<<"$r" && jq -e '.errors|length>0' <<<"$r"; }
chk "valid ServiceAccount JWT logs in and yields a Vault token" login_ok
chk "issued token carries exactly [${POLICY}]"                  login_pol
chk "issued token TTL <= 15 minutes"                            login_ttl
chk "login metadata names the expected ServiceAccount and namespace" login_meta
chk "token: only read on the app's KV v2 data path"             cap_is secret/data/flask-app/config '["read"]'
chk "token: denied on another application's path"               cap_is secret/data/other-app/config '["deny"]'
chk "token: denied on KV metadata"                              cap_is secret/metadata/flask-app/config '["deny"]'
chk "token: denied on Vault policy administration"              cap_is sys/policies/acl/flask-app-read '["deny"]'
chk "token: denied on the auth role itself"                     cap_is auth/kubernetes/role/flask-app '["deny"]'
chk "wrong ServiceAccount (default) is rejected"                rejected "$($K -n "$APP_NS" create token default --audience "$AUD" --duration 10m 2>/dev/null)"
chk "wrong audience (API server default) is rejected"           rejected "$($K -n "$APP_NS" create token "$APP_SA" --duration 10m 2>/dev/null)"
unset GOOD CT

echo "--- No static Vault credential in the repository ---"
no_tokens_tracked() { ! git grep -Eq 'hv[sbr]\.[A-Za-z0-9_-]{20,}'; }
no_token_in_app()   { ! git grep -Eiq 'VAULT_TOKEN|vault_token' -- . ':!scripts' ':!docs' ':!secrets' \
                      && [ -z "$(git grep -il 'X-Vault-Token' -- . ':!scripts' ':!docs' ':!secrets' ':!*vault_secrets.py')" ]; }
manifest_automount(){ grep -Eq '^automountServiceAccountToken: false' secrets/k8s/flask-namespace-sa.yaml; }
no_secret_kind()    { ! grep -rEq '^kind: Secret' secrets/k8s/; }
chk "no Vault token patterns in tracked files"                  no_tokens_tracked
chk "no VAULT_TOKEN usage in app code or manifests"             no_token_in_app
chk "committed ServiceAccount disables token auto-mount"        manifest_automount
chk "no Secret objects in committed manifests"                  no_secret_kind

echo "RESULT: ${npass} PASS / ${nfail} FAIL"
[ "$nfail" -eq 0 ]

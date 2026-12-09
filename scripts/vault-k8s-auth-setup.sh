#!/usr/bin/env bash
# Usage: VAULT_ADMIN_TOKEN=... scripts/vault-k8s-auth-setup.sh   (run from the repo root)
# Idempotent. LAB ONLY: configures Kubernetes Auth in a dev-mode Vault. Never prints the admin token.
# Re-run after any Vault pod restart (dev mode persists nothing).
set -euo pipefail
CTX=${KCTX:-kind-vault-lab}
NS=${VAULT_NS:-vault}
APP_NS=${APP_NS:-flask-app}
APP_SA=${APP_SA:-flask-app}
ROLE=${VAULT_ROLE:-flask-app}
POLICY=flask-app-read
AUD=${VAULT_AUDIENCE:-vault}
: "${VAULT_ADMIN_TOKEN:?set VAULT_ADMIN_TOKEN (dev root token, lab only)}"
[ -f "secrets/vault/${POLICY}.hcl" ] || { echo "run from the repo root"; exit 1; }

vault() {
  kubectl --context "$CTX" -n "$NS" exec -i vault-0 -c vault -- \
    env VAULT_ADDR=http://127.0.0.1:8200 VAULT_TOKEN="$VAULT_ADMIN_TOKEN" vault "$@"
}

echo "1/4 enable the kubernetes auth method"
if vault auth list -format=json | jq -e 'has("kubernetes/")' >/dev/null; then
  echo "    already enabled"
else
  vault auth enable kubernetes
fi

echo "2/4 configure (Vault calls TokenReview with its own pod ServiceAccount token and CA)"
vault write auth/kubernetes/config kubernetes_host="https://kubernetes.default.svc:443"

echo "3/4 write policy ${POLICY}"
vault policy write "$POLICY" - < "secrets/vault/${POLICY}.hcl"

echo "4/4 write role ${ROLE}"
vault write "auth/kubernetes/role/${ROLE}" \
  bound_service_account_names="$APP_SA" \
  bound_service_account_namespaces="$APP_NS" \
  audience="$AUD" \
  token_policies="$POLICY" \
  token_no_default_policy=true \
  token_ttl=15m \
  token_max_ttl=30m
echo "done"

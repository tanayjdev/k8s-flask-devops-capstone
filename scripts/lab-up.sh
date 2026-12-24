#!/usr/bin/env bash
# Usage: [LAB_NAME=vault-lab] [VAULT_ADMIN_TOKEN=...] [FULL=yes] scripts/lab-up.sh      (repository root)
# Rebuilds the Vault runtime-secret lab from committed files only. LAB ONLY. Needs no cloud account, cloud credentials or GitHub access.
set -euo pipefail
LAB_NAME=${LAB_NAME:-vault-lab}
case "$LAB_NAME" in vault-lab|vault-lab-[a-z0-9]*) ;; *) echo "LAB_NAME must be vault-lab or vault-lab-<suffix>"; exit 2 ;; esac
[ -f secrets/lab.env ] || { echo "run from the repository root (secrets/lab.env not found)"; exit 2; }
set -a; . secrets/lab.env; set +a
for t in docker kind kubectl helm jq curl openssl python3 git; do command -v "$t" >/dev/null || { echo "missing tool: $t"; exit 2; }; done
docker info >/dev/null 2>&1 || { echo "the Docker daemon is not reachable"; exit 2; }
if kind get clusters 2>/dev/null | grep -qx "$LAB_NAME"; then
  echo "cluster $LAB_NAME already exists: run LAB_NAME=$LAB_NAME scripts/lab-down.sh first"; exit 2
fi
if [ -z "${VAULT_ADMIN_TOKEN:-}" ]; then
  read -rs -p "Vault dev-mode root token (the Helm chart's documented dev default; lab only): " VAULT_ADMIN_TOKEN; echo
fi
export VAULT_ADMIN_TOKEN KCTX="kind-${LAB_NAME}"
K="kubectl --context $KCTX"

echo "[1/8] kind cluster ${LAB_NAME}"
kind create cluster --name "$LAB_NAME" --config secrets/kind-vault-lab.yaml --wait 120s
echo "[2/8] Vault (dev mode), chart ${CHART_VER}"
helm repo add hashicorp "$HELM_REPO_URL" --force-update >/dev/null
helm repo update hashicorp >/dev/null
helm upgrade --install vault hashicorp/vault --kube-context "$KCTX" --namespace vault --create-namespace \
  --version "$CHART_VER" -f secrets/vault-values-dev.yaml --wait --timeout 5m
echo "[3/8] Kubernetes Auth, policy and role"
scripts/vault-k8s-auth-setup.sh
echo "[4/8] random non-production test secret (never printed)"
val=$(openssl rand -base64 24)
jq -n --arg v "$val" '{demo_token: $v}' | $K -n vault exec -i vault-0 -c vault -- \
  env VAULT_ADDR=http://127.0.0.1:8200 VAULT_TOKEN="$VAULT_ADMIN_TOKEN" vault kv put secret/flask-app/config - >/dev/null
unset val
echo "[5/8] Flask image ${LAB_IMAGE}"
docker build -q -t "$LAB_IMAGE" -f ./Dockerfile . >/dev/null
kind load docker-image "$LAB_IMAGE" --name "$LAB_NAME"
echo "[6/8] namespace, ServiceAccount and Deployment"
$K apply -f secrets/k8s/flask-namespace-sa.yaml -f secrets/k8s/flask-deployment.yaml
$K -n flask-app rollout status deploy/flask-app --timeout=180s

echo "[7/8] verifiers"
fail=0
run() {
  local n=$1; shift; local f="/tmp/dec-labup-${LAB_NAME}-${n}.out"
  if "$@" >"$f" 2>&1; then echo "PASS  $n  [$(grep -E '^(RESULT|Ran )' "$f" | tail -1)]"; else echo "FAIL  $n  (output: $f)"; fail=1; fi
}
run lab-verify     env -i PATH="$PATH" HOME="$HOME" KCTX="$KCTX" scripts/verify-vault-lab.sh
run auth-verify    scripts/verify-vault-k8s-auth.sh
run runtime-verify scripts/verify-vault-runtime.sh
run unit-tests     env PYTHONPATH="$PWD/$APP_DIR" python3 -m unittest tests.test_vault_secrets
[ "${FULL:-}" = yes ] && run failure-suite scripts/vault-validation-tests.sh all

echo "[8/8] summary"
if [ "$fail" -eq 0 ]; then echo "LAB READY: kubectl context ${KCTX}   (tear down with: LAB_NAME=${LAB_NAME} scripts/lab-down.sh)"
else echo "LAB HAS FAILURES: see the output files named above"; fi
exit "$fail"

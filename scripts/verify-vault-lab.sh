#!/usr/bin/env bash
# Usage: scripts/verify-vault-lab.sh
# Read-only checks of the local Vault lab. Needs kubectl, helm, jq, curl. No cloud CLI is called.
set -uo pipefail
CTX=${KCTX:-kind-vault-lab}
NS=${VAULT_NS:-vault}
LP=${LOCAL_PORT:-18200}
K="kubectl --context ${CTX}"
npass=0; nfail=0
ok()  { echo "PASS  $1"; npass=$((npass+1)); }
bad() { echo "FAIL  $1"; nfail=$((nfail+1)); }
chk() { local n=$1; shift; if "$@" >/dev/null 2>&1; then ok "$n"; else bad "$n"; fi; }

ctx_exists()     { kubectl config get-contexts -o name | grep -qx "${CTX}"; }
nodes_ready()    { local s; s=$($K get nodes -o jsonpath='{.items[*].status.conditions[?(@.type=="Ready")].status}'); [ -n "$s" ] && ! grep -q False <<<"$s"; }
pod_ready()      { [ "$($K -n "$NS" get pod vault-0 -o jsonpath='{.status.containerStatuses[0].ready}')" = true ]; }
svc_clusterip()  { [ "$($K -n "$NS" get svc vault -o jsonpath='{.spec.type}')" = ClusterIP ]; }
no_exposed_svc() { local t; t=$($K -n "$NS" get svc -o jsonpath='{.items[*].spec.type}'); [ -n "$t" ] && ! grep -Eq 'NodePort|LoadBalancer' <<<"$t"; }
image_pinned()   { local i; i=$($K -n "$NS" get pod vault-0 -o jsonpath='{.spec.containers[?(@.name=="vault")].image}'); [[ "$i" =~ ^[a-z0-9./_-]+:[0-9]+\.[0-9]+\.[0-9]+$ ]]; }
digest_known()   { $K -n "$NS" get pod vault-0 -o jsonpath='{.status.containerStatuses[0].imageID}' | grep -Eq '@sha256:[0-9a-f]{64}$'; }
no_injector()    { [ "$($K -n "$NS" get pods -o name | grep -c injector)" = 0 ]; }
dev_inmem()      { $K -n "$NS" exec vault-0 -c vault -- env VAULT_ADDR=http://127.0.0.1:8200 vault status | grep -Eq 'Storage Type[[:space:]]+inmem'; }
no_cloud_manifest() {
  local m; m=$(helm --kube-context "$CTX" -n "$NS" get manifest vault) && [ -n "$m" ] \
    && ! grep -Eiq 'awskms|AWS_ACCESS|AWS_SECRET|amazonaws|gcpckms|azurekeyvault' <<<"$m"
}
no_cloud_in_repo_yaml() {
  [ -s secrets/kind-vault-lab.yaml ] && [ -s secrets/vault-values-dev.yaml ] \
    && ! grep -Eiq 'aws|amazonaws|gcp|azure' secrets/kind-vault-lab.yaml secrets/vault-values-dev.yaml
}
no_token_in_git() { ! git grep -Eq 'hv[sbr]\.[A-Za-z0-9_-]{20,}' ; }

echo "--- cluster ---"
chk "kube context ${CTX} exists"            ctx_exists
chk "all nodes Ready"                       nodes_ready
echo "--- vault workload ---"
chk "vault-0 container ready"               pod_ready
chk "service vault is ClusterIP"            svc_clusterip
chk "no NodePort/LoadBalancer services"     no_exposed_svc
chk "vault image tag pinned (x.y.z)"        image_pinned
chk "running image digest recorded by k8s"  digest_known
chk "injector not deployed"                 no_injector
chk "dev mode: in-memory storage"           dev_inmem

echo "--- local access (temporary port-forward on 127.0.0.1:${LP}) ---"
$K -n "$NS" port-forward --address 127.0.0.1 svc/vault "${LP}:8200" >/dev/null 2>&1 &
PF=$!
trap 'kill "$PF" 2>/dev/null' EXIT
for _ in $(seq 1 20); do curl -s -o /dev/null "http://127.0.0.1:${LP}/v1/sys/health" && break; sleep 0.5; done
host_health() { curl -s "http://127.0.0.1:${LP}/v1/sys/health" | jq -e '.initialized == true and .sealed == false'; }
chk "host reaches Vault: initialized and unsealed" host_health
echo "vault version: $(curl -s "http://127.0.0.1:${LP}/v1/sys/health" | jq -r .version 2>/dev/null)"

echo "--- no cloud dependency ---"
chk "rendered manifest: no cloud seal or cloud credentials" no_cloud_manifest
chk "committed lab YAML: no cloud references"               no_cloud_in_repo_yaml
chk "no Vault token patterns in tracked files"              no_token_in_git

echo "RESULT: ${npass} PASS / ${nfail} FAIL"
[ "$nfail" -eq 0 ]

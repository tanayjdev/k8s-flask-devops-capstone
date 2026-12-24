# Vault Lab Setup (Day 11)

Status: DEV / LAB ONLY. Not a production configuration.
Date (UTC): 2026-12-09
Scope: local kind cluster plus Vault in dev mode. No cloud account, cloud credentials or cloud resources are needed to run it.

## Cluster topology
| Item | Value |
|------|-------|
| Cluster | kind cluster vault-lab, kube context kind-vault-lab |
| Nodes | 1 (control-plane, schedules workloads) |
| Kubernetes server | v1.34.11 |
| Node image (pinned by digest) | kindest/node:v1.34.11@sha256:44e222ee2132dab25ff87301682f89eb82c7880ea3a1bf543bfe9708fd08d67d |
| Namespace | vault |
| Workload | StatefulSet vault, 1 replica, pod vault-0 |
| Services | vault (ClusterIP, port 8200); vault-internal (headless) |
| Injector / CSI provider | disabled |
| External exposure | none; access only by kubectl port-forward bound to 127.0.0.1 |

## Pinned versions
| Component | Version |
|-----------|---------|
| kind | v0.33.0 |
| kubectl (client) | v1.34.2 |
| helm | v4.3.0 |
| Vault Helm chart | hashicorp/vault 0.34.1 |
| Vault image tag | 2.0.4 (running server reports2.0.4) |
| Vault image digest (as run) | docker.io/hashicorp/vault@sha256:5be49781ecf78bfe775c5309c6a4d9f4e9e040b6c885c99eb2b12fb69855e1a2 |

## Vault configuration (secrets/vault-values-dev.yaml)
```yaml
# Vault Helm values: DEV / LAB ONLY. In-memory, auto-unsealed, fixed dev root token, TLS off.
# Never use this configuration outside a throwaway local cluster.
global:
  enabled: true
  tlsDisable: true
injector:
  enabled: false
csi:
  enabled: false
ui:
  enabled: false
server:
  image:
    repository: hashicorp/vault
    tag: "2.0.4"
  dev:
    enabled: true
  service:
    type: ClusterIP
  resources:
    requests:
      cpu: 50m
      memory: 128Mi
    limits:
      memory: 256Mi
```

## Dev-mode properties and what they mean
- Storage is in memory: restarting the pod destroys all data, including any configuration made through the API. Later days re-apply configuration with scripts.
- Vault is initialized and unsealed automatically; there are no unseal keys to manage.
- The root token is the chart default for dev mode. It is intentionally not recorded in this file. It is used only for administrative commands typed in a terminal, and it must never appear in a Flask pod, a manifest, a Dockerfile, a workflow, a log, or a commit.
- TLS is disabled (plain HTTP). Traffic stays inside the cluster network or on the loopback port-forward.
- A KV secrets engine is mounted at secret/ by default. Day 13 stores the test secret there.

## Access
- Start: kubectl --context kind-vault-lab -n vault port-forward --address 127.0.0.1 svc/vault 8200:8200
- Health: curl -s http://127.0.0.1:8200/v1/sys/health
- Verify everything: scripts/verify-vault-lab.sh

## Verification result
Run (UTC): 2026-12-09T17:35Z, with an empty environment (env -i, so no cloud variables present):
```text
--- cluster ---
PASS  kube context kind-vault-lab exists
PASS  all nodes Ready
--- vault workload ---
PASS  vault-0 container ready
PASS  service vault is ClusterIP
PASS  no NodePort/LoadBalancer services
PASS  vault image tag pinned (x.y.z)
PASS  running image digest recorded by k8s
PASS  injector not deployed
PASS  dev mode: in-memory storage
--- local access (temporary port-forward on 127.0.0.1:18200) ---
PASS  host reaches Vault: initialized and unsealed
vault version: 2.0.4
--- no cloud dependency ---
PASS  rendered manifest: no cloud seal or cloud credentials
PASS  committed lab YAML: no cloud references
PASS  no Vault token patterns in tracked files
RESULT: 13 PASS / 0 FAIL
```

## Rebuild and teardown
- Teardown: kind delete cluster --name vault-lab
- Rebuild: create the cluster from secrets/kind-vault-lab.yaml, then helm upgrade --install with the pinned chart version and secrets/vault-values-dev.yaml (commands as in this day's steps).

## Limits and not-yet-done
- Not production: no persistence, no TLS, no audit device, known root token, single node.
- Kubernetes Auth, the Flask ServiceAccount, policies and role (Day 12); runtime secret retrieval (Day 13); negative tests (Day 14) are not part of this setup.
- A pod restart returns Vault to a blank state; there is no persisted data to lose.

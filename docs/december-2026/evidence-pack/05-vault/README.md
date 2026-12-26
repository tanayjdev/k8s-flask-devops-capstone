# Vault Runtime Secrets for a Flask App on Kubernetes (Lab)

## What this is
A Flask pod in a local kind cluster logs in to Vault with its Kubernetes ServiceAccount identity and reads one secret at runtime. No Vault token, password or secret value is stored in the image, a manifest, a Kubernetes Secret, the environment, the logs or Git. The lab needs no cloud account, no cloud credentials and no GitHub access.

This is a LAB. Vault runs in dev mode (in-memory storage, a known root token, no TLS), which is not a production configuration. Read "Limits" before reusing anything here.

Repository: https://github.com/tanayjdev/k8s-flask-devops-capstone

## Quick start
About 15 minutes the first time (image pulls and one Docker build). Needs docker, kind, kubectl, helm, jq, curl, openssl, python3 and git, and about 6 GB of free memory. Versions and the application layout are pinned in secrets/lab.env.

```bash
git clone https://github.com/tanayjdev/k8s-flask-devops-capstone.git
cd k8s-flask-devops-capstone
scripts/lab-up.sh
```

When asked for the Vault dev token, type the Helm chart's documented dev-mode root token (the word root). It exists only inside this lab and must never reach the app, a manifest or Git.

scripts/lab-up.sh runs eight steps and ends with LAB READY: (1) kind cluster from secrets/kind-vault-lab.yaml; (2) dev-mode Vault from the pinned chart and secrets/vault-values-dev.yaml; (3) Kubernetes Auth, policy and role via scripts/vault-k8s-auth-setup.sh; (4) a random non-production test secret (never printed); (5) Flask image built locally and loaded; (6) namespace, ServiceAccount and Deployment; (7) four verifiers (lab, auth, runtime, unit tests); (8) summary.

Set FULL=yes to add the ten-minute failure suite. Set LAB_NAME=vault-lab-<suffix> to build a second lab beside an existing one. Tear down with scripts/lab-down.sh (see Cleanup).

## Architecture
```text
host (Docker)
 +-- kind cluster vault-lab (one node)
      +-- namespace vault        StatefulSet vault (dev mode), Service vault (ClusterIP, port 8200)
      +-- namespace flask-app    Deployment flask-app, ServiceAccount flask-app
                                 projected token: audience vault, 600 seconds, /var/run/secrets/vault/token
```

| Component | Role |
|-----------|------|
| kind cluster | disposable local Kubernetes; no cloud resources |
| Vault (dev mode) | holds the test secret at secret/flask-app/config (KV version 2) and checks logins |
| Kubernetes Auth method | turns a Kubernetes-signed ServiceAccount JWT into a short-lived Vault token |
| Flask app + client module | logs in and reads the secret on demand; keeps the value in memory only |
| Verifiers | prove the properties above without printing secret values |

## Deployment
- Cluster: secrets/kind-vault-lab.yaml (one node, image pinned by digest). Nothing is exposed on the host.
- Vault: Helm chart hashicorp/vault at the version in secrets/lab.env, configured by secrets/vault-values-dev.yaml: dev mode, TLS off, injector and CSI provider disabled, ClusterIP Service, small memory limits.
- Dev mode means: storage is in memory (a pod restart wipes everything), Vault is auto-initialized and auto-unsealed, the root token is the chart's public dev default, and traffic is plain HTTP inside the cluster.
- Host access: kubectl --context kind-vault-lab -n vault port-forward --address 127.0.0.1 svc/vault 8200:8200
- After any Vault restart, re-run scripts/vault-k8s-auth-setup.sh and store the secret again.

## Kubernetes Auth flow
1. The kubelet writes a Kubernetes-signed JWT for the flask-app ServiceAccount to /var/run/secrets/vault/token: audience vault, 600 seconds.
2. The app posts the role name and the JWT to auth/kubernetes/login.
3. Vault sends the JWT to the Kubernetes TokenReview API using its own ServiceAccount token (system:auth-delegator).
4. Kubernetes checks signature, expiry and audience and returns the identity.
5. Vault compares the identity with the role bindings and returns a 15-minute client token carrying only flask-app-read.
6. The app keeps the token in memory, reads the secret, and logs in again on expiry.

## ServiceAccount, role and policy
| Setting | Value | Why |
|---------|-------|-----|
| ServiceAccount | flask-app in namespace flask-app, automountServiceAccountToken false | no Kubernetes API token in the pod |
| bound_service_account_names | flask-app (exact) | only this identity |
| bound_service_account_namespaces | flask-app (exact) | other namespaces rejected |
| audience | vault | tokens for other audiences rejected |
| token_policies | flask-app-read | the only policy |
| token_no_default_policy | true | no default grants |
| token_ttl and token_max_ttl | 15m and 30m | short-lived |

The policy (secrets/vault/flask-app-read.hcl):

```hcl
# KV version 2 stores values under secret/data/<path>. Read-only, one application prefix.
path "secret/data/flask-app/*" {
  capabilities = ["read"]
}
```

## Runtime retrieval
- Module: vault_secrets.py (stdlib only). Call get_value("flask-app/config", "demo_token").reveal() at point of use.
- Values are SecretStr objects: str, repr and format print a redaction marker.
- Cached for VAULT_CACHE_TTL_SECONDS; backoff for VAULT_FAILURE_BACKOFF_SECONDS after failure.
- With VAULT_STALE_GRACE_SECONDS=0 the app fails closed (HTTP 503, error vault_unreachable) and stays Ready.
- Redirects are never followed. Plain HTTP requires VAULT_ALLOW_INSECURE_HTTP=true (lab only).
- /vault/status returns metadata only (registered only when VAULT_STATUS_ENDPOINT=true).

## Configuration
| Variable | Default | Meaning |
|----------|---------|---------|
| VAULT_ADDR | required | Vault base URL; the integration is inactive unless it is set |
| VAULT_ROLE | required | Vault Kubernetes Auth role |
| VAULT_SECRET_PATH | required for /vault/status and the check command | KV path under the mount, for example flask-app/config (no mount name, no data/) |
| VAULT_JWT_PATH | /var/run/secrets/vault/token | projected token file |
| VAULT_KV_MOUNT | secret | KV mount name |
| VAULT_AUTH_MOUNT | kubernetes | auth mount name |
| VAULT_TIMEOUT_SECONDS | 3 | per-request timeout |
| VAULT_CACHE_TTL_SECONDS | 60 | how long a fetched value is reused (the lab Deployment uses 5) |
| VAULT_STALE_GRACE_SECONDS | 0 | extra seconds a cached value may be served when Vault is unreachable; 0 fails closed |
| VAULT_FAILURE_BACKOFF_SECONDS | 5 | pause between Vault calls after a failure (the lab Deployment uses 2) |
| VAULT_ALLOW_INSECURE_HTTP | false | must be true to use http://; lab only, because dev-mode Vault has no TLS |
| VAULT_CACERT | unset | CA file for https |
| VAULT_STATUS_ENDPOINT | unset | true registers the /vault/status diagnostics route (lab only) |
| VAULT_LOG_LEVEL | INFO | log level of the vault_secrets logger |

## Error categories
Errors carry a category and an HTTP status, never a response body.

| Category | Meaning |
|----------|---------|
| auth_denied | login rejected: wrong ServiceAccount, namespace or audience |
| permission_denied | the token is not allowed on that path |
| secret_missing | the path is absent or the secret was deleted |
| key_missing | the secret exists but the requested key does not |
| secret_invalid | the value is empty or not a string |
| jwt_unavailable | the token file is missing or empty |
| vault_unreachable | connection refused or timed out |
| vault_unavailable | Vault answered with a 429 or a 5xx status |
| vault_redirect | Vault answered with a redirect (never followed) |
| vault_http_error | any other unexpected HTTP status |
| bad_response | Vault's answer was malformed or too large |
| config_invalid_addr | VAULT_ADDR is not a plain http or https URL |
| config_insecure_transport | http was used without VAULT_ALLOW_INSECURE_HTTP |
| config_invalid_timeout | the timeout is not positive |
| config_invalid_failure_backoff | the backoff is negative |
| config_invalid_path | the secret path is unsafe (for example it contains ..) |

Missing or malformed settings are reported as config_missing_<name> and config_invalid_<name>.

## Logging and handling rules
- The module logs events and metadata only (path, version, key count, error category). It never logs values, JWTs or client tokens.
- Do not pass revealed values to print, logging, string formatting or exception messages.
- Never put a Vault token, password or secret value in an image, a manifest, a Kubernetes Secret, an environment variable or Git. The admin token exists only in your terminal.
- Expose /vault/status nowhere outside the lab.

## Testing
| What | Command | Expected result |
|------|---------|-----------------|
| Lab (cluster, Vault, no cloud) | scripts/verify-vault-lab.sh | RESULT: 13 PASS / 0 FAIL |
| Kubernetes Auth, role, policy, enforcement | scripts/verify-vault-k8s-auth.sh | RESULT: 33 PASS / 0 FAIL |
| Runtime retrieval; value absent from logs, environment, spec and Git | scripts/verify-vault-runtime.sh | RESULT: 20 PASS / 0 FAIL |
| Unauthorized access, invalid secrets, Vault outage | scripts/vault-validation-tests.sh all | RESULT: 30 PASS / 0 FAIL |
| Client against a fake Vault | PYTHONPATH=<app dir> python3 -m unittest tests.test_vault_secrets | OK (17 tests) |
| Documentation agrees with the code | scripts/check-docs.py | RESULT: 17 PASS / 0 FAIL |

## Cleanup
- LAB_NAME=vault-lab-<suffix> scripts/lab-down.sh deletes that cluster and its temporary files and reports leftover containers. Deleting the primary lab needs CONFIRM=yes. REMOVE_IMAGE=yes also deletes the local Flask image.
- Port-forwards started by the verifiers stop when each script exits; stop one you started by hand with Ctrl-C.

## Troubleshooting
| Symptom | Likely cause | Check | Fix |
|---------|--------------|-------|-----|
| lab-up.sh says the cluster already exists | an earlier lab with that name | kind get clusters | LAB_NAME=<name> scripts/lab-down.sh, or choose another LAB_NAME |
| ImagePullBackOff on a pod | registry rate limit; image not loaded | kubectl describe pod | pull on host, kind load docker-image <image> --name <lab>, rollout restart |
| Login fails with permission denied | ServiceAccount, namespace or audience differs from the role | scripts/verify-vault-k8s-auth.sh | re-run scripts/vault-k8s-auth-setup.sh |
| Vault log mentions tokenreviews and forbidden | Vault SA lacks system:auth-delegator | kubectl get clusterrolebinding | reinstall the chart; never grant cluster-admin |
| Login fails with an issuer error | token issuer mismatch | kubectl get --raw /.well-known/openid-configuration | set the issuer in auth config |
| secret_missing after a restart | dev mode lost its data | vault kv get secret/flask-app/config as admin | re-run scripts/vault-k8s-auth-setup.sh and store the secret again |
| secret_missing for a path that exists | path given with mount or data/ | VAULT_SECRET_PATH value | use flask-app/config only |
| permission_denied | path is outside flask-app/ | secrets/vault/flask-app-read.hcl | store the secret under flask-app/ |
| jwt_unavailable | token volume not mounted | kubectl exec <pod> ls /var/run/secrets/vault | fix mount in secrets/k8s/flask-deployment.yaml |
| config_insecure_transport | http without opt-in | pod environment | set VAULT_ALLOW_INSECURE_HTTP=true in lab, or use https |
| vault_unreachable or 503 on /vault/status | Vault down or Service selector changed | kubectl get endpoints vault -n vault | patch Service selector back to app.kubernetes.io/name vault |
| ModuleNotFoundError in the pod | Dockerfile does not copy the module | docker run --rm --entrypoint python <image> | fix COPY lines, rebuild, kind load, rollout restart |
| app behaves like old code after rebuild | node still has old image | kubectl get pod -o yaml | kind load docker-image again, rollout restart |
| port 8200 or 18200 already in use | another port-forward | ss -ltn | stop it or set LOCAL_PORT |
| Flask pod crash-loops at start | missing app setting or config_ error | kubectl logs --previous | set the variable named in the error |
| verifier cannot read secret as admin | wrong or missing VAULT_ADMIN_TOKEN | check variable length, not value | retype the dev token; re-store secret if Vault restarted |

## Limits
- Lab only: dev-mode Vault has in-memory storage, a known root token, no TLS and no audit device, on a single node.
- The diagnostics route and plain HTTP are lab conveniences.
- Tested: refused connections and wrong identities, not blackholed networks, TLS failures, a sealed Vault or leader changes.
- A secret that was readable stays in the pod's memory until the process ends.

## Files
| Path | Purpose |
|------|---------|
| secrets/lab.env | pinned versions and application layout |
| secrets/kind-vault-lab.yaml, secrets/vault-values-dev.yaml | cluster and Vault configuration |
| secrets/k8s/flask-namespace-sa.yaml, secrets/k8s/flask-deployment.yaml | ServiceAccount and Deployment |
| secrets/vault/flask-app-read.hcl | the read-only policy |
| secrets/vault-setup.md, secrets/kubernetes-auth.md | setup and auth record |
| scripts/lab-up.sh, scripts/lab-down.sh | build and remove the lab |
| scripts/vault-k8s-auth-setup.sh | idempotent Vault configuration |
| scripts/verify-vault-lab.sh, scripts/verify-vault-k8s-auth.sh, scripts/verify-vault-runtime.sh | verifiers |
| scripts/vault-validation-tests.sh | unauthorized-access, invalid-secret and outage tests |
| scripts/check-docs.py | documentation consistency checks |
| docs/december-2026/ci-architecture.md | CI pipeline that builds, signs and records the image |

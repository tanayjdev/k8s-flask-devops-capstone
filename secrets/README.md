# Vault Runtime Secrets for the Flask App (DRAFT, finalized Day 25)

LAB ONLY: dev-mode Vault in a local kind cluster. No cloud account, credentials or resources are needed.

## What this shows
The Flask app obtains a secret from Vault at runtime using its Kubernetes identity. No Vault token, password or secret value exists in the image, the Deployment, a Kubernetes Secret, the environment, the logs or Git.

## Files
| Path | Purpose |
|------|---------|
| secrets/vault-setup.md | kind + Vault dev deployment, pinned versions |
| secrets/kubernetes-auth.md | Kubernetes Auth method, role and policy (Day 12) |
| secrets/vault/flask-app-read.hcl | least-privilege read policy |
| secrets/k8s/flask-namespace-sa.yaml | namespace and ServiceAccount (token auto-mount disabled) |
| secrets/k8s/flask-deployment.yaml | lab Deployment with the projected Vault token |
| scripts/vault-k8s-auth-setup.sh | idempotent Vault configuration (re-run after any Vault restart) |
| scripts/verify-vault-k8s-auth.sh | checks auth method, role, policy and login enforcement |
| scripts/verify-vault-runtime.sh | checks runtime retrieval and that the value appears nowhere it should not |
| scripts/vault-validation-tests.sh | unauthorized-access, invalid-secret and Vault-outage tests (lab; cleans up after itself) |
| ./vault_secrets.py | Vault client (standard library only) |
| ./vault_blueprint.py | optional lab diagnostics route /vault/status |
| tests/test_vault_secrets.py | unit tests against a fake Vault |

## Runtime flow
1. The kubelet projects a Kubernetes-signed JWT (audience vault, 600 s) at /var/run/secrets/vault/token and refreshes it before expiry.
2. The app posts the role name and the JWT to auth/kubernetes/login.
3. Vault has the Kubernetes API server validate the JWT (TokenReview) and checks it against the role: ServiceAccount flask-app, namespace flask-app, audience vault.
4. Vault returns a client token (15 min, only policy flask-app-read). It is kept in memory only.
5. The app reads secret/data/flask-app/config (KV v2) and caches the result for VAULT_CACHE_TTL_SECONDS.
6. If the token is rejected once, the app logs in again and retries once; the token cannot be renewed because the default policy is not attached.

## Configuration (environment variables)
| Variable | Default | Meaning |
|----------|---------|---------|
| VAULT_ADDR | required | Vault base URL |
| VAULT_ROLE | required | Vault Kubernetes Auth role |
| VAULT_SECRET_PATH | required for /vault/status and the check CLI | KV path under the mount, for example flask-app/config |
| VAULT_JWT_PATH | /var/run/secrets/vault/token | projected token file |
| VAULT_KV_MOUNT / VAULT_AUTH_MOUNT | secret / kubernetes | mount names |
| VAULT_TIMEOUT_SECONDS | 3 | per-request timeout |
| VAULT_CACHE_TTL_SECONDS | 60 | how long a fetched value is reused (the lab Deployment uses 5) |
| VAULT_STALE_GRACE_SECONDS | 0 | extra seconds a cached value may be served if Vault is unreachable; 0 means fail closed |
| VAULT_FAILURE_BACKOFF_SECONDS | 5 | after a failed read, serve the stale value (if allowed) or the same error for this many seconds without calling Vault again; the lab Deployment uses 2 |
| VAULT_ALLOW_INSECURE_HTTP | false | must be true to use http:// (lab only; dev-mode Vault has no TLS) |
| VAULT_CACERT | unset | CA file for https |
| VAULT_STATUS_ENDPOINT | unset | true registers the /vault/status diagnostics route |
| VAULT_LOG_LEVEL | INFO | log level for the vault_secrets logger |

The integration is inactive unless VAULT_ADDR is set.

## Logging and handling rules
- Values are SecretStr objects; str, repr and format print a redaction marker. Call reveal() only at the point of use.
- The module logs events and metadata only (path, version, key count, error category). It never logs values, JWTs or client tokens.
- Error objects carry a category and HTTP status, never a response body.
- /vault/status returns only: ok, version, keys_loaded, loaded_age_seconds (or ok=false and an error category). It must not be exposed outside the lab.

## Error categories
auth_denied, permission_denied, secret_missing, key_missing, secret_invalid, vault_unreachable, vault_unavailable, vault_redirect, vault_http_error, jwt_unavailable, bad_response, and config_* for invalid settings. The behavior of each under failure is tested on Day 14.

## Run the lab
1. Create the cluster and Vault: see secrets/vault-setup.md.
2. Configure Kubernetes Auth: VAULT_ADMIN_TOKEN=... scripts/vault-k8s-auth-setup.sh
3. Store a test secret as admin (a random value, fed through stdin so it never appears in a command line):
   jq -n --arg v "$(openssl rand -base64 24)" '{demo_token: $v}' | kubectl --context kind-vault-lab -n vault exec -i vault-0 -c vault -- env VAULT_ADDR=http://127.0.0.1:8200 VAULT_TOKEN="$VAULT_ADMIN_TOKEN" vault kv put secret/flask-app/config -
4. Build the image, load it with kind load docker-image, then kubectl apply -f secrets/k8s/flask-namespace-sa.yaml -f secrets/k8s/flask-deployment.yaml
5. Verify: VAULT_ADMIN_TOKEN=... APP_PORT=5000 VMOD=vault_secrets scripts/verify-vault-runtime.sh

## Tests
PYTHONPATH=. python3 -m unittest -v tests.test_vault_secrets

## Known limits (to be completed Day 25)
- Dev-mode Vault: in-memory storage, known root token, no TLS, no audit device. A restart wipes all data; re-run the setup script and re-store the secret.
- The diagnostics route and plain HTTP are lab conveniences only.
- Unauthorized-access and failure-mode results are documented on Day 14; cleanup and troubleshooting sections are completed on Day 25.

## Verification record (Day 13)
Run (UTC): 2026-12-09T18:15Z
```text
--- Kubernetes wiring ---
PASS  deployment rolled out
PASS  pod runs as ServiceAccount flask-app
PASS  no API token auto-mounted
PASS  projected token audience is exactly vault
PASS  projected token lifetime 600-3600 seconds
PASS  no credential-like env var names
PASS  no secretKeyRef or secretRef env sources
PASS  secret value absent from the deployment spec
PASS  secret value absent from the container environment
--- Runtime behavior ---
PASS  /vault/status returns 200 and ok=true
PASS  /vault/status exposes metadata fields only
PASS  /vault/status body does not contain the value
PASS  in-pod client reads the stored value (hash MATCH)
PASS  in-pod check rejects a wrong hash (MISMATCH)
--- Logs ---
PASS  logs record the load event (check is not vacuous)
PASS  logs do not contain the secret value
PASS  logs contain no JWT or Vault token patterns
--- Repository ---
PASS  secret value absent from tracked files
PASS  no dependency files changed
PASS  no VAULT_TOKEN usage in application code
RESULT: 20 PASS / 0 FAIL
```

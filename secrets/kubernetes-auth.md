# Vault Kubernetes Auth for the Flask ServiceAccount (Day 12, sanitized)

Status: DEV / LAB ONLY (dev-mode Vault in the local kind cluster vault-lab).
Date (UTC): 2026-12-09
Contains: configuration only. No JWTs, Vault tokens, CA material or reviewer credentials.

## Components
| Component | Value |
|-----------|-------|
| Namespace / ServiceAccount | flask-app / flask-app (secrets/k8s/flask-namespace-sa.yaml) |
| ServiceAccount token mounting | disabled by default; no static token Secret exists |
| Vault auth method | kubernetes, mounted at auth/kubernetes |
| Vault role | flask-app |
| Vault policy | flask-app-read (secrets/vault/flask-app-read.hcl) |
| Reapply after a Vault restart | scripts/vault-k8s-auth-setup.sh |

## Login flow
1. The Flask pod holds a Kubernetes-signed JWT for the flask-app ServiceAccount: sub is system:serviceaccount:flask-app:flask-app, aud is vault, lifetime 10 minutes in the tests.
2. The app posts the role name and the JWT to auth/kubernetes/login.
3. Vault does not hold the cluster signing key. It sends the JWT to the Kubernetes TokenReview API, authenticating with its own pod ServiceAccount token (ClusterRole system:auth-delegator via the chart's server ClusterRoleBinding).
4. Kubernetes validates signature, expiry and audience and returns the identity.
5. Vault checks the identity against the role bindings below and issues a short-lived Vault token carrying only the role's policy.
6. The app uses that token for reads and logs in again when it expires. No Vault token is stored in the image, a manifest or a Secret.

## Auth configuration (read back from the live Vault)
```json
{
  "disable_iss_validation": true,
  "disable_local_ca_jwt": false,
  "issuer": "",
  "kubernetes_ca_cert": "",
  "kubernetes_host": "https://kubernetes.default.svc:443",
  "pem_keys": [],
  "token_reviewer_jwt_set": false,
  "use_annotations_as_alias_metadata": false
}
```
Vault uses its own pod's ServiceAccount token and CA to call TokenReview, so no reviewer JWT is stored in the configuration.

## Role (read back from the live Vault)
```json
{
  "alias_metadata": {},
  "alias_name_source": "serviceaccount_uid",
  "audience": "vault",
  "bound_service_account_names": [
    "flask-app"
  ],
  "bound_service_account_namespace_selector": "",
  "bound_service_account_namespaces": [
    "flask-app"
  ],
  "token_bound_cidrs": [],
  "token_explicit_max_ttl": 0,
  "token_max_ttl": 1800,
  "token_no_default_policy": true,
  "token_num_uses": 0,
  "token_period": 0,
  "token_policies": [
    "flask-app-read"
  ],
  "token_ttl": 900,
  "token_type": "default"
}
```

| Binding | Value | Why |
|---------|-------|-----|
| bound_service_account_names | flask-app (exact) | only this identity |
| bound_service_account_namespaces | flask-app (exact) | a same-named ServiceAccount elsewhere does not qualify |
| audience | vault | tokens minted for the API server (or any other audience) are rejected |
| token_policies | flask-app-read | the only policy attached |
| token_no_default_policy | true | no token self-service or other default grants |
| token_ttl / token_max_ttl | 15m / 30m | short-lived; the app re-authenticates |

## Policy
```hcl
# KV version 2 stores values under secret/data/<path>. Read-only, one application prefix.
path "secret/data/flask-app/*" {
  capabilities = ["read"]
}
```
KV version 2 stores values under secret/data/..., so the policy path includes data/. Vault is deny-by-default: other applications' paths, KV metadata, sys/ and auth/ are all denied.

## Planned token presentation (Day 13, not yet implemented)
The Flask Deployment will name the flask-app ServiceAccount and receive a projected token:
```yaml
volumes:
  - name: vault-token
    projected:
      sources:
        - serviceAccountToken:
            path: token
            audience: vault
            expirationSeconds: 600
```

## Verification (scripts/verify-vault-k8s-auth.sh, run 2026-12-09T17:41Z)
```text
--- Kubernetes side ---
PASS  ServiceAccount flask-app/flask-app exists
PASS  ServiceAccount does not auto-mount an API token
PASS  ServiceAccount references no static token Secret
PASS  no long-lived SA-token Secrets in flask-app
PASS  Vault's ServiceAccount has system:auth-delegator
--- Vault auth method and role ---
PASS  kubernetes auth method enabled
PASS  config: kubernetes_host is https
PASS  config: Vault uses its own pod token and CA (no stored reviewer JWT)
PASS  role: bound to exactly ServiceAccount flask-app
PASS  role: bound to exactly namespace flask-app
PASS  role: no wildcard in any binding
PASS  role: audience is exactly vault
PASS  role: policies are exactly [flask-app-read]
PASS  role: default policy is not attached
PASS  role: token TTL <= 15m and max TTL <= 30m
--- Policy text ---
PASS  policy: exactly one path, the app's KV v2 data prefix
PASS  policy: read is the only capability
PASS  policy: no sys/, auth/ or wildcard capability
--- Live login and enforcement (temporary port-forward 127.0.0.1:18201) ---
PASS  valid ServiceAccount JWT logs in and yields a Vault token
PASS  issued token carries exactly [flask-app-read]
PASS  issued token TTL <= 15 minutes
PASS  login metadata names the expected ServiceAccount and namespace
PASS  token: only read on the app's KV v2 data path
PASS  token: denied on another application's path
PASS  token: denied on KV metadata
PASS  token: denied on Vault policy administration
PASS  token: denied on the auth role itself
PASS  wrong ServiceAccount (default) is rejected
PASS  wrong audience (API server default) is rejected
--- No static Vault credential in the repository ---
PASS  no Vault token patterns in tracked files
PASS  no VAULT_TOKEN usage in app code or manifests
PASS  committed ServiceAccount disables token auto-mount
PASS  no Secret objects in committed manifests
RESULT: 33 PASS / 0 FAIL
```

Manual checks performed: claims of a freshly minted token decoded without printing the token (sub, aud, lifetime); login through a loopback port-forward; token capabilities queried per path.

## What this does not prove yet
- An actual secret read by the Flask application (Day 13).
- The full unauthorized-access and failure-mode suite (Day 14). Only two quick negatives were run: wrong ServiceAccount, wrong audience.
- Anything about production: dev-mode Vault has no persistence, TLS or audit device, and the root token is known.

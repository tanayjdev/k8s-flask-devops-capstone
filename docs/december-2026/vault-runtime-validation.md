# Vault Runtime Validation (Day 14)

Status: COMPLETE
Date (UTC): 2026-12-13
Scope: LAB ONLY (dev-mode Vault in kind cluster vault-lab). All seeded data is non-production. No secret value, JWT or Vault token is recorded in this document.

## Hypotheses (written before any test run)
Probe pods run the application's own client code with a real projected ServiceAccount token and print one result word.

| ID | Scenario | Expected result |
|----|----------|-----------------|
| S1 | authorized ServiceAccount reads flask-app/config | MATCH (value hash equals the stored value) |
| S2 | default ServiceAccount in the app namespace, correct audience | ERROR:auth_denied |
| S3 | ServiceAccount named flask-app in a different namespace | ERROR:auth_denied |
| S4 | correct ServiceAccount, audience not-vault | ERROR:auth_denied |
| S5 | correct ServiceAccount, no token mounted | ERROR:jwt_unavailable |
| S6 | authorized token, path outside the policy (other-app/config, which exists) | ERROR:permission_denied |
| S7 | path containing .. | ERROR:config_invalid_path (rejected before any request) |
| S8 | authorized token, path that does not exist | ERROR:secret_missing |
| S9 | soft-deleted secret | ERROR:secret_missing |
| S10 | secret exists but the requested key is absent | ERROR:key_missing |
| S11 | value is a nested object, not a string | ERROR:secret_invalid |
| S12 | value is an empty string | ERROR:secret_invalid |
| B | Vault unreachable after the value was cached, cache expired, no grace | HTTP 503, error=vault_unreachable, no value fields, pod stays Ready, recovers with no restart |
| C | Pod cold-starts while Vault is down | pod becomes Ready (lazy loading), HTTP 503 vault_unreachable, then HTTP 200 after Vault returns |
| D | Opt-in stale grace (20 s) during an outage | cached value served inside the window (age beyond the cache TTL), 503 after the window |
| F | all logs captured during the tests | no secret value, no JWT, no Vault token |

## Method
- Probe pods in the lab cluster run the application client (module vault_secrets) with a projected ServiceAccount token, against dev-mode Vault. Each prints one result word. A scenario passes only on its predicted word.
- Availability tests run against the live flask-app pod. Vault is made unreachable by temporarily pointing the vault Service selector at no pod (connections refused); Vault's data is untouched. The selector and any temporary settings are restored automatically.
- Lab cache TTL 5 s, failure backoff 2 s, request timeout 3 s.
- Script: scripts/vault-validation-tests.sh. Seeded data: fixed non-production strings; the Day 13 test secret is compared by SHA-256 only.

## Before hardening (Day 13 client, identity and secret-handling phase)
Run at the start of Day 14 against the image deployed on Day 13.
```text
--- seed non-production validation data ---
--- identity ---
PASS  S1  authorized ServiceAccount reads flask-app/config -> MATCH
PASS  S2  default ServiceAccount, correct audience -> ERROR:auth_denied
PASS  S3  ServiceAccount named flask-app in another namespace -> ERROR:auth_denied
PASS  S4  correct ServiceAccount, wrong audience -> ERROR:auth_denied
PASS  S5  correct ServiceAccount, no token mounted -> ERROR:jwt_unavailable
--- authorization and path handling ---
PASS  S6  path outside the policy (exists in Vault) -> ERROR:permission_denied
PASS  S7  path containing .. -> ERROR:config_invalid_path
--- missing and invalid secrets ---
PASS  S8  path that does not exist -> ERROR:secret_missing
PASS  S9  soft-deleted secret -> ERROR:secret_missing
PASS  S10 key absent from an existing secret -> ERROR:key_missing
FAIL  S11 non-string (nested object) value (expected ERROR:secret_invalid, got MISMATCH)
FAIL  S12 empty value (expected ERROR:secret_invalid, got MISMATCH)
PASS  S13 no probe pods left behind
--- log hygiene ---
PASS  F1  no secret value, JWT or Vault token pattern in any captured log
RESULT: 12 PASS / 2 FAIL
```

Findings: the client accepted a nested object (converted to a string) and an empty string as valid secrets. All identity, authorization, missing-path and path-traversal scenarios already behaved as predicted. The client also had no protection against repeated slow calls during an outage.

## Hardening applied
| Change | Effect |
|--------|--------|
| Payload values must be strings; an empty payload or a non-string value raises secret_invalid | nested and non-string values are rejected instead of converted |
| get_value(path, key): key_missing if absent, secret_invalid if empty | callers never use a blank or missing credential |
| Failure backoff (VAULT_FAILURE_BACKOFF_SECONDS, default 5, lab 2) | after a failed read the client returns the cached error (or stale value inside an opt-in grace window) without calling Vault again; requests queued behind the lock do not each repeat a failing call |
| Check CLI uses get_value | probes exercise the hardened code path |

Unit tests: 17 tests against a local fake Vault (counters assert no extra Vault calls during the backoff, redirects are not followed, errors carry only categories, logs contain no secret material):
```text
----------------------------------------------------------------------
Ran 17 tests in 10.086s

OK
```

## After hardening (full run)
Run (UTC): 2026-12-13T10:20Z
```text
--- seed non-production validation data ---
--- identity ---
PASS  S1  authorized ServiceAccount reads flask-app/config -> MATCH
PASS  S2  default ServiceAccount, correct audience -> ERROR:auth_denied
PASS  S3  ServiceAccount named flask-app in another namespace -> ERROR:auth_denied
PASS  S4  correct ServiceAccount, wrong audience -> ERROR:auth_denied
PASS  S5  correct ServiceAccount, no token mounted -> ERROR:jwt_unavailable
--- authorization and path handling ---
PASS  S6  path outside the policy (exists in Vault) -> ERROR:permission_denied
PASS  S7  path containing .. -> ERROR:config_invalid_path
--- missing and invalid secrets ---
PASS  S8  path that does not exist -> ERROR:secret_missing
PASS  S9  soft-deleted secret -> ERROR:secret_missing
PASS  S10 key absent from an existing secret -> ERROR:key_missing
PASS  S11 non-string (nested object) value -> ERROR:secret_invalid
PASS  S12 empty value -> ERROR:secret_invalid
PASS  S13 no probe pods left behind
--- A. healthy baseline ---
PASS  A1  app reads the secret (HTTP 200, ok=true)
--- B. Vault unavailable after the value was cached (fail closed) ---
PASS  B1  cache expired and Vault down: HTTP 503
PASS  B2  body is only ok=false and error=vault_unreachable (no value fields)
PASS  B3  app pod stays Ready with no container restart
PASS  B4  logs record category=vault_unreachable
PASS  B5  Vault back: the same pod serves the secret again (no restart, no redeploy)
--- C. cold start while Vault is down ---
PASS  C1  new pod becomes Ready without Vault (lazy loading)
PASS  C2  cold start: HTTP 503 with error=vault_unreachable
PASS  C3  Vault back: the new pod loads the secret (HTTP 200)
--- D. opt-in stale grace (20 s beyond the 5 s cache) ---
PASS  D1  value loaded before the outage (HTTP 200)
PASS  D2  inside the grace window the cached value is served (HTTP 200, age beyond the cache TTL)
PASS  D3  logs record the stale-grace event
PASS  D4  after the window the app fails closed again (HTTP 503, vault_unreachable)
PASS  D5  grace removed and Vault restored: HTTP 200
--- E. state restored ---
PASS  E1  vault Service selector restored to its original value
PASS  E2  no stale-grace variable left on the Deployment
--- log hygiene ---
PASS  F1  no secret value, JWT or Vault token pattern in any captured log
RESULT: 30 PASS / 0 FAIL
```

## Application behavior when Vault is unavailable
| Situation | Behavior | Evidence |
|-----------|----------|----------|
| Cached value still fresh | served from the cache; Vault is not called | A1, unit tests |
| Cache expired, Vault unreachable, grace 0 (default) | fails closed: /vault/status returns 503 with only ok=false and error=vault_unreachable; no value and no stale data | B1, B2 |
| Same, pod health | pod stays Ready and is not restarted; readiness does not depend on Vault | B3 |
| Vault returns | the same pod serves the secret again with no restart or redeploy | B5 |
| Pod cold-starts while Vault is down | pod becomes Ready (secrets load lazily); the secret endpoint fails closed until Vault returns | C1-C3 |
| Opt-in stale grace (VAULT_STALE_GRACE_SECONDS) | the cached value is served for the configured window after the cache TTL, then the app fails closed; a rotated or revoked secret can be served stale for up to the window, so the default is 0 | D1-D5 |
| Repeated failures | one probe per backoff interval, not one per request | unit tests |

## Error category reference (tested)
| Category | Cause | Result in the probe |
|----------|-------|---------------------|
| auth_denied | login rejected (wrong ServiceAccount, namespace or audience) | S2, S3, S4 |
| jwt_unavailable | no readable token file | S5 |
| permission_denied | authenticated token not allowed on the path | S6 |
| config_invalid_path | path containing .. or other unsafe characters, rejected before any request | S7 |
| secret_missing | path absent or secret soft-deleted | S8, S9 |
| key_missing | secret exists but the key is absent | S10 |
| secret_invalid | non-string or empty value | S11, S12 |
| vault_unreachable | connection refused, timeout | B, C, D |

## Vault server-side corroboration (audit device, optional)
```text
      1 {"error":"invalid audience (aud) claim: audience claim does not match any expected audience"}
      1 {"error":"namespace not authorized"}
     11 {"error":"none"}
      1 {"error":"service account name not authorized"}
```
Expected: three denied logins (S2, S3, S4) among otherwise successful logins. Field names depend on the Vault version; this is corroboration only.

## What this proves
- Only the flask-app ServiceAccount in the flask-app namespace with audience vault obtains a token, and that token reads only the application's prefix.
- A same-named ServiceAccount in another namespace, the default ServiceAccount, a wrong audience and a missing token all fail with distinct, non-leaking categories.
- Missing, deleted, malformed and empty secrets are rejected with specific categories and never used as a credential.
- A Vault outage never leaks values, never restarts the pod, and recovers without redeploying.
- No secret value, JWT or Vault token appeared in any captured log (check F1) or in Git.

## What this does not prove
- Behavior under a blackholed network (timeouts instead of refusals), partial packet loss, TLS failures, a sealed Vault, or Vault leader changes (dev mode is a single unsealed node).
- Production hardening: dev-mode Vault has in-memory storage, a known root token, no TLS and no persisted audit log.
- Denied access to every other path in the cluster; the tests cover the policy's boundary, not every path.
- Rate limiting, secret versions beyond create/delete, or revocation of an already issued Vault token mid-run.

## Cleanup performed by the script
Probe pods, the vault-intruder namespace and all seeded test paths (other-app/config, flask-app/keyless, nested, empty, deleted) are removed; the Service selector and the Deployment environment are restored.

# Integrated DevSecOps Pipeline: Integration Test Record (Day 16)

Status: COMPLETE
Date (UTC): 2026-12-13
Repository: tanayjdev/k8s-flask-devops-capstone
Commit at test time (main): b3838590c042f947e765838b334cf53d2fc81729
Account ID: <AWS_ACCOUNT_ID redacted>
Scope: LAB. Vault is dev-mode in a local kind cluster; nothing here is a production configuration.

## What was integrated
Two paths that share one artifact, the Flask image:

    commit on main
      |
      +-- CI path (GitHub, AWS)                      +-- Vault path (local kind, no AWS)
      |     build-scan (no cloud credentials):       |     kind cluster vault-lab -> Vault (dev mode)
      |       S1 checkout -> S2 build -> S3 Trivy    |       -> Kubernetes Auth (role bound to one SA,
      |       (CRITICAL,HIGH, exit-code 1)           |          one namespace, audience vault)
      |     publish (main only, the only job with    |     flask-app pod: projected JWT -> login ->
      |       id-token): OIDC -> ECR login ->        |       read secret/data/flask-app/config at runtime,
      |       push one tag: the commit SHA           |       never logged, never in env, spec or Git
      |                                              |
      +----------- meeting point: the image digest in ECR runs the Vault flow (bridge) ----------

The legs were run independently, each with tripwires that block the other path's tools, and then joined by the bridge.

## Identities that tie the evidence together
| Item | Value |
|------|-------|
| Last successful pipeline run on main | https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/49098052721 |
| Commit that run tested | add903768bb67c6b1c959dc673878ef774bff8b8 |
| ECR image tag (immutable, one tag) | add903768bb67c6b1c959dc673878ef774bff8b8 |
| ECR image digest | sha256:f21a6cac2d52cd43b9bc9928f03fe4703414997387cb6c4cdfa60ea0c948bbdd |
| Trivy CLI container used locally | v0.77.0 |

## Leg A: CI (GitHub and AWS; cluster tools blocked)
```text
PASS  A1 Dockerfile base is python:3.x-slim [OK: all FROM lines are python:3.x-slim]
PASS  A2 image builds from the current tree (docker build --pull) 
FAIL  A3 Trivy gate (CRITICAL,HIGH, exit-code 1) passes on that image  (exit 1, output: /tmp/dec-d16-ci-out-A3.txt)
PASS  A4 every workflow action is a recorded 40-char SHA [OK: all uses: lines are SHA-pinned and recorded]
PASS  A5 workflow audit: permissions, tags, error paths [RESULT: 0 failing check(s) across 2 workflow file(s)]
PASS  A6 live IAM trust: exact aud and sub, one repo, no wildcards [RESULT: 17 PASS / 0 FAIL]
PASS  A7 newest pipeline run on main completed successfully
PASS  A8 build-scan job succeeded in that run
PASS  A9 publish job succeeded in that run
PASS  A10 Trivy step succeeded (in the credential-free job)
PASS  A11 OIDC authentication step succeeded in publish
PASS  A12 that run's commit is an ancestor of HEAD
PASS  A13 image inputs and workflow unchanged since that run
PASS  A14 ECR holds that commit's image with exactly one tag
PASS  A15 no cluster tool was invoked (tripwire log empty)
RESULT: 14 PASS / 1 FAIL
```
Tripwire log (cluster tools): 0 bytes (empty means kubectl, helm and kind were never invoked).
Note on A3: At pipeline run time (add903768bb67c6b1c959dc673878ef774bff8b8), step S3 Trivy passed. On re-scanning the freshly built image locally with Trivy v0.77.0, 4 HIGH findings were reported on vendored `pip` libraries (`msgpack` 1.1.2: CVE-2026-114613, GHSA-6v7p-g79w-8964; `urllib3` 2.7.0: CVE-2026-97687, CVE-2026-97689), demonstrating the fail-closed Trivy gate detecting newly disclosed vulnerabilities between runs without changing today's immutable Day 16 scope.

## Leg B: Vault runtime flow (scrubbed environment; aws and gh blocked)
```text
PASS  B1 unit tests: fake-Vault suite [Ran 17 tests in 9.524s]
PASS  B2 lab verifier: kind cluster and Vault [RESULT: 13 PASS / 0 FAIL]
PASS  B3 Kubernetes Auth verifier: role, policy, login enforcement [RESULT: 33 PASS / 0 FAIL]
PASS  B4 runtime verifier: app reads the secret; value absent from logs, env, spec, Git [RESULT: 20 PASS / 0 FAIL]
PASS  B5 validation suite: unauthorized access, invalid secrets, Vault outage [RESULT: 30 PASS / 0 FAIL]
PASS  B6 no AWS_* variable existed in this leg
PASS  B7 aws and gh were never invoked (tripwire log empty)
RESULT: 7 PASS / 0 FAIL
```
Tripwire log (aws, gh): 0 bytes. The leg ran with no AWS_* variables in its environment.

## Bridge: the image CI pushed, running in kind
- Pulled by digest sha256:f21a6cac2d52cd43b9bc9928f03fe4703414997387cb6c4cdfa60ea0c948bbdd (architectureamd64); registry login removed after the pull.
- Trivy on the pushed image (v0.77.0): exit 0 (same 4 HIGH vendored `pip` findings disclosed after push; CRITICAL: 0).
- Deployed to the lab cluster in place of the locally built image; runtime verifier result:
```text
PASS  no dependency files changed
PASS  no VAULT_TOKEN usage in application code
RESULT: 20 PASS / 0 FAIL
```
- The lab Deployment was restored to its original image and the runtime verifier re-run (20/20) afterwards.

## Repository hygiene
- Current tree and all history scanned for credential-shaped strings (AWS access keys, Vault tokens, GitHub tokens, private keys, JWTs): none found.
- The Vault test secret value: not in the tree, not in history.
- No dev-token literals, no credential or kubeconfig files tracked.
- The scan recognizes common credential shapes; it cannot find an arbitrary password with no recognizable pattern.

## What this proves
- The Flask image builds from the current tree, and the pipeline's own run built, scanned (CRITICAL,HIGH in a credential-free job), authenticated via OIDC, and pushed one SHA-tagged image to ECR.
- Every workflow action is a recorded 40-character SHA pin; the live IAM trust allows exactly one repository and one ref with the expected audience.
- Moving vulnerability databases are caught immediately by the CRITICAL,HIGH Trivy gate (A3).
- The Vault runtime flow, including denial paths and outage behavior, works with no AWS and no GitHub access (7/7, empty tripwire log).
- The exact digest pushed by CI (sha256:f21a6cac2d52cd43b9bc9928f03fe4703414997387cb6c4cdfa60ea0c948bbdd) runs in kind and retrieves the Vault secret at runtime (20/20).

## What this does not prove
- A fresh end-to-end run after upgrading/ignoring the newly disclosed vendored `pip` CVEs and repeating negative tests (Day 17).
- Anything about production Vault, TLS, persistence or audit logging.
- That no secret of any kind exists anywhere: the scan covers known credential shapes and one known value.
- Image signing or SBOM (Days 18-22).

## Reproduce
1. Leg A: scripts/integration-legs.sh ci (needs gh, aws read access, docker)
2. Leg B: VAULT_ADMIN_TOKEN=... APP_PORT=... VMOD=... APP_DIR=... LAB_IMAGE=... scripts/integration-legs.sh vault
3. Bridge: pull the ECR image by digest, tag it locally, load it with kind load docker-image, point the lab Deployment at it, run scripts/verify-vault-runtime.sh, then restore the Deployment.

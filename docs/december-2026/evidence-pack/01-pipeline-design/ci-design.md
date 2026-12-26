# CI Design: Flask Capstone (Build -> Trivy -> OIDC -> ECR)

Status: FINAL (as built). The as-built description, with generated tables, is docs/december-2026/ci-architecture.md; section 12 lists what changed since this design.
Repository: github.com/tanayjdev/k8s-flask-devops-capstone

## 1. Goal and non-goals

Goal: an image reaches ECR only if (a) it was built in CI from the commit being tested, (b) it passed a fail-closed Trivy scan, and (c) CI authenticated to AWS with short-lived OIDC credentials.

Non-goals (Must track): cluster deployment (January Argo CD), static AWS keys, mutable tags, pushing from any branch other than main.

Stretch extension point: Syft SBOM, Cosign signing and digest verification attach AFTER S6 only (Days 18-22). They never run before the scan gate.

## 2. Pipeline order

    build-scan job  (NO cloud credentials)
      S1 Checkout -> S2 Local build -> S3 Trivy scan -> H1 save + upload image
                                           |
                        any failure here => publish job never starts
                                           v
    publish job  (needs: build-scan; main only; the ONLY job with id-token)
      H2 download + load + verify image ID -> S4 OIDC auth -> S5 ECR login -> S6 push

| ID | Stage | Job | Cloud credentials in scope | On failure |
|----|-------|-----|----------------------------|------------|
| S1 | Checkout | build-scan | none | job fails; publish skipped |
| S2 | Local Docker build (python:3.x-slim) | build-scan | none | job fails; publish skipped |
| S3 | Trivy scan, CRITICAL,HIGH, exit-code 1 | build-scan | none | job fails; publish skipped |
| S4 | AWS OIDC authentication | publish | short-lived STS credentials created here | job fails; S5 and S6 skipped |
| S5 | ECR login | publish | STS credentials | job fails; S6 skipped |
| S6 | Push single tag: github.sha | publish | STS credentials | job fails; no tag created |

Handoff stages (credential-free, not part of the S1-S6 order):
- H1 (build-scan, after S3 passes): record the image ID, docker save, upload artifact.
- H2 (publish, before S4): download, docker load, compare image ID with the one recorded in H1. A mismatch fails the job before any AWS call.

Invariant: the image that was scanned is the image that is pushed. The comparison mechanism is finalized on Day 5.

## 3. Trust boundaries

Zone A, build-scan: runs untrusted-by-default code (third-party actions, build steps).
- permissions: contents: read (NO id-token)
- no AWS secrets, no AWS environment variables, no role ARN used

Zone B, publish: runs only after Zone A succeeded.
- permissions: id-token: write, contents: read
- the only place AWS credentials ever exist, and they are short-lived

Workflow-level default: permissions: {} . Each job grants only what it needs.

## 4. Why Trivy executes before AWS authentication and ECR push

1. Structural: publish declares needs: build-scan. If build-scan fails, is cancelled, or is skipped, publish is skipped. No always() or failure() condition is allowed on publish.
2. Credential absence: build-scan has no id-token permission and no AWS secrets, so nothing in it (including Trivy) can obtain AWS credentials, even if compromised.
3. Evidence: Day 10 (vulnerable image: Trivy fails, no tag in ECR) and Day 17 (re-run) test this empirically.

## 5. Fail-closed definition

| Condition | Outcome |
|-----------|---------|
| Trivy finds CRITICAL or HIGH | S3 exits non-zero; build-scan fails; publish skipped |
| Trivy error (DB download failure, timeout, unreadable image) | step fails; same result. A scan that did not run is a failed scan |
| Build fails | build-scan fails; publish skipped |
| build-scan cancelled or skipped | publish skipped |
| Artifact transfer failure or image ID mismatch | publish fails at H2, before S4 |
| OIDC denied (aud or sub mismatch) | S4 fails; S5 and S6 skipped |
| ECR login fails | S6 skipped |

Rules: no continue-on-error on any stage. No warn-only mode. No exceptions at design time; any future exception must be explicit, justified, and recorded.

## 6. Image tag policy

- The only pushed tag is ${{ github.sha }} (the full 40-character commit SHA).
- Forbidden: latest, branch names, version aliases, pushing all tags.
- Local image name: flask-capstone:${{ github.sha }} (never pushed under this name).
- Remote reference: <AWS_ACCOUNT_ID <registry>/k8s-flask-devops-capstone:${{ github.sha }}
- ECR tag mutability required: IMMUTABLE. State at design time: NOT_CREATED_YET. Enabled on Day 7 before the first push.
- Consequence: re-running a workflow for a commit that already pushed fails at S6 (tag exists). Retrying requires a new commit. This is intended.

## 7. OIDC identity contract (JSON authored on Day 6)

| Item | Value |
|------|-------|
| Provider URL | https://token.actions.githubusercontent.com |
| aud (exact) | sts.amazonaws.com |
| sub (exact, StringEquals, no wildcard) | repo:tanayjdev/k8s-flask-devops-capstone:ref:refs/heads/main |
| Role | dedicated, single-purpose (ECR push for this repo only) |
| Permissions | ecr:GetAuthorizationToken, plus the minimal push actions scoped to ONE repository ARN |
| Forbidden | static AWS keys, AWS keys in GitHub secrets, wildcard sub, repo:*, ecr:* |

## 8. Triggers and event rules

- push (any branch): build-scan runs (Day 10 needs a test branch).
- publish runs only when github.event_name == 'push' and github.ref == 'refs/heads/main'.
- pull_request: build-scan only; never publish. pull_request_target is not used.
- Defense in depth: even if publish ran on another ref, the sub condition denies the role.
- Consequence: Day 7's first successful push requires the workflow to run on main.

## 9. ECR no-push-on-failure criteria (used on Days 10 and 17)

All four must hold after a deliberately failing run:
1. The Trivy step conclusion is failure.
2. The publish job conclusion is skipped.
3. aws ecr describe-images --image-ids imageTag=<tested sha> returns ImageNotFoundException.
4. aws ecr list-images count equals the count taken immediately before the test.

ECR baseline at design time: 0 images (re-measure right before Day 10).

## 10. Traceability

| Requirement | Implemented | Proven |
|-------------|-------------|--------|
| Least-privilege permissions, workflow skeleton | Day 3 | Day 9 |
| All actions pinned to verified SHAs | Day 4 | Day 9, 31 |
| Local build + fail-closed Trivy | Day 5 | Day 10 |
| OIDC trust restricted by sub and aud | Day 6 | Day 8 |
| OIDC auth + gated ECR push, sha tag only | Day 7 | Day 7, 17 |
| No push on Trivy failure | Days 5, 7 | Day 10 |

## 5. Recorded Trivy Policy Exception (Unfixed Upstream Base-OS CVEs)

- **Decision:** Enable `ignore-unfixed: true` (`--ignore-unfixed`) in S3 (`aquasecurity/trivy-action`) and `scripts/trivy-local.sh` while keeping `--severity CRITICAL,HIGH` and `--exit-code 1` strictly fail-closed.
- **Justification:** After upgrading to `python:3.12-slim` (`debian 13.8`), running `apt-get upgrade -y`, removing `curl`, and upgrading Python packaging tools (`setuptools>=78.1.1`, `wheel>=0.46.2`, `jaraco.context>=6.1.0`), the Python application layer has **0 CRITICAL and 0 HIGH** vulnerabilities. The remaining HIGH findings in `debian 13.8` (`util-linux`, `ncurses`, `sqlite`, `systemd`, `perl-base`) have upstream status `affected` or `fix_deferred` with no `Fixed Version` released by Debian.
- **Guardrail preserved:** Any `CRITICAL` or `HIGH` vulnerability with an available fix (in either OS packages or Python libraries) still exits `1` and blocks `publish`, as proven by `docs/december-2026/trivy-local-test.md`.
- **Recorded `.trivyignore` entry (`CVE-2025-47273`):** Trivy's CPython binary analyzer detects an embedded `setuptools 70.3.0` metadata string inside `libpython`, even though `setuptools>=78.1.1` (`84.2.1`) is installed in `site-packages` and `ensurepip` is unused at runtime. Scoped strictly to `CVE-2025-47273` in `.trivyignore`.

## 11. Stretch extension as built (Day 22)
The Section 1 extension point is now implemented: build-scan stays the only gate, sbom and publish both need it, publish signs and verifies the pushed digest after the push and binds it to the scanned image ID (S6c), and an evidence job ties the SBOM, digest and verified signature into one record. Details, evidence and limits: docs/december-2026/ci-stretch-integration.md. Day 25 finalizes this document.

## 12. Differences between this design and the as-built pipeline
| Design | As built | Where |
|--------|----------|-------|
| Six stages S1 to S6 in two jobs | plus sbom and evidence jobs; publish gained S6b-S9b | ci-architecture.md |
| Role permissions: push only | two read actions added for verification | iam-oidc-trust.md |
| Stretch steps attach after push | enforced by job graph | check-signing-stage.py |
| ECR count rises by 1 | rises by 2 (image + signature) | cosign-signing-stage.md |
| OIDC exact match | unchanged, re-proven live | verify-oidc-trust.sh |

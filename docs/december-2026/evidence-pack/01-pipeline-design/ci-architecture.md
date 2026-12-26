# CI Architecture (Final, As Built)

Status: FINAL
Date (UTC): 2026-12-24
Repository: [https://github.com/$](https://github.com/$){GH_REPO}

The tables between the generated markers come from the workflow file and the pin records (scripts/gen-ci-architecture.py); scripts/check-docs.py fails when they are stale.

## Pipeline order
```text
push or pull request
 +-- build-scan   [no cloud credentials]  checkout, python:3.x-slim build, Trivy (CRITICAL,HIGH, exit-code 1), save the scanned image
      +-- sbom        [no cloud credentials]  SPDX SBOM of the saved image, bound to the image ID recorded before the scan
      +-- publish     [main push only; the only job with OIDC]  OIDC, ECR login, push the commit-SHA tag,
      |                  digest cross-check, bind to the scanned image, sign the digest, verify the signature
      +-- evidence    [needs sbom and publish; no cloud credentials]  one record tying SBOM, digest and signature together
```
1. Every job after build-scan lists build-scan in needs, directly or transitively.
2. id-token write exists in exactly one job.
3. publish does not depend on sbom or evidence.
4. No job uses always(), failure() or continue-on-error.

<!-- BEGIN GENERATED: ci-architecture -->

## Jobs and trust boundaries

| Job | Needs | Runs when | Permissions | Cloud credentials | Steps |
|-----|-------|-----------|-------------|-------------------|-------|
| build-scan | none | every run | contents: read | none | 6 |
| sbom | build-scan | every run | contents: read | none | 4 |
| publish | build-scan | github.event_name == 'push' && github.ref == 'refs/heads/main' | id-token: write, contents: read | yes: GitHub OIDC, 900-second session | 14 |
| evidence | sbom, publish | every run | contents: read | none | 4 |

Outputs of the publish job (read by the evidence job): bound_via, digest, image_id, log_index, verified

## Steps

| Job | # | Step | Pinned action |
|-----|---|------|---------------|
| build-scan | 1 | S1 checkout | actions/checkout@3d3c42e5aac5 |
| build-scan | 2 | S2a assert base image is python:3.x-slim | shell |
| build-scan | 3 | S2 local build and record image ID | shell |
| build-scan | 4 | S3 Trivy scan (fail-closed, CRITICAL and HIGH) | aquasecurity/trivy-action@ed142fd0673e |
| build-scan | 5 | H1 verify image unchanged, then save | shell |
| build-scan | 6 | H1 upload image artifact | actions/upload-artifact@cf430e030ddb |
| sbom | 1 | SB0 checkout (scripts only) | actions/checkout@3d3c42e5aac5 |
| sbom | 2 | SB1 download the scanned image artifact | actions/download-artifact@9000827ccba6 |
| sbom | 3 | SB2 generate and validate the SBOM (offline, digest-pinned Syft) | shell |
| sbom | 4 | SB3 upload the SBOM artifact | actions/upload-artifact@cf430e030ddb |
| publish | 1 | H2a download image artifact | actions/download-artifact@9000827ccba6 |
| publish | 2 | H2b load image and verify it is the scanned image | shell |
| publish | 3 | S4a assert required configuration is present | shell |
| publish | 4 | S4 OIDC authentication (assume role, no static keys) | aws-actions/configure-aws-credentials@e1253824e5c1 |
| publish | 5 | S4b confirm the assumed role name (no account ID printed) | shell |
| publish | 6 | S5 ECR login | aws-actions/amazon-ecr-login@7290e214a610 |
| publish | 7 | S6 tag and push (commit SHA tag only) | shell |
| publish | 8 | S6b cross-check the pushed digest against the registry | shell |
| publish | 9 | S6c bind the pushed manifest to the scanned image | shell |
| publish | 10 | S7 install Cosign (pinned action, exact release) | sigstore/cosign-installer@881c63bd87e3 |
| publish | 11 | S7b assert the installed Cosign version | shell |
| publish | 12 | S8 sign the pushed digest (keyless, GitHub OIDC identity) | shell |
| publish | 13 | S9 verify the signature of the exact pushed digest | shell |
| publish | 14 | S9b negative control (a wrong identity must be rejected) | shell |
| evidence | 1 | EV0 checkout (scripts only) | actions/checkout@3d3c42e5aac5 |
| evidence | 2 | EV1 download the SBOM artifact | actions/download-artifact@9000827ccba6 |
| evidence | 3 | EV2 bind the SBOM to the pushed digest and write the evidence record | shell |
| evidence | 4 | EV3 upload the evidence record | actions/upload-artifact@cf430e030ddb |

## Verified action pins

| Action | Pinned commit (40 characters) | Release | Published | Browser check | Used by |
|---|---|---|---|---|---|
| actions/checkout | `3d3c42e5aac5ba805825da76410c181273ba90b1` | v7.0.1 | 2026-07-20 | YES 2026-12-07 | build-scan/S1, evidence/EV0, sbom/SB0 |
| aquasecurity/trivy-action | `ed142fd0673e97e23eac54620cfb913e5ce36c25` | v0.36.0 | 2026-04-22 | YES 2026-12-07 | build-scan/S3 |
| actions/upload-artifact | `cf430e030ddbb5b0abf93d22962f4752f3646cd9` | v7.0.2 | 2026-10-07 | YES 2026-12-07 | build-scan/H1, evidence/EV3, sbom/SB3 |
| actions/download-artifact | `9000827ccba6bdab643e8b6fd33ac0654aef8333` | v8.0.2 | 2026-10-07 | YES 2026-12-07 | evidence/EV1, publish/H2a, sbom/SB1 |
| aws-actions/configure-aws-credentials | `e1253824e5c10ff9df46874f81ed3ec929e19cfd` | v6.3.0 | 2026-09-15 | YES 2026-12-07 | publish/S4 |
| aws-actions/amazon-ecr-login | `7290e214a610b32bc0eef81748948b6d466a8783` | v2.2.0 | 2026-11-17 | YES 2026-12-07 | publish/S5 |
| actions/setup-python | `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` | v7.1.0 | 2026-10-22 | YES 2026-12-07 | not used in the workflow |
| azure/setup-helm | `2f5e7bc67f1f9972ab16657bb795f36d8f04de0e` | v5.1.0 | 2026-11-09 | YES 2026-12-07 (verified on official release branch) | not used in the workflow |
| sigstore/cosign-installer | `881c63bd87e38389154debd8331404ce7ca8a3ab` | v4.1.4 | 2026-11-24 | YES 2026-12-19 | publish/S7 |

### Tool pins

| Tool | Pin | Enforced by |
|---|---|---|
| Syft container | anchore/syft@sha256:e97e20b6e6d1699c60296b66ab337941724f9bd06ac279d893eda89601fc4b2a | SYFT_IMAGE in the sbom job; scripts/check-tool-pins.sh |
| Cosign release | v2.6.6 | COSIGN_VERSION in the publish job, asserted after install; scripts/check-tool-pins.sh |
| Syft image signature | NOT-FOUND | docs/december-2026/tool-pins.md |

## IAM trust restrictions

Trust policy (who may assume the role):

| Element | Value |
|---|---|
| Principal | arn:aws:iam::<AWS_ACCOUNT_ID>:oidc-provider/token.actions.githubusercontent.com |
| Action | sts:AssumeRoleWithWebIdentity |
| Condition operators | StringEquals (exact match; no wildcard operator) |
| token.actions.githubusercontent.com:aud | sts.amazonaws.com |
| token.actions.githubusercontent.com:sub | repo:tanayjdev@162029870/k8s-flask-devops-capstone@1396133953:ref:refs/heads/main |

Permissions (what the role can do once assumed):

| Statement | Actions | Resource |
|---|---|---|
| EcrAuthToken | ecr:GetAuthorizationToken | * |
| EcrPushSingleRepo | ecr:BatchCheckLayerAvailability, ecr:InitiateLayerUpload, ecr:UploadLayerPart, ecr:CompleteLayerUpload, ecr:PutImage | arn:aws:ecr:ap-south-1:<AWS_ACCOUNT_ID>:repository/k8s-flask-devops-capstone |
| EcrReadSingleRepoForSigning | ecr:BatchGetImage, ecr:GetDownloadUrlForLayer | arn:aws:ecr:ap-south-1:<AWS_ACCOUNT_ID>:repository/k8s-flask-devops-capstone |

<!-- END GENERATED: ci-architecture -->

## Image digest workflow
1. build-scan builds the image and records its image ID before any scan.
2. Trivy scans that image; CRITICAL or HIGH findings fail the job.
3. The scanned image is saved as a tarball with the recorded ID.
4. sbom generates an SPDX SBOM offline using digest-pinned Syft.
5. publish loads the tarball and verifies the image ID before any AWS call.
6. publish authenticates via OIDC and pushes the 40-character commit SHA tag to immutable ECR.
7. The digest is cross-checked against the registry's answer for that tag.
8. The pushed manifest is bound to the scanned image ID before signing.
9. Cosign signs the digest keylessly using GitHub OIDC.
10. Cosign verifies the exact digest under constrained workflow identity, plus a negative control.
11. evidence checks the SBOM against the published image ID and writes release-evidence.json.

## Failure semantics
| Failure | Result | What reaches ECR |
|---------|--------|------------------|
| Trivy finding or scanner error | build-scan fails; downstream skipped | nothing |
| OIDC denied | publish fails at auth | nothing |
| Image ID mismatch | publish fails before AWS call | nothing |
| Digest cross-check or binding fails | publish fails before signing | pushed image, unsigned |
| Signing or verification fails | publish fails | pushed image, unsigned or unverified |
| SBOM or evidence fails | run is red | image pushed and signed |

Signing is not atomic with the push.

## Evidence map
| Requirement | Documents | Checks |
|-------------|-----------|--------|
| Actions pinned | docs/december-2026/action-pins.md | scripts/check-action-pins.sh |
| python:3.x-slim base | docs/december-2026/trivy-local-test.md | scripts/check-dockerfile-base.sh |
| Trivy fails closed | docs/december-2026/trivy-no-push-test.md | scripts/audit-workflows.py, scripts/ci-order-proof.sh |
| OIDC trust | docs/december-2026/iam-oidc-trust.md, docs/december-2026/oidc-failure-test.md | scripts/verify-oidc-trust.sh |
| Immutable ECR push | docs/december-2026/ecr-push-evidence.md | scripts/review-ecr.py |
| Vault runtime secrets | secrets/README.md, docs/december-2026/vault-runtime-validation.md | scripts/verify-vault-runtime.sh |
| SBOM, signing, verification | docs/december-2026/sbom-generation.md, docs/december-2026/cosign-verification.md, docs/december-2026/ci-stretch-integration.md | scripts/sbom-check.sh, scripts/verify-cosign-digest.sh, scripts/check-signing-stage.py |
| Clean end-to-end run | docs/december-2026/end-to-end-regression.md | scripts/e2e-step-matrix.py, scripts/e2e-xref.py |
| Sanitized evidence pack | docs/december-2026/evidence-pack-build.md | scripts/verify-pack.py |

## Limits
- The SBOM is bound to the digest by an unsigned workflow record, not a signed attestation.
- A signature proves which workflow signed which digest, not that the code is safe.
- Digests differ on every run (no reproducible builds).

## Reproduce
1. Merge a commit to main without skip markers.
2. Run scripts/ci-order-proof.sh and scripts/e2e-step-matrix.py.
3. Run scripts/verify-cosign-digest.sh for the pushed digest.
4. Run scripts/check-docs.py.

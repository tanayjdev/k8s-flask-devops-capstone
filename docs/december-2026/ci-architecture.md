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

<- Findings: redacted literal registry-host example in ci-design.md line BEGIN GENERATED: ci-architecture -->
<- Findings: redacted literal registry-host example in ci-design.md line END GENERATED: ci-architecture -->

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

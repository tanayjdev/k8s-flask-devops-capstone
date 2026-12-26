# DevSecOps Evidence Pack: December 2026

Repository: https://github.com/tanayjdev/k8s-flask-devops-capstone
Built from commit: a96c2783afaa487fa87ca8ae8f5711b3ec0ebe81
Built on (UTC): 2026-12-26
Manual review: COMPLETED on 2026-12-26 by tanayjdev

A sanitized, self-verifying record of a Flask + Kubernetes (kind) + AWS ECR DevSecOps pipeline. Everything marked lab is a
local, dev-mode experiment and not a production configuration. The pack is a deterministic function of committed sources
(scripts/build-evidence-pack.py --check rebuilds it byte for byte from the commit above).

## Headline release (the final end-to-end regression run)

| Item | Value |
|------|-------|
| Workflow run | https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/51025746541 |
| Commit and ECR tag | a5734da7c8ace00e53e9bfd4273d13b995db8462 |
| ECR image digest | sha256:13fa625a25c423bdd9d71c845f6a99865c8a2a55d0b34a9b1c87b87171e7a197 |
| Scanned image ID | sha256:c4e62600e540b1ffa0ca0f41b2c4077871d0ed1a1bbcd3ae0521da6aaf19cd35 |
| Transparency log index | 4543848810 |
| Signer identity | https://github.com/tanayjdev/k8s-flask-devops-capstone/.github/workflows/devsecops-ci.yml@refs/heads/main |

## Start here

| Topic | Folder | What it shows | Key files |
|-------|--------|---------------|-----------|
| Design and hardening | 01-pipeline-design/ | Trivy runs before AWS authentication by design; every action is pinned to a verified 40-character SHA; a hardening review | ci-architecture.md, ci-design.md, action-pins.md, tool-pins.md, ci-hardening-review.md |
| OIDC trust | 02-oidc/ | The CI role trusts one repository and one ref (exact aud and sub, no wildcard); a near-miss subject was rejected, diagnosed and fixed | iam-oidc-trust.md, iam/*.json, oidc-failure-test.md |
| Fail-closed scanning | 03-trivy/ | A deliberately vulnerable image failed Trivy, publish never started, and no tag or digest reached ECR | trivy-local-test.md, trivy-no-push-test.md |
| Gated push | 04-ecr/ | The first push used OIDC, only the commit-SHA tag and an immutable repository, and added exactly one image | ecr-push-evidence.md |
| Runtime secrets (lab) | 05-vault/ | In a local kind cluster a Flask pod logs in to Vault with its Kubernetes identity and reads a secret at runtime; unauthorized identities and failures fail closed; the value is absent from logs, environment and Git | vault-setup.md, kubernetes-auth.md, vault-runtime-validation.md, README.md, policy and manifests |
| SBOM, signing, verification | 06-supply-chain/ | An SPDX SBOM bound to the scanned image, a keyless signature on the pushed digest, verification in CI and from a workstation, and one evidence record tying them together | sbom-generation.md, cosign-signing-stage.md, cosign-verification.md, ci-stretch-integration.md, headline-run/ |
| Validation | 07-validation/ | Negative tests re-run, a clean end-to-end run examined step by step, a secret-exposure review, a digest cross-reference | must-validation-checklist.md, integration-test-record.md, end-to-end-regression.md |
| Open source | 08-oss/ | Four dated exploration sessions and one vetted, unclaimed good-first-issue shortlist | oss-week-1..4.md, good-first-issue-shortlist.md |
| Logs | 09-logs/ | Execution log and evidence index (a snapshot at the build commit) | execution-log.md, evidence-index.md |
| Screenshots | screenshots/ | The workflow graphs of the healthy, vulnerable-image and OIDC-mismatch runs | README.md |

## Verify it

Tier A (offline, no credentials): python3 tools/verify-pack.py .   (from inside this folder)
Tier B (public GitHub and the Sigstore log, no credentials): python3 tools/verify-pack.py . --online
Tier C (repository owner: AWS read access, the Vault lab): see REPRODUCE.md.

## What was removed or replaced

See SANITIZATION.md: the policy, every redaction count by file, the screenshot handling and the residual-risk statement.

## Workflow runs cited in the documents

| Document | Runs |
|----------|------|
| 01-pipeline-design/ci-hardening-review.md | https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/48355995743 |
| 02-oidc/oidc-failure-test.md | https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/48072472336 |
| 03-trivy/trivy-no-push-test.md | https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/48357503412 https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/48358012210 |
| 04-ecr/ecr-push-evidence.md | https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/48070487293 |
| 06-supply-chain/ci-stretch-integration.md | https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/50838717076 https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/50839627824 |
| 06-supply-chain/cosign-signing-stage.md | https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/50480077472 |
| 06-supply-chain/sbom-generation.md | https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/50479078260 |
| 07-validation/end-to-end-regression.md | https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/51025746541 |
| 07-validation/integration-test-record.md | https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/49098052721 |
| 07-validation/must-validation-checklist.md | https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/49100248438 https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/49100706253 https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/49101002386 |

## Pinned versions

| Component | Value |
|-----------|-------|
| Trivy CLI container (local scans) | v0.76.2 |
| Syft container (SBOM) | anchore/syft@sha256:e97e20b6e6d1699c60296b66ab337941724f9bd06ac279d893eda89601fc4b2a |
| Cosign release (signing and verification) | v2.6.6 |
| Action pins | 01-pipeline-design/action-pins.md |

## Limits

- Sanitized, not complete: raw logs, image tarballs and workflow artifacts that expire are not included; excerpts are inside the documents.
- The Vault setup is dev mode in a local cluster (in-memory storage, known root token, no TLS); 05-vault/README.md is the final lab guide (rebuild the lab with scripts/lab-up.sh).
- One healthy run is one sample. A signature proves which workflow signed which digest, not that the code is safe.
- Screenshots were checked by metadata stripping, OCR (when recorded) and a human review, which cannot be exhaustive.
- Public identifiers (repository, GitHub login, commit SHAs, run ids, digests, region, resource names) are kept on purpose; see SANITIZATION.md.

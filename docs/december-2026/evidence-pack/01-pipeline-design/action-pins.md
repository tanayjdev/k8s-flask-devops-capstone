# Verified GitHub Action Pins

Policy: every action in .github/workflows is referenced by a full 40-character commit SHA.
A trailing "# vX.Y.Z" comment in workflows is documentation only; the SHA is the identity.

Verification method (per action, each date-stamped below):
1. Tag resolved to a commit via the GitHub API (annotated tags dereferenced).
2. Same commit resolved independently via git ls-remote; both must match.
3. Commit confirmed reachable from the upstream default branch (fork-network defense).
4. Stable, published GitHub Release; age at least 14 days at pinning time.
5. Manual browser check of the commit page and release notes (column "Browser check").

Tool: scripts/resolve-action-pin.sh

| Action | Pinned SHA (40) | Release | Published | Release source | Commit source | Browser check |
|--------|-----------------|---------|-----------|----------------|---------------|---------------|
| actions/checkout | `3d3c42e5aac5ba805825da76410c181273ba90b1` | v7.0.1 | 2026-07-20 | https://github.com/actions/checkout/releases/tag/v7.0.1 | https://github.com/actions/checkout/commit/3d3c42e5aac5ba805825da76410c181273ba90b1 | YES 2026-12-07 |
| aquasecurity/trivy-action | `ed142fd0673e97e23eac54620cfb913e5ce36c25` | v0.36.0 | 2026-04-22 | https://github.com/aquasecurity/trivy-action/releases/tag/v0.36.0 | https://github.com/aquasecurity/trivy-action/commit/ed142fd0673e97e23eac54620cfb913e5ce36c25 | YES 2026-12-07 |
| actions/upload-artifact | `cf430e030ddbb5b0abf93d22962f4752f3646cd9` | v7.0.2 | 2026-10-07 | https://github.com/actions/upload-artifact/releases/tag/v7.0.2 | https://github.com/actions/upload-artifact/commit/cf430e030ddbb5b0abf93d22962f4752f3646cd9 | YES 2026-12-07 |
| actions/download-artifact | `9000827ccba6bdab643e8b6fd33ac0654aef8333` | v8.0.2 | 2026-10-07 | https://github.com/actions/download-artifact/releases/tag/v8.0.2 | https://github.com/actions/download-artifact/commit/9000827ccba6bdab643e8b6fd33ac0654aef8333 | YES 2026-12-07 |
| aws-actions/configure-aws-credentials | `e1253824e5c10ff9df46874f81ed3ec929e19cfd` | v6.3.0 | 2026-09-15 | https://github.com/aws-actions/configure-aws-credentials/releases/tag/v6.3.0 | https://github.com/aws-actions/configure-aws-credentials/commit/e1253824e5c10ff9df46874f81ed3ec929e19cfd | YES 2026-12-07 |
| aws-actions/amazon-ecr-login | `7290e214a610b32bc0eef81748948b6d466a8783` | v2.2.0 | 2026-11-17 | https://github.com/aws-actions/amazon-ecr-login/releases/tag/v2.2.0 | https://github.com/aws-actions/amazon-ecr-login/commit/7290e214a610b32bc0eef81748948b6d466a8783 | YES 2026-12-07 |

Verified on (UTC): 2026-12-07
Verified by: Tanay Jain

## Transitive dependencies

Inside `aquasecurity/trivy-action@ed142fd0673e97e23eac54620cfb913e5ce36c25` (`v0.36.0`), `action.yaml` contains two nested `uses:` calls—both already pinned to full 40-character commit SHAs:
- `aquasecurity/setup-trivy@3fb12ec12f41e471780db15c232d5dd185dcb514` (`# v0.2.6`)
- `actions/cache@27d5ce7f107fe9357f9df03efb73ab90386fccae` (`# v5.0.5`)

## Applied in workflows

| Action | Workflow stage | Applied on |
|--------|----------------|------------|
| actions/checkout | S1 | Day 4 |
| aquasecurity/trivy-action | S3 | Day 5 |
| actions/upload-artifact | H1 | Day 5 |
| actions/download-artifact | H2 | Day 7 |
| aws-actions/configure-aws-credentials | S4 | Day 7 |
| aws-actions/amazon-ecr-login | S5 | Day 7 |
| sigstore/cosign-installer | S7 | Day 19 |

## Legacy workflow pins (.github/workflows/helm-validation.yml)

| Action | Pinned SHA (40) | Release | Published | Release source | Commit source | Browser check |
|--------|-----------------|---------|-----------|----------------|---------------|---------------|
| actions/setup-python | `6d4fd22b20465ccc0f7354476588e8df7c9ca0e0` | v7.1.0 | 2026-10-22 | https://github.com/actions/setup-python/releases/tag/v7.1.0 | https://github.com/actions/setup-python/commit/6d4fd22b20465ccc0f7354476588e8df7c9ca0e0 | YES 2026-12-07 |
| azure/setup-helm | `2f5e7bc67f1f9972ab16657bb795f36d8f04de0e` | v5.1.0 | 2026-11-09 | https://github.com/Azure/setup-helm/releases/tag/v5.1.0 | https://github.com/Azure/setup-helm/commit/2f5e7bc67f1f9972ab16657bb795f36d8f04de0e | YES 2026-12-07 (verified on official release branch) |
| sigstore/cosign-installer | `881c63bd87e38389154debd8331404ce7ca8a3ab` | v4.1.4 | 2026-11-24 | https://github.com/sigstore/cosign-installer/releases/tag/v4.1.4 | https://github.com/sigstore/cosign-installer/commit/881c63bd87e38389154debd8331404ce7ca8a3ab | YES 2026-12-19 |

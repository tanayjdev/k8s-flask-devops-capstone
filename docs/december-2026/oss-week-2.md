# OSS Exploration Session 2

Date (UTC): 2026-12-09
Theme: supply-chain tooling (SBOM and signing), previewing Days 18-22

## Project
- Name and URL: sigstore/cosign (https://github.com/sigstore/cosign)
- What it does (1-2 sentences): Cosign signs and verifies OCI container images and supply-chain artifacts, supporting keyless OIDC signing backed by short-lived Fulcio certificates and the Rekor transparency log.
- Why it matters for this pipeline: Days 19-20 add keyless image signing to our GitHub Actions pipeline and signature verification before deployment, reusing the same GitHub OIDC identity already configured on Day 6.
- Health signals from scripts/repo-health.sh (last push, merged-PR turnaround, license): Active repository (last push 2026-12-08, Apache-2.0 license, latest release v2.6.6); recent PRs (#5273, #5275, #5298) merge within 0-1 days of opening.

## Contribution process (from CONTRIBUTING.md and one traced merged PR)
- Traced PR: https://github.com/sigstore/cosign/pull/5273 ("Add verify threshold flags and remove deprecated tlog/timestamp flags")
- Path: Opened 2026-12-02 from contributor fork -> automated CI checks (unit tests, linters, Go build) -> maintainer review -> merged 2026-12-03 (~1 day turnaround).
- Requirements (sign-off, tests, commit style, issue-first): Fork-and-PR workflow; DCO sign-off (`git commit -s`) required on commits; unit/e2e tests and linters must pass in CI; substantial feature or breaking flag changes require discussion or issue alignment first.
- Where newcomers are directed (labels, discussions, chat): `good first issue` and `help wanted` labels, `CONTRIBUTING.md`, and the Sigstore Slack / community meetings.

## Technical insight
- Question investigated: In Cosign keyless signing, what identity information ends up bound to the signature, who vouches for it, and where is the signing event recorded?
- Answer, from the documentation I read: Cosign generates an ephemeral public/private key pair in memory, exchanges the workload's OIDC identity token with Fulcio (Sigstore's root CA) for a short-lived X.509 code-signing certificate embedding the OIDC `sub` (e.g., workflow/ref URI) and `iss` (issuer) in Subject Alternative Name extensions, signs the image digest, discards the private key, and records the signature, public key/certificate, and timestamp in Rekor (an append-only transparency log). Verification checks both the Rekor inclusion proof and the certificate's `--certificate-identity` and `--certificate-oidc-issuer` against the Fulcio root.
- How it changes my pipeline plan (name the day or stage): On Days 19-20, `cosign sign` must sign the immutable `sha256:...` image digest (never a mutable tag) using `id-token: write`, and `cosign verify` must enforce both exact `--certificate-identity` (matching our main-branch workflow identity) and `--certificate-oidc-issuer=https://token.actions.githubusercontent.com`.

## Potential contribution
- Candidate issue or docs improvement URL: https://github.com/ossf/scorecard/issues/2761 (reviewed alongside Cosign; Cosign currently had 0 open `good first issue` / `help wanted` items at snapshot time)
- Why it fits my current skills: Directly aligns with our Day 6-9 work auditing GitHub Actions workflows for OIDC authentication vs static AWS credentials.
- Status: CANDIDATE (not yet shortlisted; shortlist is Day 15)

## Other repositories reviewed
- https://github.com/anchore/syft - SBOM generator for Day 18 (Apache-2.0, last push 2026-12-04, v1.57.2, active `good first issue` queue).
- https://github.com/ossf/scorecard - Supply-chain security posture scanner (Apache-2.0, last push 2026-12-08, v5.7.0, checks pinned actions, token permissions, and OIDC usage).

# OSS Exploration Session 1

Date (UTC): 2026-12-07
Theme: GitHub Actions security

## Project
- Name and URL: https://github.com/zizmorcore/zizmor
- What it does (1-2 sentences): Static security analyzer for GitHub Actions workflows that detects template injection, unpinned actions, excessive GITHUB_TOKEN permissions, and credential persistence risks.
- Why it is relevant to this pipeline: Directly audits .github/workflows/devsecops-ci.yml and legacy workflows to verify least-privilege permissions, persist-credentials hygiene, and SHA pinning.
- Activity signal (last release or commit date, open PR count): Actively maintained upstream with frequent releases (tested zizmor v1.33.1) and active issue triage.

## Technical insight
- Tool/version used: zizmor 1.33.1 + rhysd/actionlint:1.7.7
- One concrete thing learned (a mechanism, not a summary): Workflow-level permissions: {} drops all default GITHUB_TOKEN scopes, and job-level permissions replace rather than extend it; setting persist-credentials: false on actions/checkout prevents GITHUB_TOKEN from being persisted into .git/config (preventing ArtiPACKED credential leaks), while isolating id-token: write inside the publish job prevents Zone A (build-scan) from minting AWS OIDC tokens.
- How it changes my CI design (name the stage or file): Enforced in .github/workflows/devsecops-ci.yml by setting top-level permissions: {}, scoping contents: read to build-scan, isolating id-token: write strictly inside publish gated by needs: build-scan, and adding persist-credentials: false on checkout (Day 4).
- Findings on my own workflows (counts only, no secrets): devsecops-ci.yml had 0 findings; legacy helm-validation.yml had 4 active findings (3 high unpinned-uses on checkout@v4, setup-helm@v4, setup-python@v5; 1 medium artipacked warning due to missing persist-credentials: false) and 5 suppressed findings — scheduled for Day 4 and Day 9 fixes.

## Potential contribution
- Candidate issue or improvement URL: https://github.com/zizmorcore/zizmor/issues/2181
- Why it fits my current skills: Matches my hands-on experience auditing GitHub Actions YAML rules and superfluous/unpinned action patterns in this capstone.
- Contribution process (CONTRIBUTING.md notes): Fork the repository, create a feature branch, add audit test cases/fixtures for the new rule, run cargo test, and submit a PR referencing the issue.
- Status: CANDIDATE (verified open on 2026-12-07; final shortlist is Day 15)

## Other repositories reviewed
- https://github.com/rhysd/actionlint - Workflow syntax, expression type, and shellcheck static linter (v1.7.7 used in CI checks)
- https://github.com/aquasecurity/trivy-action - Official Trivy container scanning GitHub Action (to be SHA-pinned on Day 4 for stage S3)
- https://github.com/aws-actions/configure-aws-credentials - Official AWS OIDC role assumption action (to be SHA-pinned on Day 4 for stage S4)
- https://github.com/step-security/harden-runner - GitHub Actions runner egress filtering and runtime security monitoring
- https://github.com/ossf/scorecard - Automated supply-chain security health checks (Token-Permissions and Pinned-Dependencies)

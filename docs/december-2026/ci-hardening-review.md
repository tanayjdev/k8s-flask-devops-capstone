# CI Hardening Review (Day 9)

Date (UTC): 2026-12-09
Merged commit: e51450b0abf99e336e5102d22e2c7a99469ed2a5
Run: https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/48355995743
Scope: every file in .github/workflows/

## Review areas
| Area | Check | Tool |
|------|-------|------|
| Permissions | workflow-level permissions declared; no write grants; id-token write only in the job that uses AWS OIDC | scripts/audit-workflows.py |
| Action pins | every uses: is a 40-character SHA recorded in action-pins.md | audit script, scripts/check-action-pins.sh |
| Image tags | no latest; the only pushed tag is the 40-character commit SHA | audit script, tag guard in S6 |
| Error paths | bash -eo pipefail default, set -e in multi-line steps, no continue-on-error, no always() or failure(), timeouts on all jobs, no expression syntax inside run bodies | audit script |

## Before
```text
== .github/workflows/devsecops-ci.yml: 47 PASS / 1 FAIL
FAIL  defaults.run.shell is bash (-eo pipefail)
== .github/workflows/helm-validation.yml: 23 PASS / 6 FAIL
FAIL  defaults.run.shell is bash (-eo pipefail)
FAIL  job validate-helm: timeout-minutes set
FAIL  job validate-helm: runner is not a *-latest label
FAIL  job validate-helm: checkout sets persist-credentials false
FAIL  job validate-helm / Lint chart with Dev and Prod values: multi-line run starts with set -e
FAIL  job validate-helm / Parse source manifests and committed render YAML: multi-line run starts with set -e
RESULT: 7 failing check(s) across 2 workflow file(s)
```

## Changes made
- devsecops-ci.yml: added `defaults.run.shell: bash` so every `run:` step executes with `-eo pipefail`.
- Legacy workflows: kept and minimally hardened `.github/workflows/helm-validation.yml` (validates Helm charts/renders, does not touch AWS/ECR): added `defaults.run.shell: bash`, pinned runner to `ubuntu-24.04`, set `timeout-minutes: 10`, added `persist-credentials: false` on checkout, and added `set -euo pipefail` to multi-line `run:` steps. No ECR-pushing legacy workflows existed.
- Static GitHub secrets removed: none existed (only `ECR_PUSH_ROLE_ARN` is configured; `git grep` confirmed zero AWS static-key secret references across `.github/workflows/`).
- Static IAM access keys: verified IAM user list locally; no static keys are referenced or used by any workflow (any legacy IAM user access keys are deactivated in AWS Console rather than used by CI; no key IDs or user names recorded).
- Repository SHA-pinning enforcement setting: skipped (repository permissions API returned HTTP 403 for the Codespaces integration token; enforced via `scripts/audit-workflows.py` and `scripts/check-action-pins.sh`).

## After
```text
== .github/workflows/devsecops-ci.yml: 48 PASS / 0 FAIL
== .github/workflows/helm-validation.yml: 29 PASS / 0 FAIL
RESULT: 0 failing check(s) across 2 workflow file(s)
```

## Accepted items (reviewed, deliberately unchanged)
- S6 digest lookup uses a fallback because it only affects a display line after a successful push; the authoritative digest comes from ECR on Day 20.
- docker build --pull uses the moving python:3.x-slim tag as the locked plan requires; Trivy gates the result.
- zizmor findings left in place: none (zizmor v1.33.1 reported 0 findings across both workflow files; 7 default informational suppressions).

## Post-merge proof
- Run on main for the merged commit (e51450b0abf99e336e5102d22e2c7a99469ed2a5): success (https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/48355995743)
- Pushed digest: sha256:981617704b10ed778b996716a736a2b35b5823d8b80f62463f514ac1fdb34d6d
- ECR image count increased by exactly one (2 -> 3); the image carries one tag equal to the commit SHA.

## Limits
- This review covers the workflow files and repository settings only. It does not prove that no copy of a historical key exists elsewhere.

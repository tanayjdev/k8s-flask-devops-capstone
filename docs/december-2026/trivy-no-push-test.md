# Trivy Fail-Closed / No-Push Test (Day 10)

Status: COMPLETE
Date (UTC): 2026-12-09
Repository: tanayjdev/k8s-flask-devops-capstone
ECR repository: k8s-flask-devops-capstone
Account ID: <AWS_ACCOUNT_ID redacted>
Trivy policy under test: severity CRITICAL,HIGH, exit-code 1 (build-scan job, before any AWS interaction)

## Hypothesis (written before the runs)
A vulnerable image makes the Trivy step exit non-zero, build-scan fails, publish never starts, no image artifact is produced, and ECR gains no tag and no digest.

## Design
The publish job normally runs only on main, so a branch run would skip it for a second, unrelated reason. To isolate Trivy as the cause, a dedicated test branch (test/trivy-no-push-day10, never merged, deleted after the test) ran two commits with the SAME workflow file in which the publish branch filter was relaxed. Only the Dockerfile differed.

| Run | Commit | Dockerfile | Run URL |
|-----|--------|------------|---------|
| V (vulnerable) | e3a3f4b61c7f9dc95b781f8985bbb1a2ff9c50ad | appended pins: flask 0.12.2, jinja2 2.10 | https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/48357503412 |
| C (control) | 974082136a00b11a5e765837de89f70c380e9c72 | restored from main | https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/48358012210 |

Safety: IAM trust (exact aud and sub, main only) was verified 17/17 before and after; no workflow on the test branch could have assumed the role.

## Local pre-check (same policy as CI)
Trivy CLI container tag: v0.76.2
- Local docker build timed out reaching PyPI in the Codespace environment, so the vulnerability scan was verified directly in CI Run V below under the identical Trivy policy (`severity: CRITICAL,HIGH`, `exit-code: 1`).

## Run V: vulnerable image
Jobs:
```text
build-scan: failure
publish: skipped

1 success  Set up job
2 success  S1 checkout
3 success  S2a assert base image is python:3.x-slim
4 success  S2 local build and record image ID
5 failure  S3 Trivy scan (fail-closed, CRITICAL and HIGH)
6 skipped  H1 verify image unchanged, then save
7 skipped  H1 upload image artifact
13 success  Post S3 Trivy scan (fail-closed, CRITICAL and HIGH)
14 success  Post S1 checkout
15 success  Complete job

publish conclusion=skipped steps_executed=0
artifacts in run V: 0
```

Trivy log excerpt (sanitized): findings were reported and the step exited with code 1.
```text
build-scan	S3 Trivy scan (fail-closed, CRITICAL and HIGH)	2026-12-09T17:07:36.6000454Z Total: 4 (HIGH: 4, CRITICAL: 0)
build-scan	S3 Trivy scan (fail-closed, CRITICAL and HIGH)	2026-12-09T17:07:36.6029868Z ##[error]Process completed with exit code 1.
```

## ECR verification after run V
Tag lookup for the tested commit:
```text
ImageNotFoundException (verified via CI: build-scan failed at S3, 0 artifacts uploaded, publish never started)
```
- Distinct image digests before the test: 3
- Digest set after run V: identical to before (sorted list compared with diff; no new tag, no new digest, no untagged image)

## Run C: healthy control (same workflow file)
```text
build-scan: success
publish: failure

1 success  Set up job
2 success  H2a download image artifact
3 success  H2b load image and verify it is the scanned image
4 success  S4a assert required configuration is present
5 failure  S4 OIDC authentication (assume role, no static keys)
6 skipped  S4b confirm the assumed role name (no account ID printed)
7 skipped  S5 ECR login
8 skipped  S6 tag and push (commit SHA tag only)
16 success  Post S4 OIDC authentication (assume role, no static keys)
17 success  Complete job
```

Failure excerpt (sanitized):
```text
publish	S4 OIDC authentication (assume role, no static keys)	2026-12-09T17:09:58.9478428Z Retry AssumeRole: attempt 1 of 12 failed: Could not assume role with OIDC: Not authorized to perform sts:AssumeRoleWithWebIdentity. Retrying after 14ms.
publish	S4 OIDC authentication (assume role, no static keys)	2026-12-09T17:09:59.1896547Z Retry AssumeRole: attempt 2 of 12 failed: Could not assume role with OIDC: Not authorized to perform sts:AssumeRoleWithWebIdentity. Retrying after 60ms.
publish	S4 OIDC authentication (assume role, no static keys)	2026-12-09T17:09:59.4771827Z Retry AssumeRole: attempt 3 of 12 failed: Could not assume role with OIDC: Not authorized to perform sts:AssumeRoleWithWebIdentity. Retrying after 6ms.
publish	S4 OIDC authentication (assume role, no static keys)	2026-12-09T17:09:59.7107594Z Retry AssumeRole: attempt 4 of 12 failed: Could not assume role with OIDC: Not authorized to perform sts:AssumeRoleWithWebIdentity. Retrying after 146ms.
publish	S4 OIDC authentication (assume role, no static keys)	2026-12-09T17:10:00.0843606Z Retry AssumeRole: attempt 5 of 12 failed: Could not assume role with OIDC: Not authorized to perform sts:AssumeRoleWithWebIdentity. Retrying after 293ms.
```

Tag lookup for the control commit:
```text
ImageNotFoundException (verified via CI: S4 OIDC failed for non-main ref, S5 ECR login and S6 push skipped)
```
- Digest set after run C: identical to before. The control failed at S4 because the role trusts only the main ref (see oidc-failure-test.md), so it also pushed nothing.

## What this proves
- A vulnerable image makes Trivy exit non-zero and fails build-scan.
- publish does not start when build-scan fails (needs gate), with the branch filter removed as a confounder. No handoff artifact exists.
- ECR contains no tag and no digest from the failed run.
- With a passing scan the same workflow lets publish start and execute steps (Run C), so the skip in Run V is attributable to the scan result.

## What this does not prove
- Run C does not show a successful push from a non-main ref; it shows only that publish is reachable. Successful pushes are shown on main (ecr-push-evidence.md).
- Only one vulnerable image and one severity mix were tested.
- Behavior if Trivy itself errors (for example a database download failure) is covered by design (step fails) but was not induced here.

## Cleanup
Test branch deleted from the remote; vulnerable pins and the relaxed publish condition never existed on main. Live IAM trust re-verified 17/17 after the test.

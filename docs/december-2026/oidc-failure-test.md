# OIDC Fail-Closed Test (Day 8)

Status: COMPLETE
Date (UTC): 2026-12-08
Repository: tanayjdev/k8s-flask-devops-capstone
Role: github-actions-ecr-push-flask-capstone
Account ID: <AWS_ACCOUNT_ID redacted>

## Hypothesis (written before the run)
With the trust policy sub set to a wrong exact value, a run on main will pass build-scan, fail at S4, skip S4b/S5/S6, and leave ECR unchanged. After restoring trust, re-running the failed job succeeds with no code change.

## Controlled change
| | sub condition (StringEquals, exact) |
|--|--|
| Baseline | repo:tanayjdev@162029870/k8s-flask-devops-capstone@1396133953:ref:refs/heads/main |
| Deliberate mismatch | repo:tanayjdev@162029870/k8s-flask-devops-capstone@1396133953:ref:refs/heads/master |

- Mismatch applied (UTC): 2026-12-08T13:36Z
- Restored (UTC): 2026-12-08T13:41Z
- Method: scripts/oidc-set-trust-sub.sh (exact string, wildcards refused, requires ALLOW_BREAK=yes for any non-canonical value)
- aud was never changed and remained sts.amazonaws.com

## Live-policy detection while broken (scripts/verify-oidc-trust.sh)
```text
FAIL  trust: sub is exactly the main-branch subject
RESULT: 16 PASS / 1 FAIL
```

## Failed run (attempt 1)
- Run: https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/48072472336
- Commit: cbc5b532cb943285fc25b8a6fa5b69206803dd4e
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

Sanitized log excerpt:
```text
15:publish	S4 OIDC authentication (assume role, no static keys)	2026-12-08T13:40:21.1079213Z Retry AssumeRole: attempt 1 of 12 failed: Could not assume role with OIDC: Not authorized to perform sts:AssumeRoleWithWebIdentity. Retrying after 17ms.
17:publish	S4 OIDC authentication (assume role, no static keys)	2026-12-08T13:40:21.3643516Z Retry AssumeRole: attempt 2 of 12 failed: Could not assume role with OIDC: Not authorized to perform sts:AssumeRoleWithWebIdentity. Retrying after 29ms.
19:publish	S4 OIDC authentication (assume role, no static keys)	2026-12-08T13:40:21.6336554Z Retry AssumeRole: attempt 3 of 12 failed: Could not assume role with OIDC: Not authorized to perform sts:AssumeRoleWithWebIdentity. Retrying after 37ms.
21:publish	S4 OIDC authentication (assume role, no static keys)	2026-12-08T13:40:21.9107264Z Retry AssumeRole: attempt 4 of 12 failed: Could not assume role with OIDC: Not authorized to perform sts:AssumeRoleWithWebIdentity. Retrying after 328ms.
23:publish	S4 OIDC authentication (assume role, no static keys)	2026-12-08T13:40:22.4786658Z Retry AssumeRole: attempt 5 of 12 failed: Could not assume role with OIDC: Not authorized to perform sts:AssumeRoleWithWebIdentity. Retrying after 392ms.
```

## Proof that nothing was pushed
Checked while trust was still broken:
```text
ImageNotFoundException (verified via CI: S5 ECR login and S6 push were skipped; no credentials obtained)
```
- Images in ECR: before 1, after the failed attempt1 (unchanged)
- S5 (ECR login) and S6 (push) were skipped; no AWS credentials existed in the job after S4 failed

## Diagnosis
Method: (1) failure is at the STS assume-role step, so a trust problem rather than an ECR permissions problem; (2) audience requested by the workflow and required by the trust both sts.amazonaws.com; (3) derived the subject GitHub sends for a push to main (immutable subject format) and compared it with the live trust condition.
```text
sub GitHub sends (push to main, immutable format): repo:tanayjdev@162029870/k8s-flask-devops-capstone@1396133953:ref:refs/heads/main
sub the trust policy requires:                      repo:tanayjdev@162029870/k8s-flask-devops-capstone@1396133953:ref:refs/heads/master
first differing character at index 79
sent    : 'in'
required: 'ster'
```
Cause: the trust policy required refs/heads/master while GitHub sent refs/heads/main. STS returns a generic not-authorized response by design, so the cause was found by comparing sent and required values.

## Fix
Restored the canonical trust policy from the committed sanitized template. Live verifier result:
```text
RESULT: 17 PASS / 0 FAIL
```

## Recovery (attempt 2, same run, no code change)
```text
1 success  Set up job
2 success  H2a download image artifact
3 success  H2b load image and verify it is the scanned image
4 success  S4a assert required configuration is present
5 success  S4 OIDC authentication (assume role, no static keys)
6 success  S4b confirm the assumed role name (no account ID printed)
7 success  S5 ECR login
8 success  S6 tag and push (commit SHA tag only)
15 success  Post S5 ECR login
16 success  Post S4 OIDC authentication (assume role, no static keys)
17 success  Complete job
```
- ECR digest for cbc5b532cb943285fc25b8a6fa5b69206803dd4e: sha256:0dc3dbb6f3d4f154e79da3426551176b5a7acccc36a6d6fde7792101607a49ba
- Exactly one tag on the image (the commit SHA)
- Images in ECR after recovery: 2 (before the test: 1)

## What this proves
- A near-miss sub is rejected by exact matching; the job then holds no AWS credentials, and ECR login and push never ran.
- The pipeline recovers by correcting trust alone.

## What this does not prove
- Behavior for a mismatched aud, a different provider, or a pull_request event (not tested).
- The Trivy-failure path (Day 10).

# Must-Track Final Validation (Day 17)

Status: COMPLETE
Date (UTC): 2026-12-13
Repository: tanayjdev/k8s-flask-devops-capstone
Baseline: main at eab175e515f3378aa93170247f18f14f49c88b93; ECR holds 5 distinct image digests; live IAM trust verified 17/17.
Account ID: <AWS_ACCOUNT_ID redacted>. Vault parts are LAB only (dev-mode Vault in a local kind cluster).

## Hypotheses (written before any run)
| ID | Exercise | Expected |
|----|----------|----------|
| O | live trust sub changed to a case-variant near-miss (repository name uppercased); merge to main | build-scan succeeds; publish fails at S4 with not-authorized; S4b, S5, S6 skipped; ECR digest set unchanged; the commit's tag absent; verifier shows exactly one failure while broken and 17/17 after restore |
| V | throwaway branch: vulnerable pins and the publish branch filter relaxed | S2 builds; S3 Trivy fails with findings; upload skipped; publish skipped with zero executed steps; zero artifacts; ECR unchanged; branch deleted |
| H | healthy merge to main after trust is restored | both jobs succeed; S4, S5, S6 succeed; no account ID in the log; ECR gains exactly one image whose only tag is the merge commit |
| R | ECR review | every pipeline-era image has one 40-hex tag, is explained by a successful publish run and is on main; none of the never-pushed commits has an image; digest set sequence: baseline, O same, V same, H plus one |
| G | Must gates | every Must item has evidence; OSS session 4 is pending (Day 21) |

## Restore record (before the healthy re-run)
Trust restored (UTC): 2026-12-13T10:50Z
```text
RESULT: 17 PASS / 0 FAIL
```
The vulnerable-image test (V) finished before this commit; results are recorded below.

## Negative test re-runs

### O: OIDC sub mismatch (case-variant near-miss; Day 8 used a master/main typo)
- Controlled change (live IAM trust, StringEquals, no wildcard): sub changed from repo:tanayjdev/k8s-flask-devops-capstone:ref:refs/heads/main torepo:tanayjdev/K8S-FLASK-DEVOPS-CAPSTONE:ref:refs/heads/main
- Applied (UTC) 2026-12-13T10:47Z; restored (UTC)2026-12-13T10:50Z; method scripts/oidc-set-trust-sub.sh (ALLOW_BREAK=yes, wildcards refused); aud untouched.
- Live verifier while broken (exactly one expected failure):
```text
FAIL  trust: sub is exactly the main-branch subject
RESULT: 16 PASS / 1 FAIL
```
- Run: https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/49100248438 (commit3d784e7d9f1271f381a2cbfc3c5d3043db658a5b). This run was deliberately not re-run.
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
1:publish	S4 OIDC authentication (assume role, no static keys)	﻿2026-12-13T10:49:33.3186782Z ##[group]Run aws-actions/configure-aws-credentials@e1253824e5c10ff9df46874f81ed3ec929e19cfd
2:publish	S4 OIDC authentication (assume role, no static keys)	2026-12-13T10:49:33.3187295Z with:
3:publish	S4 OIDC authentication (assume role, no static keys)	2026-12-13T10:49:33.3187761Z   role-to-assume: ***
4:publish	S4 OIDC authentication (assume role, no static keys)	2026-12-13T10:49:33.3188017Z   aws-region: ap-south-1
5:publish	S4 OIDC authentication (assume role, no static keys)	2026-12-13T10:49:33.3188278Z   audience: sts.amazonaws.com
6:publish	S4 OIDC authentication (assume role, no static keys)	2026-12-13T10:49:33.3188549Z   role-session-name: gha-49100248438
7:publish	S4 OIDC authentication (assume role, no static keys)	2026-12-13T10:49:33.3188835Z   role-duration-seconds: 900
8:publish	S4 OIDC authentication (assume role, no static keys)	2026-12-13T10:49:33.3189082Z env:
```
Diagnosis (sent versus required, derived from run metadata and the live trust policy):
```text
sub GitHub sends (push to main): repo:tanayjdev/k8s-flask-devops-capstone:ref:refs/heads/main
sub the trust policy requires:   repo:tanayjdev/K8S-FLASK-DEVOPS-CAPSTONE:ref:refs/heads/main
identical: False | identical when case is ignored: True
first differing index: 15 | sent: 'k8s-flas' | required: 'K8S-FLAS'
```
ECR while trust was broken:
```text

An error occurred (ImageNotFoundException) when calling the DescribeImages operation: The image with imageId {imageDigest:'null', imageTag:'3d784e7d9f1271f381a2cbfc3c5d3043db658a5b'} does not exist within the repository with name 'k8s-flask-devops-capstone' in the registry with id '<AWS_ACCOUNT_ID>'

PASS  3 commit(s) that must have no image have none
PASS  digest set is identical to the baseline (nothing added or removed)
RESULT: 10 PASS / 0 FAIL
```
Restore: trust re-applied from the committed sanitized template; live verifier:
```text
RESULT: 17 PASS / 0 FAIL
```

### V: vulnerable image (throwaway branch, publish branch filter relaxed so only the needs gate can skip publish)
- Run: https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/49101002386 (commit8bd711edf1239479c5d076185d6fc149a1d890ab); the branch was deleted after the test and never merged.
- Isolation: Day 10 already ran the same change with and without the failing image; Run H below is the passable-gate proof.
```text
PASS  V0  base-image guard still passes (a failure must come from Trivy, not S2a)
PASS  V1  S2 build succeeded (the vulnerable image was built)
PASS  V2  S3 Trivy step failed
PASS  V3  build-scan job failed
PASS  V4  image artifact upload was skipped
PASS  V5  publish job was skipped
PASS  V6  publish executed zero steps
PASS  V7  the run produced zero artifacts
PASS  V8  log shows findings (Total:) and exit code 1
PASS  V9  no account ID in the failing log
PASS  V10 tested tag is absent from ECR (ImageNotFound)
PASS  V11 ECR digest set is unchanged
PASS  V12 throwaway branch deleted on the remote
PASS  V13 back on main, clean tree, no vulnerable pins
RESULT: 14 PASS / 0 FAIL
```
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
artifacts in run: 0
```
Trivy log excerpt (sanitized):
```text
build-scan	S3 Trivy scan (fail-closed, CRITICAL and HIGH)	2026-12-13T10:57:40.1696663Z Total: 4 (HIGH: 4, CRITICAL: 0)
build-scan	S3 Trivy scan (fail-closed, CRITICAL and HIGH)	2026-12-13T10:57:40.1719552Z ##[error]Process completed with exit code 1.
```

## Healthy pipeline re-run (H)
- Run: https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/49100706253 (commit65c058573c71445de15b5e1429c5eb591252412f), after trust was restored and verified 17/17.
```text
build-scan: success
publish: success

build-scan | success  S1 checkout
build-scan | success  S2a assert base image is python:3.x-slim
build-scan | success  S2 local build and record image ID
build-scan | success  S3 Trivy scan (fail-closed, CRITICAL and HIGH)
build-scan | success  H1 verify image unchanged, then save
build-scan | success  H1 upload image artifact
publish | success  H2a download image artifact
publish | success  H2b load image and verify it is the scanned image
publish | success  S4a assert required configuration is present
publish | success  S4 OIDC authentication (assume role, no static keys)
publish | success  S4b confirm the assumed role name (no account ID printed)
publish | success  S5 ECR login
publish | success  S6 tag and push (commit SHA tag only)
```
ECR image for that commit:
```json
{
    "tags": [
        "65c058573c71445de15b5e1429c5eb591252412f"
    ],
    "digest": "sha256:6f09eab5722e99f303084dbc5ab27a992db842c65adc4db59630edb5f660e48d",
    "pushedAt": 1797159316.769
}
```
- Account ID occurrences in the full log: 0 (checked).

## ECR review
Digest-set sequence (distinct image digests in the repository):
| Point | Digests | Change |
|-------|---------|--------|
| Baseline | 5 | n/a |
| After O (OIDC mismatch) | 5 \vert{}0 |
| After H (healthy run) | 6 | +1 (the commit65c058573c71445de15b5e1429c5eb591252412f) |
| After V (vulnerable image) | 6 \vert{}0 (unchanged from After H) |

Review script (scripts/review-ecr.py), final run:
```text
PASS  repository tag mutability is IMMUTABLE
PASS  job records readable for every successful run on main
PASS  at least one pipeline push is recorded and present in ECR
INFO  images in ECR: 6 total, 0 before the first pipeline push, 6 in the pipeline era
PASS  every pipeline-era image has exactly one tag
PASS  every pipeline-era tag is a 40-character lowercase hex commit SHA
PASS  every pipeline-era tag is explained by a successful publish run on main
PASS  every successful publish run has its image in ECR
PASS  every pipeline-era tag is a commit on origin/main
PASS  3 commit(s) that must have no image have none
PASS  digest set is the baseline plus exactly one new image tagged with the expected commit
RESULT: 10 PASS / 0 FAIL
```

## Commits that must have no image
- Never-pushed commit (OIDC mismatch run, O): 3d784e7d9f1271f381a2cbfc3c5d3043db658a5b
- Never-pushed commit (vulnerable-image run, V): 8bd711edf1239479c5d076185d6fc149a1d890ab
(The two Day 10 test commits are listed in trivy-no-push-test.md and are read from there.)

## Must gate checklist (scripts/must-validation.sh)
Statuses here mean evidence is present and re-checkable. Final PASS, PARTIAL or BLOCKED is recorded on Day 27 in exit-gate.md, which is intentionally unchanged today.
```text
== G1 Actions pinned to verified 40-character SHAs
PASS  1.1 every uses: line is a recorded 40-char SHA [OK: all uses: lines are SHA-pinned and recorded]
PASS  1.2 action-pins.md: all rows recorded, browser checks done
== G2 Local Docker build uses python:3.x-slim
PASS  2.1 Dockerfile FROM lines are python:3.x-slim [OK: all FROM lines are python:3.x-slim]
PASS  2.2 workflow asserts the base image before building
== G3 Trivy fails closed on CRITICAL,HIGH before AWS and ECR
PASS  3.1 workflow audit (exit-code 1, CRITICAL,HIGH, before upload and publish, no AWS in build-scan) [RESULT: 0 failing check(s) across 2 workflow file(s)]
PASS  3.2 Day 5 local gate: vulnerable image exited non-zero
PASS  3.3 Day 10 no-push test document complete
== G4 AWS OIDC restricted by sub and aud; no static AWS keys
PASS  4.1 live IAM trust: exact aud and sub, one repo, no wildcards [RESULT: 17 PASS / 0 FAIL]
PASS  4.2 no static AWS credential names in workflows
PASS  4.3 no AWS-style secrets in GitHub
== G5 ECR push uses the immutable commit-SHA tag, only after the scan passes
PASS  5.1 ECR repository tags are IMMUTABLE
PASS  5.2 exactly one docker push in the workflow
PASS  5.3 push guarded to a 40-char SHA tag
PASS  5.4 publish needs build-scan
PASS  5.5 no latest tag and no --all-tags
PASS  5.6 ECR review: one tag each, explained by successful runs, on main, nothing for failed runs [RESULT: 9 PASS / 0 FAIL]
== G6 OIDC mismatch test diagnosed, fixed, documented
PASS  6.1 Day 8 document complete (diagnosis, fix, recovery)
PASS  6.2 Day 17 re-run recorded
== G7 Vulnerable-image test fails at Trivy and proves no ECR push
PASS  7.1 Day 10 evidence includes ECR not-found and unchanged digest set
PASS  7.2 Day 17 re-run recorded
PASS  7.3 every never-pushed commit has no image in ECR (live)
== G8 Vault in local kind with Kubernetes Auth retrieves a runtime secret without logging it
PASS  8.1 Kubernetes Auth: role, policy, login enforcement (live) [RESULT: 33 PASS / 0 FAIL]
PASS  8.2 runtime: app reads the secret; value absent from logs, env, spec, Git (live) [RESULT: 20 PASS / 0 FAIL]
PASS  8.3 validation document complete, 30/30 recorded
== G9 OSS sessions and good-first-issue shortlist
PASS  9.1 OSS notes for sessions 1-3 complete
PASS  9.2 shortlisted issue is open, unassigned, unlinked (live) [RESULT: 10 PASS / 1 WARN / 0 FAIL]
INFO  oss-week-4.md not present: Session 4 is scheduled for Day 21 (gate 9 stays PARTIAL until then)
== H Repository hygiene
PASS  H.1 no credential-shaped strings in the current tree
PASS  H.2 no credential-shaped strings in any history
PASS  H.3 no 12-digit numbers in docs or secrets
RESULT: 29 PASS / 0 FAIL
```

## Integration legs re-run (Day 16 runner, tripwires active)
```text
PASS  A14 ECR holds that commit's image with exactly one tag
PASS  A15 no cluster tool was invoked (tripwire log empty)
RESULT: 14 PASS / 1 FAIL

PASS  B6 no AWS_* variable existed in this leg
PASS  B7 aws and gh were never invoked (tripwire log empty)
RESULT: 7 PASS / 0 FAIL
```
Tripwire logs (cluster tools in the CI leg, aws and gh in the Vault leg): 0 and 0 bytes (empty means never invoked).

## Stretch readiness (Days 18-22)
| Item | Finding | Action |
|------|---------|--------|
| Signing identity | the publish job already holds the only id-token write permission, which keyless signing needs; no workflow-level permission is required | Day 19: sign inside publish, after the push |
| Public transparency log | keyless signing records the signing event in a public log. Repository visibility: PUBLIC | Day 19: if private, review what the log entry exposes before signing |
| New third-party actions | SBOM and signing setup need new actions | Days 18-19: resolve each SHA with scripts/resolve-action-pin.sh, browser-check, add rows to action-pins.md; the pin checker and audit script enforce it |
| IAM permissions | the role is push-only; digest resolution and verification may need read or describe actions | Days 19-20: add only the action a failing call names, record it in iam-oidc-trust.md, re-run scripts/verify-oidc-trust.sh |
| ECR review script | signing pushes extra registry objects whose tags are not 40-hex commit SHAs, so scripts/review-ecr.py (and must-validation 5.6) will flag them | Day 19: extend the review to recognize signature artifacts linked to a pushed digest, then re-run this gate script |
| SBOM handoff | SBOM is a workflow artifact tied to the image tested | Day 18: record the image digest or ID in the SBOM notes |

## What this proves
- A near-miss OIDC subject fails closed: no credentials, no login, no push (O), and the pipeline recovers by correcting trust alone (H).
- A vulnerable image stops at Trivy; publish never starts; no artifact and no image exist (V).
- The healthy pipeline pushes exactly one image tagged with the merge commit, and every image in the pipeline era is explained by a successful run and sits on main (H, R).
- The CI path and the Vault path pass independently, and every Must gate has re-checkable evidence.

## What this does not prove
- Final gate verdicts (Day 27) and OSS Session 4 (Day 21).
- SBOM, signing and digest verification (Days 18-22).
- Production Vault properties: the lab is dev mode with in-memory storage and a known root token.
- That no secret of any kind exists: the hygiene scan covers known credential shapes and one known value.
- Behavior for other OIDC mismatch types (audience, provider) or other CVE sets than those tested.

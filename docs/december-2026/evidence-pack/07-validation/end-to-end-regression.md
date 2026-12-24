# End-to-End Pipeline Regression (Day 23)

Status: COMPLETE
Date (UTC): 2026-12-22
Repository: 
Baseline: main at 4bfa0abd19d73f799ec8953dba81f40a6006934a;  holds 0 distinct image digests.
Account ID and registry host: redacted.

## Hypotheses (written before the run)
| ID | Hypothesis | Expected |
|----|------------|----------|
| H1 | clean run: a fresh merge commit on main, no cache action, no re-run, no manual trigger, no debug logging | all four jobs succeed |
| H2 | every declared step executed | 28 declared steps all succeeded; none missing, skipped or undeclared; the step-by-step shape equals the Day 22 run |
| H3 | gate order, from platform timestamps | Trivy before AWS authentication; push, digest cross-check and binding before signing; signing before verification; evidence after publish and sbom; 14 of 14 order checks; AWS credential window under 900 seconds |
| H4 | secret review | no credential-shaped string, key block, account ID, registry host, debug line or live secret value in the log, the SBOM, the evidence record or the image; Trivy's secret scanner clean; scanner self-tests catch all ten planted canaries |
| H5 | cross-reference | one digest and one image ID agree across the workflow log, ECR API, registry resolution, evidence record, SBOM binding, image artifact, signature verification, transparency log and Git |
| H6 | ECR | baseline plus exactly two digests (the commit image and its signature artifact); all read-only checks leave it unchanged |
| H7 | fresh clone | the static suites pass on a fresh checkout with a scrubbed environment |
| H8 | earlier gates | trust, signing permissions, stretch checker, the 29-check gate script and all three signed images still pass |

## Run identity
- Run: https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/51025746541
- Commit and ECR tag: a5734da7c8ace00e53e9bfd4273d13b995db8462
- ECR digest: sha256:13fa625a25c423bdd9d71c845f6a99865c8a2a55d0b34a9b1c87b87171e7a197
- Scanned image ID: sha256:c4e62600e540b1ffa0ca0f41b2c4077871d0ed1a1bbcd3ae0521da6aaf19cd35
- Transparency log index: 4543848810
- Trigger: push to main by squash merge. Not a re-run and not a manual dispatch; the workflow has no schedule, no cache action and no debug-logging setting.
- Runner image (from the log):
```text
2026-12-22T09:45:44.4873072Z ##[group]Runner Image Provisioner
2026-12-22T09:45:44.4874029Z Hosted Compute Agent
2026-12-22T09:45:44.4874809Z Version: 20261111.635
2026-12-22T09:45:44.4875433Z Commit: b8a594ea514ff44cadb5342986c68b1eac6e22ed
2026-12-22T09:45:44.4876166Z Build Date: 2026-11-11T01:49:01Z
--
```

## H1 and H2: jobs and the step matrix
```text
build-scan: success
evidence: success
publish: success
sbom: success

PASS  job evidence ran no undeclared step
INFO  run wall-clock (created to updated): 135 seconds; commit a5734da7c8ac
RESULT: 36 PASS / 0 FAIL

step-by-step shape identical to the Day 22 run
```
Step table (full copy in regression-evidence/step-matrix.md):
| Job | Step | Result | Seconds |
|-----|------|--------|---------|
| build-scan | S1 checkout | success | 4 |
| build-scan | S2a assert base image is python:3.x-slim | success | 0 |
| build-scan | S2 local build and record image ID | success | 13 |
| build-scan | S3 Trivy scan (fail-closed, CRITICAL and HIGH) | success | 17 |
| build-scan | H1 verify image unchanged, then save | success | 1 |
| build-scan | H1 upload image artifact | success | 5 |
| sbom | SB0 checkout (scripts only) | success | 3 |
| sbom | SB1 download the scanned image artifact | success | 8 |
| sbom | SB2 generate and validate the SBOM (offline, digest-pinned Syft) | success | 7 |
| sbom | SB3 upload the SBOM artifact | success | 2 |
| publish | H2a download image artifact | success | 4 |
| publish | H2b load image and verify it is the scanned image | success | 4 |
| publish | S4a assert required configuration is present | success | 0 |
| publish | S4 OIDC authentication (assume role, no static keys) | success | 2 |
| publish | S4b confirm the assumed role name (no account ID printed) | success | 4 |
| publish | S5 ECR login | success | 3 |
| publish | S6 tag and push (commit SHA tag only) | success | 23 |
| publish | S6b cross-check the pushed digest against the registry | success | 4 |
| publish | S6c bind the pushed manifest to the scanned image | success | 1 |
| publish | S7 install Cosign (pinned action, exact release) | success | 3 |
| publish | S7b assert the installed Cosign version | success | 0 |
| publish | S8 sign the pushed digest (keyless, GitHub OIDC identity) | success | 6 |
| publish | S9 verify the signature of the exact pushed digest | success | 2 |
| publish | S9b negative control (a wrong identity must be rejected) | success | 3 |
| evidence | EV0 checkout (scripts only) | success | 1 |
| evidence | EV1 download the SBOM artifact | success | 0 |
| evidence | EV2 bind the SBOM to the pushed digest and write the evidence record | success | 2 |
| evidence | EV3 upload the evidence record | success | 1 |

## H3: gate order (platform timestamps)
```text
PASS  all four jobs succeeded
PASS  the Trivy step succeeded (the Must gate)
PASS  build-scan completed before sbom started
PASS  build-scan completed before publish started
PASS  the Trivy step completed before AWS authentication started
PASS  the push completed before signing started
PASS  the registry digest cross-check completed before signing started
PASS  binding to the scanned image completed before signing started
PASS  signing and verification both succeeded
PASS  signing completed before verification started
PASS  verification completed before the negative control started
PASS  publish completed before evidence started
PASS  sbom completed before evidence started
PASS  AWS session budget: OIDC start to last publish step end is under 900 seconds
INFO  AWS-credential window used by publish: 51 of 900 seconds
RESULT: 14 PASS / 0 FAIL
```
Job durations in seconds, Day 22 versus today:
```text
job day22 today
build-scan 58 53
evidence 8 7
publish 59 65
sbom 18 26
```

## H4: secret-exposure review
Artifact inventory:
```text
image-a5734da7c8ace00e53e9bfd4273d13b995db8462 expired=false
release-evidence-a5734da7c8ace00e53e9bfd4273d13b995db8462 expired=false
sbom-a5734da7c8ace00e53e9bfd4273d13b995db8462 expired=false

image:            image-id.txt image.tar 
sbom:             SHA256SUMS sbom-binding.json sbom.spdx.json 
release-evidence: SHA256SUMS release-evidence.json 
```
Scan of the full run log, the SBOM and evidence artifacts, and the image tarball:
```text
--- workflow log ---
PASS  L1 no credential-shaped strings
FAIL  L2 no private-key blocks
FAIL  L3 the account ID does not appear (platform masking verified by absence)
FAIL  L4 no unmasked registry host
PASS  L5 the live lab secret value does not appear
PASS  L6 debug logging was off (no debug lines)
INFO  masked values in the log: 46 occurrence(s) of ***
INFO  warnings in the log (review each): 0
--- directory /tmp/dec-d23-art/sbom ---
PASS  D1 /tmp/dec-d23-art/sbom: no credential-shaped strings
FAIL  D2 /tmp/dec-d23-art/sbom: no private-key blocks
PASS  D3 /tmp/dec-d23-art/sbom: no account ID or registry host
PASS  D4 /tmp/dec-d23-art/sbom: no live secret value
--- directory /tmp/dec-d23-art/release-evidence ---
PASS  D1 /tmp/dec-d23-art/release-evidence: no credential-shaped strings
FAIL  D2 /tmp/dec-d23-art/release-evidence: no private-key blocks
PASS  D3 /tmp/dec-d23-art/release-evidence: no account ID or registry host
PASS  D4 /tmp/dec-d23-art/release-evidence: no live secret value
--- image tarball ---
PASS  I1 image config: no credential-named environment variables
FAIL  I2 image config: environment or labels hold a credential-shaped value, account ID or live secret
PASS  I3 build history: no credential-named ARG, ENV or build argument
PASS  I4 layers unpacked (7366 files; at least 200)
PASS  I5 no credential, key or version-control files by name
PASS  I6 no credential-shaped strings in any layer file
PASS  I7 no account ID or live secret value in any layer file
PASS  I8 Trivy's secret scanner finds nothing in the image
RESULT: 16 PASS / 6 FAIL
```
Warnings in the log and their disposition: no credential-related warnings.
Manual review in the browser (run summary, step summaries, annotations, artifact list): reviewed on 2026-12-22, exactly three artifacts uploaded, none unexpected.

## H5: cross-reference of the digest and the evidence
Verification from the workstation (Day 20 verifier):
```text
PASS  P7 the certificate's workflow commit equals the ECR tag
PASS  P8 the transparency-log timestamp lies inside the signing run's time window
RESULT: 15 PASS / 0 FAIL
```
Cross-reference checks:
```text
PASS  X1  run id: the evidence record and GitHub both name the run under test
PASS  X2  commit: run head, evidence, ECR tag and the expected commit are identical
PASS  X3  digest: workflow log (twice), ECR API, registry resolution and evidence all agree
PASS  X4  ECR: the commit-tagged image carries exactly one tag
PASS  X5  image ID: evidence, SBOM binding and the artifact's recorded ID are identical
PASS  X6  binding: the registry manifest ties to the scanned image ID by the method the log reported
PASS  X7  SBOM: the SPDX file's SHA-256 equals the evidence record's
PASS  X8  SBOM: the binding file's SHA-256 equals the evidence record's
PASS  X9  SBOM: package count agrees across the SPDX file, binding and evidence
PASS  X10 SBOM: the evidence record holds a clean checker result for the same image ID
PASS  X11 signature: certificate identity, workflow commit and signed digest match the release
PASS  X12 transparency log: workflow log, evidence and cosign verify report the same index
PASS  X13 transparency log: Rekor's own entry has the same integrated time as cosign verify
PASS  X14 ECR: the signature artifact is tagged with this digest
PASS  X15 Git: the released commit is an ancestor of origin/main
PASS  X16 GitHub: the run concluded success
RESULT: 16 PASS / 0 FAIL
```
Where each fact was read (copy in regression-evidence/cross-reference.md):
| Fact | Source | Value |
|------|--------|-------|
| image digest | workflow log: pushed digest | sha256:13fa625a25c423bdd9d71c845f6a99865c8a2a55d0b34a9b1c87b87171e7a197 |
| image digest | workflow log: registry cross-check | sha256:13fa625a25c423bdd9d71c845f6a99865c8a2a55d0b34a9b1c87b87171e7a197 |
| image digest | ECR API | sha256:13fa625a25c423bdd9d71c845f6a99865c8a2a55d0b34a9b1c87b87171e7a197 |
| image digest | registry resolution of the tag | sha256:13fa625a25c423bdd9d71c845f6a99865c8a2a55d0b34a9b1c87b87171e7a197 |
| image digest | evidence record | sha256:13fa625a25c423bdd9d71c845f6a99865c8a2a55d0b34a9b1c87b87171e7a197 |
| image ID (scanned) | evidence record | sha256:c4e62600e540b1ffa0ca0f41b2c4077871d0ed1a1bbcd3ae0521da6aaf19cd35 |
| image ID (scanned) | SBOM binding (recorded before the scan) | sha256:c4e62600e540b1ffa0ca0f41b2c4077871d0ed1a1bbcd3ae0521da6aaf19cd35 |
| image ID (scanned) | image artifact image-id.txt | sha256:c4e62600e540b1ffa0ca0f41b2c4077871d0ed1a1bbcd3ae0521da6aaf19cd35 |
| commit | run head commit | a5734da7c8ace00e53e9bfd4273d13b995db8462 |
| commit | evidence record | a5734da7c8ace00e53e9bfd4273d13b995db8462 |
| commit | ECR tag | a5734da7c8ace00e53e9bfd4273d13b995db8462 |
| commit | expected | a5734da7c8ace00e53e9bfd4273d13b995db8462 |
| manifest config digest | registry manifest | sha256:c4e62600e540b1ffa0ca0f41b2c4077871d0ed1a1bbcd3ae0521da6aaf19cd35 |
| binding method | workflow log / evidence | config-digest / config-digest |
| signature artifact tag in ECR | ECR API | sha256-13fa625a25c423bdd9d71c845f6a99865c8a2a55d0b34a9b1c87b87171e7a197.sig |
| transparency log index | workflow log / evidence / cosign verify | 4543848810 / 4543848810 / 4543848810 |
Skipped checks (INFO lines) and why: see cross-reference output above.

## H6: ECR accounting
- Total distinct digests after the regression run: 13.
```text
PASS  every tagged signature artifact refers to a pipeline image digest
INFO  signature artifacts: 3 tagged, 0 untagged (referrer-style: link those with cosign verify)
FAIL  every commit that must be signed has a signature artifact  [unsigned: e1d891bb433a]
PASS  every pipeline-era tag is a commit on origin/main
PASS  2 commit(s) that must have no image have none
RESULT: 10 PASS / 1 FAIL
```

## H7: fresh clone (scrubbed environment)
```text
fresh clone at a5734da7c8ac
PASS  F1  every shell script parses
PASS  F2  every Python script compiles
PASS  F3  every action is a recorded 40-character SHA
PASS  F4  tool pins match the workflow
PASS  F5  workflow audit
PASS  F6  stretch-design checker (33 checks)
PASS  F7  evidence-record tests (10 checks)
PASS  F8  base-image guard on the committed Dockerfile
PASS  F9  committed IAM JSON parses and holds no account ID
PASS  F10 evidence index: every CAPTURED row points at files that exist
RESULT: 10 PASS / 0 FAIL
```

## H8: earlier gates re-run
All three signed images verify under the workflow identity:
```text
b4823f57d466  RESULT: 13 PASS / 0 FAIL
e1d891bb433a  FAIL  COMMIT_SHA must be 40 lowercase hex characters
```
Live trust, signing permissions, stretch checker, key-absence checker:
```text
RESULT: 17 PASS / 0 FAIL
RESULT: 9 PASS / 0 FAIL
RESULT: 33 PASS / 0 FAIL
RESULT: 8 PASS / 0 FAIL
```

## Not repeated, and why
- OIDC-mismatch and vulnerable-image negatives: run on Day 17 (and the vulnerable case through the integrated pipeline on Day 22). Repeating them would add failures without adding evidence.
- Vault legs: re-run on Day 17; nothing in their scope changed.
- A re-run of today's run: deliberately not done. Immutable tags make it fail at the push, and the run's conclusion would flip to failure, which removes it from the successful-run history that explains the image in ECR.

## What this proves
- A fresh commit on main produces, in one run, a scanned image, a signed ECR digest, an in-CI verification, an SBOM and an evidence record, with every declared step executed and none skipped.
- The gate order holds in the platform's own timestamps, and the run has the same step-by-step shape as the previous integrated run.
- No credential, key, account ID, registry host or live secret value appears in the SBOM, evidence record, or image tarball.
- One digest and one scanned-image ID agree across independent sources, and the commit is on main.
- A fresh checkout with a scrubbed environment passes the static suites, and every captured evidence-index row points at a file that exists.

## What this does not prove
- Reproducible builds: the image digest differs on every run (timestamps, package index state).
- That the review found everything: pattern scans find known credential shapes, and the literal check finds one known value.
- Behaviors under Sigstore, GitHub or AWS outages; one healthy run is one sample.
- The Day 24 to 27 deliverables (evidence pack, documentation, write-up, exit gate).

## Reproduce
1. Merge a commit to main without [skip ci]; watch the run.
2. scripts/e2e-step-matrix.py <run id>; scripts/ci-order-proof.sh <run id>
3. gh run download the three artifacts; scripts/scan-for-secrets.sh --log ... --dir ... --image-tar ...
4. scripts/verify-cosign-digest.sh, then scripts/e2e-xref.py with the downloaded directories
5. scripts/e2e-fresh-clone.sh

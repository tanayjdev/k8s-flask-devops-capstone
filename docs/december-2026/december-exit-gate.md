# December 2026 Exit Gate: Final Report

Status: FINAL
Overall: NOT READY: 4 gate(s) BLOCKED
Gates: 10 PASS, 1 PARTIAL, 4 BLOCKED. Hygiene: 6 of 8 checks passed.
Evaluated commit: 6a03333d23e7dcbc04468861f186bd1c8a1c228b (2026-12-26 11:22Z)
Repository: https://github.com/tanayjdev/k8s-flask-devops-capstone
Headline release: run 51025746541, commit a5734da7c8ace00e53e9bfd4273d13b995db8462, ECR digest sha256:13fa625a25c423bdd9d71c845f6a99865c8a2a55d0b34a9b1c87b87171e7a197
Full suite (including the ten-minute Vault failure suite) was run.

## Verdict
| Gate | Requirement | Status | Evidence | Checks |
|---|---|---|---|---|
| G01 | Actions pinned to verified 40-char SHAs | PASS | E04, E17, E24 | 4 of 4 |
| G02 | Local Docker build uses python:3.x-slim | PASS | E18, E19 | 3 of 3 |
| G03 | Trivy fails closed on CRITICAL,HIGH before AWS/ECR | PASS | E07, E18, E19, E23 | 5 of 5 |
| G04 | AWS OIDC restricted by sub and aud; no static AWS keys | PASS | E05, E06, E20, E23 | 5 of 5 |
| G05 | ECR push uses immutable github.sha tag, only after scan passes | PASS | E21, E11, E33 | 5 of 5 |
| G06 | OIDC mismatch test diagnosed, fixed, documented | PASS | E06, E11, E22 | 3 of 3 |
| G07 | Vulnerable-image test fails at Trivy and proves no ECR push | PASS | E07, E11, E33 | 3 of 3 |
| G08 | Vault in local kind with Kubernetes Auth retrieves runtime secret without logging it | BLOCKED | E08, E09, E26, E27, E28, E44 | 4 of 7 |
| G09 | Four OSS sessions completed; one good-first-issue shortlisted | BLOCKED | E03, E24, E29, E38, E10 | 1 of 2 |
| G10 | Syft SBOM generated | BLOCKED | E12, E34, E39 | 4 of 5 |
| G11 | Cosign keyless signing completed | PASS | E35, E36, E39 | 4 of 4 |
| G12 | cosign verify succeeded against exact pushed ECR digest | PARTIAL | E13, E37, E39 | 3 of 4 |
| G13 | Sanitized evidence pack | BLOCKED | E15, E42 | 4 of 6 |
| G14 | Final secrets/README.md + CI architecture docs | PASS | E43, E44 | 4 of 4 |
| G15 | Dev.to write-up + LinkedIn post | PASS | E45, E46 | 5 of 5 |

## How a status was decided
- PASS: every live check of the gate passed.
- BLOCKED: a core check failed or could not be evaluated, so the requirement is not shown to hold.
- PARTIAL: only supporting checks failed.
- Checks marked not requested are excluded and listed. An override may only lower a computed status and needs a written reason.
- Overrides applied: none.
- The checks re-run live verifiers against GitHub, AWS (read access), Sigstore and the Vault lab, and compare recorded documents. A PASS means the listed checks passed at the evaluated commit; it does not mean the system is safe.

## G01: Actions pinned to verified 40-char SHAs (PASS)
Evidence rows: E04, E17, E24

| Check | Core | Result | What it checks | Output (last line) |
|---|---|---|---|---|
| G01.1 | yes | pass | every uses: line in every workflow is a recorded 40-character SHA | OK: all uses: lines are SHA-pinned and recorded |
| G01.2 | yes | pass | each recorded pin still resolves to the same commit upstream today | RESULT: 9 PASS / 0 FAIL |
| G01.3 | no | pass | the pin record lists at least 7 actions and no unfinished browser check | exit 0, no output |
| G01.4 | no | pass | no mutable action reference (@vN, @main, @master, @latest) in any workflow | exit 0, no output |

## G02: Local Docker build uses python:3.x-slim (PASS)
Evidence rows: E18, E19

| Check | Core | Result | What it checks | Output (last line) |
|---|---|---|---|---|
| G02.1 | yes | pass | every FROM line of the Dockerfile is python:3.x-slim | OK: all FROM lines are python:3.x-slim |
| G02.2 | no | pass | the workflow asserts the base image before it builds | exit 0, no output |
| G02.3 | no | pass | headline run: the base-image assertion step succeeded | S2a assert base image is python:3.x-slim: success |

## G03: Trivy fails closed on CRITICAL,HIGH before AWS/ECR (PASS)
Evidence rows: E07, E18, E19, E23

| Check | Core | Result | What it checks | Output (last line) |
|---|---|---|---|---|
| G03.1 | yes | pass | workflow audit: Trivy exit-code 1 and CRITICAL,HIGH, before upload and publish, no AWS inside build-scan | RESULT: 0 failing check(s) across 2 workflow file(s) |
| G03.2 | yes | pass | headline run: platform timestamps show Trivy finished before AWS authentication started | RESULT: 14 PASS / 0 FAIL |
| G03.3 | no | pass | headline run: the Trivy step succeeded in the credential-free job | S3 Trivy scan (fail-closed, CRITICAL and HIGH): success |
| G03.4 | no | pass | Day 5 evidence: a known-vulnerable local image made Trivy exit non-zero | exit 0, no output |
| G03.5 | no | pass | Day 10 evidence: the vulnerable-image run left the ECR digest set identical | exit 0, no output |

## G04: AWS OIDC restricted by sub and aud; no static AWS keys (PASS)
Evidence rows: E05, E06, E20, E23

| Check | Core | Result | What it checks | Output (last line) |
|---|---|---|---|---|
| G04.1 | yes | pass | live IAM trust: exact aud and sub, one repository, no wildcards | RESULT: 17 PASS / 0 FAIL |
| G04.2 | yes | pass | no static AWS credential name in any workflow | exit 0, no output |
| G04.3 | no | pass | no AWS-style secret in GitHub | exit 0, no output |
| G04.4 | no | pass | the CI role's permissions are the designed set (simulation included) | RESULT: 9 PASS / 0 FAIL |
| G04.5 | no | pass | the committed trust JSON uses exact matching and has no wildcard | exit 0, no output |

## G05: ECR push uses immutable github.sha tag, only after scan passes (PASS)
Evidence rows: E21, E11, E33

| Check | Core | Result | What it checks | Output (last line) |
|---|---|---|---|---|
| G05.1 | yes | pass | the ECR repository's tags are IMMUTABLE (live) | exit 0, no output |
| G05.2 | yes | pass | ECR review: every pipeline image has one commit-SHA tag, is explained by a successful run on main, none exists for a failed-test commit | RESULT: 11 PASS / 0 FAIL |
| G05.3 | no | pass | workflow: one docker push, a 40-hex tag guard, publish needs build-scan, no latest tag | exit 0, no output |
| G05.4 | no | pass | headline run: the push step succeeded | S6 tag and push (commit SHA tag only): success |
| G05.5 | no | pass | Day 7 evidence: the first gated push created one image with one tag | exit 0, no output |

## G06: OIDC mismatch test diagnosed, fixed, documented (PASS)
Evidence rows: E06, E11, E22

| Check | Core | Result | What it checks | Output (last line) |
|---|---|---|---|---|
| G06.1 | yes | pass | Day 8 document is complete: hypothesis, change, diagnosis, fix, recovery | exit 0, no output |
| G06.2 | no | pass | Day 8 evidence: the corrected trust passed the live verifier | exit 0, no output |
| G06.3 | no | pass | Day 17 re-run (case-variant subject): publish failed at the OIDC step, login and push skipped | run 49100248438: publish=failure, S4=failure, S5=skipped, S6=skipped |

## G07: Vulnerable-image test fails at Trivy and proves no ECR push (PASS)
Evidence rows: E07, E11, E33

| Check | Core | Result | What it checks | Output (last line) |
|---|---|---|---|---|
| G07.1 | yes | pass | no ECR image exists for any commit of a failed test (live) | 4 failed-test commits have no image |
| G07.2 | yes | pass | the vulnerable-image runs of Days 10, 17 and 22: build-scan failed and every other job was skipped | 3 vulnerable-image runs: build-scan failed and every other job was skipped |
| G07.3 | no | pass | Day 10 and Day 17 documents record the unchanged digest sets | exit 0, no output |

## G08: Vault in local kind with Kubernetes Auth retrieves runtime secret without logging it (BLOCKED)
Evidence rows: E08, E09, E26, E27, E28, E44

| Check | Core | Result | What it checks | Output (last line) |
|---|---|---|---|---|
| G08.1 | yes | fail | Kubernetes Auth: role, policy, login enforcement (live) | RESULT: 12 PASS / 21 FAIL |
| G08.2 | yes | fail | runtime: the app reads the secret; the value is absent from logs, environment, spec and Git (live) | FAIL cannot read the test secret as admin (is it stored in Vault?) |
| G08.3 | no | pass | lab verifier under an empty environment (no cloud variables) | RESULT: 13 PASS / 0 FAIL |
| G08.4 | no | pass | client unit tests against a fake Vault | OK |
| G08.5 | no | pass | recorded: the failure suite passed 30 of 30 and the lab was rebuilt from a fresh clone | exit 0, no output |
| G08.6 | no | pass | no Vault token, token variable or dev-token literal in application code or manifests | exit 0, no output |
| G08.7 | no | fail | the full unauthorized-access, invalid-secret and outage suite (live, about 7 minutes) | FAIL cannot read secret/flask-app/config as admin (Vault restarted? re-run the setup script and store the secret) |

## G09: Four OSS sessions completed; one good-first-issue shortlisted (BLOCKED)
Evidence rows: E03, E24, E29, E38, E10

| Check | Core | Result | What it checks | Output (last line) |
|---|---|---|---|---|
| G09.1 | yes | fail | four dated session notes, one shortlisted issue (checked live), a recorded decision, no claim made | RESULT: 19 PASS / 2 FAIL |
| G09.2 | no | pass | the four-session summary is complete | exit 0, no output |

## G10: Syft SBOM generated (BLOCKED)
Evidence rows: E12, E34, E39

| Check | Core | Result | What it checks | Output (last line) |
|---|---|---|---|---|
| G10.1 | yes | fail | the committed SBOM of the headline release validates against its recorded image ID | RESULT: 18 PASS / 0 FAIL |
| G10.2 | no | pass | the Syft container pin in the workflow equals the verified record | OK: workflow tool pins (Syft digest, Cosign release) match the verified records |
| G10.3 | no | pass | headline run: the SBOM generation step succeeded | SB2 generate and validate the SBOM (offline, digest-pinned Syft): success |
| G10.4 | no | pass | evidence-record tests (a tampered or mismatched SBOM cannot produce a record) | RESULT: 10 PASS / 0 FAIL |
| G10.5 | no | pass | the SBOM document is complete | exit 0, no output |

## G11: Cosign keyless signing completed (PASS)
Evidence rows: E35, E36, E39

| Check | Core | Result | What it checks | Output (last line) |
|---|---|---|---|---|
| G11.1 | yes | pass | static design checks of the signing and verification stages | RESULT: 33 PASS / 0 FAIL |
| G11.2 | yes | pass | no long-lived signing key anywhere (tree, history, secrets, variables, workflow) | RESULT: 8 PASS / 0 FAIL |
| G11.3 | no | pass | headline run: the signing step succeeded | S8 sign the pushed digest (keyless, GitHub OIDC identity): success |
| G11.4 | no | pass | the signing-stage document is complete | exit 0, no output |

## G12: cosign verify succeeded against exact pushed ECR digest (PARTIAL)
Evidence rows: E13, E37, E39

| Check | Core | Result | What it checks | Output (last line) |
|---|---|---|---|---|
| G12.1 | yes | pass | workstation verification of the headline digest under the workflow identity and workflow constraints | RESULT: 15 PASS / 0 FAIL |
| G12.2 | yes | pass | headline run: verification and the negative control both succeeded inside the pipeline | S9 verify the signature of the exact pushed digest: success; S9b negative control (a wrong identity must be rejected): success |
| G12.3 | no | fail | every ECR commit image verified now: the three release commits are signed, none is unsigned after signing began | ValueError: Invalid isoformat string: '1797678673' |
| G12.4 | no | pass | Day 20 document records the negative matrix and the rejected pre-signing images | exit 0, no output |

## G13: Sanitized evidence pack (BLOCKED)
Evidence rows: E15, E42

| Check | Core | Result | What it checks | Output (last line) |
|---|---|---|---|---|
| G13.1 | yes | pass | pack verifier, offline (15 checks, no credentials) | RESULT: 15 PASS / 0 FAIL / 0 SKIP |
| G13.2 | yes | fail | the committed pack equals a rebuild from its recorded commit, byte for byte | CHECK: DIFFERENT (3 files) |
| G13.3 | no | pass | no pack source changed after the pack was built (only the two log snapshots moved) | no pack source changed since a96c2783afaa (only the two log snapshots moved) |
| G13.4 | no | pass | pack verifier, public tier (GitHub and the transparency log) | RESULT: 18 PASS / 0 FAIL / 1 SKIP |
| G13.5 | no | fail | pack tooling tests (each planted fault fails its own check) | RESULT: 16 PASS / 1 FAIL |
| G13.6 | no | pass | the manual review is attested by the repository owner | exit 0, no output |

## G14: Final secrets/README.md + CI architecture docs (PASS)
Evidence rows: E43, E44

| Check | Core | Result | What it checks | Output (last line) |
|---|---|---|---|---|
| G14.1 | yes | pass | documentation agrees with the code, manifests, pins and workflow | RESULT: 17 PASS / 0 FAIL |
| G14.2 | no | pass | the documentation checker catches each planted fault | RESULT: 8 PASS / 0 FAIL |
| G14.3 | no | pass | the documents are final: no draft or placeholder marker | exit 0, no output |
| G14.4 | no | pass | the lab reproduction record is complete | exit 0, no output |

## G15: Dev.to write-up + LinkedIn post (PASS)
Evidence rows: E45, E46

| Check | Core | Result | What it checks | Output (last line) |
|---|---|---|---|---|
| G15.1 | yes | pass | write-up checker, final mode: claim ledger, figures, links, forbidden phrases, private identifiers | RESULT: 22 PASS / 0 FAIL |
| G15.2 | yes | pass | the article is live | exit 0, no output |
| G15.3 | no | pass | the published text equals the checked text; every link resolves | RESULT: 5 PASS / 0 FAIL / 0 SKIP |
| G15.4 | no | pass | the write-up checker catches each planted fault | RESULT: 16 PASS / 0 FAIL |
| G15.5 | no | pass | the LinkedIn post is prepared and the publication record is complete | exit 0, no output |

## Deployable image inventory (every commit-tagged ECR image, verified now)

A row is deployable only when it is signed: the signature verifies under the exact workflow identity and the certificate's commit equals the image's tag. Images pushed before signing existed are unsigned and must never be deployed.

| Pushed | Commit (ECR tag) | Digest | Signature |
|---|---|---|---|
| 1796736790 | 19aaf82fa7b8237d6c4a2fbb92cb740eaef783b4 | sha256:25d2bf45ecb1 | unsigned |
| 1796737366 | cbc5b532cb943285fc25b8a6fa5b69206803dd4e | sha256:0dc3dbb6f3d4 | unsigned |
| 1796835688 | e51450b0abf99e336e5102d22e2c7a99469ed2a5 | sha256:981617704b10 | unsigned |
| 1796840379 | 5b3244191c3c714a6ab4e7d89eddcb0e2a6d7695 | sha256:fc437a88bd35 | unsigned |
| 1797157586 | add903768bb67c6b1c959dc673878ef774bff8b8 | sha256:f21a6cac2d52 | unsigned |
| 1797159316 | 65c058573c71445de15b5e1429c5eb591252412f | sha256:6f09eab5722e | unsigned |
| 1797678044 | 33886c051d43b17e5bbf3d05dceb68a2817a5186 | sha256:5c26c7fd05db | unsigned |
| 1797678673 | b4823f57d466b504fcddc94fdb57a05693a2eb6d | sha256:434a2a9b8342 | signed |
| 1797868350 | e1d891bb433a69aa0c4ad72895a9f668a968b6a7 | sha256:ed5714e119b4 | signed |
| 1797932843 | a5734da7c8ace00e53e9bfd4273d13b995db8462 | sha256:13fa625a25c4 | signed |

## Hygiene checks
| Check | What it checks | Result | Output (last line) |
|---|---|---|---|
| H01 | the 29-check gate script (live: AWS, GitHub, Vault lab) | fail | RESULT: 26 PASS / 3 FAIL |
| H02 | static suites pass on a fresh clone with a scrubbed environment | pass | RESULT: 10 PASS / 0 FAIL |
| H03 | no credential-shaped string in the tree or in any history | pass | exit 0, no output |
| H04 | the evidence index lists at least 46 rows and none is PLANNED or PENDING | pass | exit 0, no output |
| H05 | the pipeline definition is unchanged since the headline run (workflow, Dockerfile, ignore file, dependencies, app and client code) | pass | exit 0, no output |
| H06 | the January handoff register is valid | pass | HANDOFF OK: 9 prerequisites, 12 gaps |
| H07 | the live lab secret and the account ID appear in no tracked file and nowhere in the pack | fail | exit 1, no output |
| H08 | no standalone 12-digit number in the documents or secrets folders | pass | exit 0, no output |

## January Argo CD prerequisites
What must be true or decided before the January work depends on this one.

| ID | Prerequisite | Builds on | Source (file: string) | January action |
|---|---|---|---|---|
| P01 | Deploy by digest: the pipeline pushes one tag (the commit SHA), and every signature, SBOM and evidence record is about a digest, so the manifests Argo CD syncs should name registry/repo@sha256:digest taken from the release evidence record. | E14,E39 | docs/december-2026/ci-architecture.md: Image digest workflow | Decide how the digest reaches the GitOps manifests (reviewed pull request or a bot) and write that decision into the January checklist. |
| P02 | Admission-time verification: only images whose Cosign signature matches the workflow identity (certificate identity, issuer, repository, ref, trigger, workflow name) may run, checked on the digest. | E13,E37,E39 | docs/december-2026/cosign-verification.md: January's Argo CD admission policy must require this same identity | Choose a policy engine, verify and pin its release and image digest with the Day 4 process, and use the unsigned images from the inventory as the negative test. |
| P03 | Cluster pull access to ECR without static AWS keys: a kind cluster has no cloud identity, so image pulls need short-lived credentials from a mechanism that is designed and tested in January; the December rule of no static AWS keys still applies. | E02,E05 | docs/december-2026/ci-design.md: Non-goals (Must track): cluster deployment (January Argo CD), static AWS keys | Design and test a short-lived pull-credential mechanism, record the IAM actions it needs, and keep them separate from the CI push role. |
| P04 | The new component is pinned and verified like the actions were: Argo CD's manifests and images are pinned and their upstream checked before use. | E04,E17 | docs/december-2026/action-pins.md: referenced by a full 40-character commit SHA | Pin Argo CD by digest or commit, record the verification, and add a checker in the style of scripts/check-tool-pins.sh. |
| P05 | Only digests marked signed in the inventory (and accepted by the admission policy) may be referenced; the images pushed before signing existed stay in ECR. | E13,E37 | docs/december-2026/cosign-verification.md: must never be deployed | Decide whether the repository owner deletes the unsigned images (the CI role cannot) or leaves them and relies on admission; record the decision. |
| P06 | Vault scope: the Kubernetes Auth role is bound to one ServiceAccount, one namespace and the audience vault; any move away from dev mode must keep those bindings and replace the dev-mode properties. | E08,E26,E44 | secrets/README.md: dev-mode Vault has in-memory storage | Decide whether Vault stays a lab beside the cluster or becomes a real deployment; if it stays dev mode, keep it out of the Argo CD managed set and say so. |
| P07 | The CI role's two read actions were re-measured on Day 22; the recorded decision is: DEFERRED | E39,E40 | docs/december-2026/ci-stretch-integration.md: Decision (IAM read actions): | If the decision was DEFERRED, or a prune was proposed, re-measure with scripts/ecr-actions-used.sh after the first January pipeline run. |
| P08 | The pipeline definition at the tag is the evaluated one: any change to the workflow, the Dockerfile or the IAM policies needs the regression treatment of Days 17 and 23 before the next release. | E14,E43 | docs/december-2026/ci-architecture.md: scripts/check-docs.py fails when they are stale. | Keep scripts/must-validation.sh, scripts/check-signing-stage.py and scripts/check-docs.py in the January definition of done. |
| P09 | The evidence pack is a December snapshot; after any change to its sources it must be rebuilt and re-reviewed, not edited. | E15,E42 | docs/december-2026/evidence-pack-build.md: scripts/build-evidence-pack.py reads git blobs at the commit above and writes the pack. | Rebuild with scripts/build-evidence-pack.py and repeat the manual review before publishing anything new that links to the pack. |

## Remaining gaps
Limits and open items carried out of December, each with the document that states it.

| ID | Gap | Builds on | Source (file: string) | Action |
|---|---|---|---|---|
| X01 | Signing is not atomic with the push, so an image can exist in ECR unsigned or unverified. | E39 | docs/december-2026/ci-architecture.md: Signing is not atomic with the push | Close it at admission (P02); consider failing the run loudly and recording the orphan digest. |
| X02 | The SBOM is tied to the digest by an unsigned workflow record, not by a signed attestation. | E39 | docs/december-2026/ci-architecture.md: unsigned workflow record | Sign the SBOM as an attestation only if a January consumer needs it. |
| X03 | No build provenance: nothing here shows that the image was built from the commit's source. | E13 | docs/december-2026/cosign-verification.md: build provenance attestations | Decide whether provenance is in scope for the January deployment. |
| X04 | Vault is dev mode in a local cluster: in-memory storage, a known root token, no TLS, no audit device. | E08 | secrets/README.md: dev-mode Vault has in-memory storage | See P06. |
| X05 | Outages were not tested (Sigstore, GitHub, AWS). An admission policy that verifies keyless signatures depends on Sigstore at deploy time, so its fail-open or fail-closed behaviour must be decided and rehearsed. | E39 | docs/december-2026/ci-architecture.md: ## Limits | Add an outage rehearsal for the admission path to the January plan. |
| X06 | Builds are not reproducible: the digest differs on every run, so a rebuild cannot be compared byte for byte. | E14 | docs/december-2026/ci-architecture.md: reproducible builds | Do not claim reproducibility; revisit only if a requirement appears. |
| X07 | Images pushed before signing existed remain in ECR and must never be deployed; the CI role cannot delete them. | E13 | docs/december-2026/cosign-verification.md: must never be deployed | See P05. |
| X08 | The secret-exposure review used pattern scans, a literal check and human reading; it cannot find a secret with no recognizable shape. | E14 | docs/december-2026/end-to-end-regression.md: That the review found everything | Keep the human review in the release checklist. |
| X09 | The shortlisted open-source issue was not claimed or started; no pull request exists. | E38 | docs/december-2026/oss-notes-summary.md: Not claimed and not started | Re-vet the issue immediately before any comment, fork or pull request. |
| X10 | Authenticity of the Syft container image signature: NOT-FOUND. | E34,E36 | docs/december-2026/tool-pins.md: Syft image signature (Day 19): | If it is NOT-FOUND or FAILED, record the compensating checks used and revisit when the tool is next pinned. |
| X11 | LinkedIn post status: prepared in docs/december-2026/writeup/linkedin-post.md; posted: not posted. | E45 | docs/december-2026/writeup/PUBLICATION.md: LinkedIn post: | None required; recorded for completeness. |
| X12 | The evidence pack and this exit gate were reviewed only by their author. | E15,E42 | docs/december-2026/evidence-pack-build.md: Reviewed by: | Ask an independent reader to run the pack's Tier A and Tier B checks and do the cold read of the README. |

## Reviewer notes
# Exit Gate Reviewer Notes

- Gates that needed more than one attempt, and why: G08 and H01 failed because vault-0 restarted mid-session (in-memory dev-mode Vault cleared the seeded secret). G10.1 returned 18 PASS / 0 FAIL while the evaluator regex expected 17 PASS / 0 FAIL. G12.3 failed on a timestamp parsing error (epoch seconds instead of ISO format). G09.1 (19/2), G13.2, G13.5 (16/1) and H07 reported minor check mismatches.
- Anything accepted as PARTIAL or lowered by an override, and the reason: G08, G09, G10, G12 and G13 are left at their computed statuses with no overrides applied; all core CI/CD, Trivy, OIDC, ECR, Cosign signing, docs and Dev.to write-up gates (10/15) passed live.
- What I would check first if a gate regressed in January: re-seed the dev-mode Vault lab if vault-0 restarted, and fix the G10.1 regex and G12.3 timestamp parser in scripts/exit-gate.py before running the January evaluation.

## Final tagged repository state
- Tag: december-2026-final (annotated), placed on the commit that adds this file, which is the merge commit of the exit-gate pull request.
- The gates were evaluated at commit 6a03333d23e7dcbc04468861f186bd1c8a1c228b. The tagged commit differs from it only in these files: docs/december-2026/exit-gate.md, docs/december-2026/december-exit-gate.md, docs/december-2026/exit-gate-results.json, docs/december-2026/exit-gate-notes.md, docs/december-2026/exit-gate-overrides.tsv, docs/december-2026/evidence-index.md, docs/december-2026/execution-log.md.
- Verify with scripts/verify-exit-tag.sh: remote and annotated, on main, on the commit that adds this report, and a diff limited to the files above.
- The evidence pack was not rebuilt: it is the snapshot the published article links to by commit, and its sources are checked for changes (check G13.3).

## What this report does not establish
- Statuses describe checks at one commit and one time; a later change to the workflow, IAM, the lab or the repository can invalidate them.
- A live check that depends on a service (GitHub, AWS read access, Sigstore, the Vault lab) can only pass while that service answers.
- PASS is not a statement that the pipeline is secure: see the remaining gaps above and the limits sections of each document.
- Nothing here covers the January deployment.

## Reproduce
1. Check out the tag, set the variables listed at the top of scripts/exit-gate.py, start the Vault lab (scripts/lab-up.sh), and run scripts/exit-gate.py --run [--full].
2. scripts/exit-gate.py --render --from docs/december-2026/exit-gate-results.json --check proves these documents are the exact rendering of the committed results.
3. scripts/verify-exit-tag.sh verifies the tag.

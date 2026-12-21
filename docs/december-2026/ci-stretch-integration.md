# Stretch Integration: SBOM, Signing, In-CI Verification and Evidence (Day 22)

Status: COMPLETE
Date (UTC): 2026-12-21
Repository: tanayjdev/k8s-flask-devops-capstone
Account ID and registry host: redacted.

## Hypotheses (written before any run)
| ID | Hypothesis | Expected |
|----|------------|----------|
| H | healthy merge to main | build-scan, sbom, publish and evidence succeed; publish steps S4 to S9b succeed; three artifacts (image, sbom, release-evidence) |
| O | gate order, from the platform's own step timestamps | Trivy finishes before AWS authentication; push, digest cross-check and binding finish before signing; signing finishes before verification; evidence starts after publish and sbom; the AWS credential window stays under 900 seconds |
| B | binding chain | evidence image ID equals the SBOM's recorded image ID; the registry manifest's config digest (or its manifest digest) equals that ID; the evidence digest equals the ECR API digest |
| E | ECR | baseline plus exactly two digests (the commit image and its signature artifact); nothing for the SBOM or evidence |
| V | vulnerable image on a throwaway branch | build-scan fails; sbom, publish and evidence are all skipped; ECR unchanged |
| I | IAM | the CI verification exercises the read actions added on Day 19; a keep-or-prune decision for them rests on CloudTrail evidence |

## As-built architecture
Run under test: https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/50838717076 (commite1d891bb433a69aa0c4ad72895a9f668a968b6a7); signed digest sha256:ed5714e119b4447a84431e6aa3a68336fa12b49e8f970a02490691a8c1d9ccfe; Cosignv2.6.6.

    build-scan   checkout, build, Trivy (CRITICAL,HIGH, exit-code 1), save the scanned image    [no cloud credentials]
       |-----> sbom       Syft (digest-pinned, offline) -> SPDX JSON bound to the scanned image ID   [no cloud credentials]
       |-----> publish    main push only; the only job with OIDC permission                        [AWS credentials, 15 minutes]
                 S4 OIDC -> S5 ECR login -> S6 push (commit-SHA tag) -> S6b registry digest cross-check
                 -> S6c bind to the scanned image ID -> S7 install pinned Cosign -> S7b version assertion
                 -> S8 sign the digest -> S9 verify the signature (identity + 5 workflow constraints) -> S9b negative control
    evidence     needs sbom and publish: SBOM check against the published image ID -> release-evidence.json  [no cloud credentials]

| Gate | How it is enforced | How it is proven |
|------|--------------------|------------------|
| Every downstream job runs only after the Trivy gate | needs: build-scan on sbom and publish; evidence needs both | scripts/check-signing-stage.py (job graph); scripts/ci-order-proof.sh (platform timestamps); the vulnerable-image run (all three skipped) |
| Signing and verification only after the push | same job, later steps; no always() or continue-on-error | order proof: S6, S6b and S6c complete before S8 starts; S8 before S9 |
| Never sign a digest that is not the scanned image | S6c refuses unless the scanned image ID equals the manifest's config digest (or its manifest digest) | rehearsal R2; the evidence chain |
| Verification is of the digest and the identity, not a tag | S9 uses registry/repo@digest and seven constraints; no regexp or tlog-skipping flags | static checker; rehearsal R3, R4 |
| Stretch failures cannot block the Must path | publish needs only build-scan | static checker |

Cleanup done in the workflow: the Day 3 header ("skeleton, stages are placeholders") was replaced by the as-built job map; no placeholder or skeleton wording remains.

## Tooling added
| File | Purpose |
|------|---------|
| scripts/release-evidence.sh and scripts/test-release-evidence.sh | build the evidence record (fail-closed) and 10 local tests |
| scripts/run-step.py | rehearse one workflow step's run body on a workstation |
| scripts/ci-order-proof.sh | order proof from platform timestamps |
| scripts/ecr-actions-used.sh | CloudTrail comparison with the live IAM policy |
| scripts/check-signing-stage.py | 33 static checks of the whole stretch design (replaces the Day 19 checker) |

## Evidence
Static checks before the merge:
```text
RESULT: 33 PASS / 0 FAIL
OK: all uses: lines are SHA-pinned and recorded
OK: workflow tool pins (Syft digest, Cosign release) match the verified records
RESULT: 0 failing check(s) across 2 workflow file(s)
RESULT: 10 PASS / 0 FAIL
```
Workstation rehearsal against the Day 19 image (the workflow's own step text): R1 S6c binds it, R2 S6c refuses a different ID, R3 S9 verifies and sets verified, R4 S9 refuses a wrong commit, R5 S9b passes: 5 of 5 as expected.

Main run:
```text
build-scan: success
evidence: success
publish: success
sbom: success

4 success  S4a assert required configuration is present
5 success  S4 OIDC authentication (assume role, no static keys)
6 success  S4b confirm the assumed role name (no account ID printed)
7 success  S5 ECR login
8 success  S6 tag and push (commit SHA tag only)
9 success  S6b cross-check the pushed digest against the registry
10 success  S6c bind the pushed manifest to the scanned image
11 success  S7 install Cosign (pinned action, exact release)
12 success  S7b assert the installed Cosign version
13 success  S8 sign the pushed digest (keyless, GitHub OIDC identity)
14 success  S9 verify the signature of the exact pushed digest
15 success  S9b negative control (a wrong identity must be rejected)

image-e1d891bb433a69aa0c4ad72895a9f668a968b6a7 expired=false
release-evidence-e1d891bb433a69aa0c4ad72895a9f668a968b6a7 expired=false
sbom-e1d891bb433a69aa0c4ad72895a9f668a968b6a7 expired=false
```
Order proof (platform timestamps):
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
INFO  AWS-credential window used by publish: 47 of 900 seconds
RESULT: 14 PASS / 0 FAIL
```
Log excerpt (sanitized; JWT-shaped strings 0):
```text
2026-12-21T15:52:30.3965659Z [36;1mecho "registry digest equals the pushed digest: ${resolved}"[0m
2026-12-21T15:52:32.0267081Z registry digest equals the pushed digest: sha256:ed5714e119b4447a84431e6aa3a68336fa12b49e8f970a02490691a8c1d9ccfe
2026-12-21T15:52:32.0309607Z [36;1mecho "the scanned image ID is bound to the pushed digest via ${via}"[0m
2026-12-21T15:52:33.2288541Z the scanned image ID is bound to the pushed digest via config-digest
2026-12-21T15:52:43.5155440Z [36;1mecho "a wrong identity was rejected, while the correct identity verified in S9"[0m
2026-12-21T15:52:45.9164935Z a wrong identity was rejected, while the correct identity verified in S9
2026-12-21T15:52:55.4439461Z evidence record written: commit e1d891bb433a, digest sha256:ed5714e119b4..., 138 SBOM packages
```
Evidence record produced by the evidence job (copy committed in docs/december-2026/release-evidence/):
```json
{
  "schema": "devsecops-release-evidence/1",
  "repository": "tanayjdev/k8s-flask-devops-capstone",
  "commit": "e1d891bb433a69aa0c4ad72895a9f668a968b6a7",
  "run_id": "50838717076",
  "run_url": "https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/50838717076",
  "image": {
    "ecr_tag": "e1d891bb433a69aa0c4ad72895a9f668a968b6a7",
    "ecr_digest": "sha256:ed5714e119b4447a84431e6aa3a68336fa12b49e8f970a02490691a8c1d9ccfe",
    "image_id": "sha256:0eccdb0b4e44dbd1809e30526bf5b358c6977a3f6f222baa3408ab102094c94d",
    "manifest_bound_via": "config-digest"
  },
  "sbom": {
    "format": "spdx-json",
    "spdx_version": "SPDX-2.3",
    "sha256": "4d68d190b416193dc4f7cfd4214ac24aef93b941b8c8acd15272585c18d20428",
    "binding_sha256": "c53c1abd92a2663998b3cac7820af926df7e05e61d21dc4ce81dfd49492b1158",
    "package_count": 138,
    "syft_image": "anchore/syft@sha256:e97e20b6e6d1699c60296b66ab337941724f9bd06ac279d893eda89601fc4b2a",
    "syft_version": "1.57.2",
    "recorded_image_id": "sha256:0eccdb0b4e44dbd1809e30526bf5b358c6977a3f6f222baa3408ab102094c94d",
    "matched_on": "imageID",
    "check_result": "RESULT: 18 PASS / 0 FAIL"
  },
  "signature": {
    "signed": true,
    "verified_in_ci": true,
    "transparency_log_index": "4528674058",
    "certificate_identity": "https://github.com/tanayjdev/k8s-flask-devops-capstone/.github/workflows/devsecops-ci.yml@refs/heads/main",
    "issuer": "https://token.actions.githubusercontent.com"
  },
  "chain": [
    "image ID recorded before the Trivy scan",
    "SBOM source identity equals that image ID",
    "publish loaded the same image ID before any AWS call",
    "pushed manifest bound to that image ID before signing",
    "exact digest signed and the signature verified in CI"
  ],
  "generated_at": "2026-12-21T15:52:55Z"
}
```

Binding chain, compared independently on the workstation:
- evidence image ID: sha256:0eccdb0b4e44dbd1809e30526bf5b358c6977a3f6f222baa3408ab102094c94d
- SBOM recorded image ID: sha256:0eccdb0b4e44dbd1809e30526bf5b358c6977a3f6f222baa3408ab102094c94d
- manifest config digest in the registry: sha256:0eccdb0b4e44dbd1809e30526bf5b358c6977a3f6f222baa3408ab102094c94d
- evidence digest equals the ECR API digest: yes
- SBOM checker against that image ID: 18 of 18

Workstation verification of the same digest (Day 20 verifier):
```text
PASS  P7 the certificate's workflow commit equals the ECR tag
PASS  P8 the transparency-log timestamp lies inside the signing run's time window
RESULT: 15 PASS / 0 FAIL
```
ECR review (signature-aware):
```text
INFO  signature artifacts: 2 tagged, 0 untagged (referrer-style: link those with cosign verify)
PASS  every commit that must be signed has a signature artifact
PASS  every pipeline-era tag is a commit on origin/main
PASS  2 commit(s) that must have no image have none
PASS  digest set is the baseline plus exactly two new items: the commit image and its signature artifact
RESULT: 12 PASS / 0 FAIL
```
Digest-set accounting: baseline 9, after the healthy run +2 (commit image and signature artifact), after the vulnerable run unchanged.

Vulnerable-image run through the integrated pipeline: https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/50839627824 (commiteda4beb56f77c76abf9e5625799a27305622073a; the branch was deleted and never merged).
```text
build-scan: failure
evidence: skipped
publish: skipped
sbom: skipped

PASS  V12 throwaway branch deleted on the remote
PASS  V13 back on main, clean tree, no vulnerable pins
RESULT: 14 PASS / 0 FAIL
```

## IAM read actions: re-measured
CloudTrail events for the role sessions of the Day 19 signing run and the Day 22 run (signing, binding and in-CI verification):
```text
allowed action                 run 077472    run 717076
BatchCheckLayerAvailability             0             0
BatchGetImage                           0             0
CompleteLayerUpload                     0             0
GetAuthorizationToken                   0             0
GetDownloadUrlForLayer                  0             0
InitiateLayerUpload                     0             0
PutImage                                0             0
UploadLayerPart                         0             0
OTHER events observed (not in the policy; expected none): none
SANITY push-path events observed in every run: NO
READ actions observed: BatchGetImage=0, GetDownloadUrlForLayer=0
RESULT: measurement unreliable (events missing or delayed); no pruning decision can be made
```
Decision (IAM read actions): DEFERRED
Reason: CloudTrail events were missing or delayed at measurement time (exit 3); both read actions remain until re-measured.

## What this proves
- A healthy commit produces, in one run, an SBOM bound to the scanned image, a signed ECR digest, an in-CI verification of that exact digest under a constrained workflow identity, and one evidence record tying them together.
- The pushed manifest is the scanned image (S6c), and signing refuses otherwise.
- None of the stretch jobs can start unless Trivy passed: a vulnerable image leaves sbom, publish and evidence skipped and ECR unchanged.
- The CI role's read permissions were re-measured against a run that actually verifies.

## What this does not prove
- The SBOM is bound to the digest by an unsigned workflow record, not by a signed attestation.
- Signing is not atomic with the push. If S6c, S8 or S9 fails after S6, an unsigned or unverified image exists in ECR, and deploy-time verification (January) must reject it.
- The in-CI verification shares a job, and therefore a trust boundary, with the signing step: it proves the signature is retrievable and well formed, not that the job itself is trustworthy. The workstation verification is the independent check.
- S9b's wrong identity could in principle fail for an infrastructure reason; it is a control, not a proof (the right identity verified moments earlier).
- One healthy run and one vulnerable run; nothing here tests Sigstore outages.

## Reproduce
1. Merge a commit to main: the pipeline runs end to end.
2. GH_REPO=... scripts/ci-order-proof.sh <run id>
3. Download the release-evidence artifact and run the Day 20 verifier (scripts/verify-cosign-digest.sh) against its digest.
4. scripts/check-signing-stage.py for the static design properties.

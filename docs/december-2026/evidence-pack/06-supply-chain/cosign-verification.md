# Cosign Verification of the Pushed ECR Digest (Day 20)

Status: COMPLETE
Date (UTC): 2026-12-19
Repository: tanayjdev/k8s-flask-devops-capstone
Image under test: tag b4823f57d466b504fcddc94fdb57a05693a2eb6d; digest sha256:434a2a9b83429c7f725c687be95f90bdc3e107b7717a57878d5a3551dbfe3931; signed by run 50480077472
Account ID and registry host: redacted.

## Hypotheses (written before any run)
| ID | Test | Expected |
|----|------|----------|
| P | verify the exact digest with the full identity and workflow constraints | succeeds; certificate commit equals the ECR tag; the three digest sources agree |
| N1-N8 | one constraint at a time changed: ref, workflow file, issuer, repository, ref extension, trigger, commit, workflow name | every one rejected for a verification reason (not a network or permission error) |
| N9 | each pipeline image pushed before signing existed | each rejected: a signature on one digest does not vouch for another digest in the same repository |
| T | verify by tag | informational only; never accepted as evidence |
| E | ECR before and after | digest set identical: verification is read-only |

## Verified artifact and the digest chain
The image under test is the commit-tagged image from the signing run. Its digest was resolved from three independent sources:
| Source | Digest |
|--------|--------|
| ECR API (describe-images by tag) | sha256:434a2a9b83429c7f725c687be95f90bdc3e107b7717a57878d5a3551dbfe3931 |
| registry resolution (buildx imagetools inspect) | sha256:434a2a9b83429c7f725c687be95f90bdc3e107b7717a57878d5a3551dbfe3931 |
| signing workflow (push output, S6 and S6b) | sha256:434a2a9b83429c7f725c687be95f90bdc3e107b7717a57878d5a3551dbfe3931 |

All three are identical. The verification reference is registry/repository@digest; the verifier has no tag mode, and the commit b4823f57d466b504fcddc94fdb57a05693a2eb6d (the ECR tag) is an ancestor of origin/main.

## Tooling and trust root
- Cosign v2.6.6 (the release pinned in tool-pins.md), installed by scripts/install-cosign-local.sh after a release-checksum check.
- Trust root: the Sigstore trust root distributed through TUF, fetched by Cosign at verification time. No public key is used anywhere.
- Registry access: a temporary Docker configuration directory holding a short-lived ECR token, deleted when the script exits.

## Constraints used (all must hold; each is rejected by a named negative case)
| Constraint | Value | Flag |
|------------|-------|------|
| Certificate identity (exact, not a pattern) | https://github.com/tanayjdev/k8s-flask-devops-capstone/.github/workflows/devsecops-ci.yml@refs/heads/main | --certificate-identity |
| OIDC issuer | https://token.actions.githubusercontent.com | --certificate-oidc-issuer |
| Workflow repository | tanayjdev/k8s-flask-devops-capstone | --certificate-github-workflow-repository |
| Workflow ref | refs/heads/main | --certificate-github-workflow-ref |
| Workflow trigger | push | --certificate-github-workflow-trigger |
| Workflow commit | b4823f57d466b504fcddc94fdb57a05693a2eb6d (equal to the ECR tag) | --certificate-github-workflow-sha |
| Workflow name | devsecops-ci | --certificate-github-workflow-name |

## Positive result
Verifier run 2026-12-19T11:25Z, workstation mode, with the negative cases:
```text
--- digest resolution (three independent sources) ---
PASS  D1 ECR has the commit-tagged image with exactly one tag, equal to the commit
PASS  D2 the digest to verify is a sha256 digest
PASS  D3 the registry's own tag resolution equals the digest
PASS  D4 the digest recorded by the signing workflow equals the digest
PASS  D5 the tagged commit is on origin/main
--- tooling ---
PASS  T1 installed cosign equals the pinned release (v2.6.6)
PASS  T2 this cosign supports every constraint flag the verifier uses
--- positive verification of k8s-flask-devops-capstone@sha256:434a2a9b83429c7f725c687be95f90bdc3e107b7717a57878d5a3551dbfe3931 ---
PASS  P1 cosign verify succeeds for the exact digest (identity, issuer, repository, ref, trigger, commit and workflow name constrained)
PASS  P2 verification output is a non-empty JSON array
PASS  P3 the signed payload names exactly this digest
PASS  P4 the signed reference names this repository
PASS  P5 certificate subject and issuer are exactly the expected workflow identity
PASS  P6 certificate extensions: repository, ref, trigger and workflow name
PASS  P7 the certificate's workflow commit equals the ECR tag
PASS  P8 the transparency-log timestamp lies inside the signing run's time window
--- negative cases: each changes ONE constraint and must be rejected for a verification reason ---
PASS  N1 wrong certificate identity (other ref): rejected (exit 12)
PASS  N2 wrong certificate identity (other workflow file): rejected (exit 12)
PASS  N3 wrong OIDC issuer: rejected (exit 12)
PASS  N4 wrong workflow repository (identity still exact): rejected (exit 12)
PASS  N5 wrong workflow ref (identity still exact): rejected (exit 12)
PASS  N6 wrong workflow trigger: rejected (exit 12)
PASS  N7 wrong workflow commit (the parent commit): rejected (exit 12)
PASS  N8 wrong workflow name: rejected (exit 12)
PASS  N9.1 pre-signing image 19aaf82fa7b8 (digest 25d2bf45ecb1) has no valid signature: rejected (exit 10)
PASS  N9.2 pre-signing image cbc5b532cb94 (digest 0dc3dbb6f3d4) has no valid signature: rejected (exit 10)
PASS  N9.3 pre-signing image e51450b0abf9 (digest 981617704b10) has no valid signature: rejected (exit 10)
PASS  N9.4 pre-signing image 5b3244191c3c (digest fc437a88bd35) has no valid signature: rejected (exit 10)
PASS  N9.5 pre-signing image add903768bb6 (digest f21a6cac2d52) has no valid signature: rejected (exit 10)
PASS  N9.6 pre-signing image 65c058573c71 (digest 6f09eab5722e) has no valid signature: rejected (exit 10)
PASS  N9.7 pre-signing image 33886c051d43 (digest 5c26c7fd05db) has no valid signature: rejected (exit 10)
INFO  verify by TAG (informational only, NOT accepted as evidence): exit=0; no warning printed
RESULT: 30 PASS / 0 FAIL
```
What Cosign reported checking (redacted):
```text

Verification for <registry>/k8s-flask-devops-capstone@sha256:434a2a9b83429c7f725c687be95f90bdc3e107b7717a57878d5a3551dbfe3931 --
The following checks were performed on each of these signatures:
  - The cosign claims were validated
  - Existence of the claims in the transparency log was verified offline
  - The code-signing certificate was verified using trusted certificate authority certificates
```
Identity read back from the verified certificate:
```json
{
  "issuer": "https://token.actions.githubusercontent.com",
  "subject": "https://github.com/tanayjdev/k8s-flask-devops-capstone/.github/workflows/devsecops-ci.yml@refs/heads/main",
  "trigger": "push",
  "workflow_name": "devsecops-ci",
  "repository": "tanayjdev/k8s-flask-devops-capstone",
  "ref": "refs/heads/main",
  "commit_sha": "b4823f57d466b504fcddc94fdb57a05693a2eb6d",
  "payload_digest": "sha256:434a2a9b83429c7f725c687be95f90bdc3e107b7717a57878d5a3551dbfe3931",
  "log_index": 4486326996,
  "integrated_time": 1797678680
}
```

## Negative cases (one constraint changed at a time)
| ID | Case | Exit | First error line (redacted) |
|----|------|------|-----------------------------|
| N1 | wrong certificate identity (other ref) | 12 | Error: no matching signatures: none of the expected identities matched what was in the certificate, got subjects [https://github.com/tanayjd |
| N2 | wrong certificate identity (other workflow file) | 12 | Error: no matching signatures: none of the expected identities matched what was in the certificate, got subjects [https://github.com/tanayjd |
| N3 | wrong OIDC issuer | 12 | Error: no matching signatures: none of the expected identities matched what was in the certificate, got subjects [https://github.com/tanayjd |
| N4 | wrong workflow repository (identity still exact) | 12 | Error: no matching signatures: expected GitHub Workflow Repository not found in certificate |
| N5 | wrong workflow ref (identity still exact) | 12 | Error: no matching signatures: expected GitHub Workflow Ref not found in certificate |
| N6 | wrong workflow trigger | 12 | Error: no matching signatures: expected GitHub Workflow Trigger not found in certificate |
| N7 | wrong workflow commit (the parent commit) | 12 | Error: no matching signatures: expected GitHub Workflow SHA not found in certificate |
| N8 | wrong workflow name | 12 | Error: no matching signatures: expected GitHub Workflow Name not found in certificate |
| N9.1 | pre-signing image 19aaf82fa7b8 (digest 25d2bf45ecb1) has no valid signature | 10 | Error: no signatures found |
| N9.2 | pre-signing image cbc5b532cb94 (digest 0dc3dbb6f3d4) has no valid signature | 10 | Error: no signatures found |
| N9.3 | pre-signing image e51450b0abf9 (digest 981617704b10) has no valid signature | 10 | Error: no signatures found |
| N9.4 | pre-signing image 5b3244191c3c (digest fc437a88bd35) has no valid signature | 10 | Error: no signatures found |
| N9.5 | pre-signing image add903768bb6 (digest f21a6cac2d52) has no valid signature | 10 | Error: no signatures found |
| N9.6 | pre-signing image 65c058573c71 (digest 6f09eab5722e) has no valid signature | 10 | Error: no signatures found |
| N9.7 | pre-signing image 33886c051d43 (digest 5c26c7fd05db) has no valid signature | 10 | Error: no signatures found |
| T | verify by tag (informational, not evidence) | 0 | no warning printed |

Rows N1-N8 prove each constraint is enforced. Rows N9.* are the 7 pipeline images pushed before signing existed: each is rejected, so a signature on the signed digest does not vouch for any other digest in the same repository. The T row records that verification by tag is possible but is never accepted as evidence. Immutable ECR tags block overwriting a tag but not deleting an image and re-pushing the tag; a digest cannot be redirected that way.

## Transparency log (independent look)
```text
certificate valid for 600 seconds; log timestamp inside the validity window: True
X509v3 Subject Alternative Name: critical
    URI:https://github.com/tanayjdev/k8s-flask-devops-capstone/.github/workflows/devsecops-ci.yml@refs/heads/main
```
The certificate lived for 600 seconds (10 minutes) and has expired; the log timestamp shows the signature was made inside its validity window, which is why verification still succeeds.

## Fields the verifier could not read (none means every independent check ran)
none (all checks P1-P8 ran and passed).

## Read-only proof
ECR digest set before and after the whole day: identical (nothing was pushed, tagged or deleted).

## Decisions
| Question | Decision |
|----------|----------|
| Where does verification run? | workstation today; in CI on Day 22 inside publish, after signing, using this script in CI mode (DIGEST, REG_URI, SKIP_LOGIN) so no ECR listing permission is needed; no separate job, so id-token stays in exactly one job |
| IAM read actions added on Day 19 | keep ecr:BatchGetImage and ecr:GetDownloadUrlForLayer; re-measure with CloudTrail after the Day 22 CI verification step; CloudTrail observation of the signing session: see below |
| Handling of unsigned images | the 7 pre-signing images stay in ECR and must never be deployed; January's Argo CD admission policy must require this same identity so they are rejected |
```text
no events returned in 36h lookup window
```

## What this proves
- The exact digest the pipeline pushed carries a valid signature from this repository's devsecops-ci workflow on main, for that commit, from a push, signed with an ephemeral certificate.
- Seven independent constraints are enforced and each fails closed in its own negative case.
- Signatures are per digest: 7 older images in the same repository fail verification.
- No long-lived signing key is involved (Day 19 static checks; the verifier uses no key).

## What this does not prove
- That the image contents are safe, or that they were built from the commit's source; that needs build provenance attestations, which are out of scope for December.
- Anything about images that were never signed and never verified in CI (until Day 22 adds the CI verification step).
- Resistance to compromise of GitHub, of Sigstore, or of code running inside the publish job (everything in that job is trusted to sign).
- Behavior when Sigstore services are down: verification fails closed, signing fails after the push (see cosign-signing-stage.md).
- The optional Rekor cross-check depends on the log entry's format (see above).

## Reproduce
1. scripts/install-cosign-local.sh
2. GH_REPO=... ECR_REPO=... COMMIT_SHA=<tagged commit> RUN_NEGATIVES=yes scripts/verify-cosign-digest.sh
3. For one-off manual verification: cosign verify with the seven flags above against registry/repo@digest (never a tag).

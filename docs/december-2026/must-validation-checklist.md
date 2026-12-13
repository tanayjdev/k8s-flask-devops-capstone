# Must-Track Final Validation (Day 17)

Status: IN PROGRESS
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

# End-to-End Pipeline Regression (Day 23)

Status: IN PROGRESS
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

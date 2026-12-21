# Stretch Integration: SBOM, Signing, In-CI Verification and Evidence (Day 22)

Status: IN PROGRESS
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

# December Exit Gate

Status values: PENDING (now) -> PASS | PARTIAL | BLOCKED (Day 27).
A PASS requires an evidence-index ID. No evidence, no PASS.

## Must
| Gate | Status | Evidence |
|------|--------|----------|
| Actions pinned to verified 40-char SHAs | PENDING | |
| Local Docker build uses python:3.x-slim | PENDING | |
| Trivy fails closed on CRITICAL,HIGH before AWS/ECR | PENDING | |
| AWS OIDC restricted by sub and aud; no static AWS keys | PENDING | |
| ECR push uses immutable github.sha tag, only after scan passes | PENDING | |
| OIDC mismatch test diagnosed, fixed, documented | PENDING | |
| Vulnerable-image test fails at Trivy and proves no ECR push | PENDING | |
| Vault in local kind with Kubernetes Auth retrieves runtime secret without logging it | PENDING | |
| Four OSS sessions completed; one good-first-issue shortlisted | PENDING | |

## Stretch
| Gate | Status | Evidence |
|------|--------|----------|
| Syft SBOM generated | PENDING | |
| Cosign keyless signing completed | PENDING | |
| cosign verify succeeded against exact pushed ECR digest | PENDING | |

## Portfolio
| Gate | Status | Evidence |
|------|--------|----------|
| Sanitized evidence pack | PENDING | |
| Final secrets/README.md + CI architecture docs | PENDING | |
| Dev.to write-up + LinkedIn post | PENDING | |

## January Argo CD prerequisites and remaining gaps
(filled on Day 27)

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

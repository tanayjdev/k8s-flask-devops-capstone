# SBOM Generation (Day 18)

Status: COMPLETE
Date (UTC): 2026-12-19
Repository: tanayjdev/k8s-flask-devops-capstone
Image described: built and scanned by CI for commit 33886c051d43b17e5bbf3d05dceb68a2817a5186; pushed to ECR with that commit as its only tag.
Account ID: <AWS_ACCOUNT_ID redacted>

## Format decision
| Option | Notes |
|--------|-------|
| SPDX JSON (chosen) | SPDX-2.3. A tool-neutral standard with packages, licenses and relationships; broadly accepted for compliance and supply-chain review. |
| CycloneDX JSON | Equally valid; stronger for vulnerability exchange. Not generated here. |
Decision: SPDX JSON as the published SBOM. Syft's native JSON is generated in the same run for identity binding only; it embeds the image configuration (environment, labels, build history), so it is deleted on the runner and never published or committed.

## Tooling (pinned)
| Item | Value |
|------|-------|
| Syft container | anchore/syft@sha256:e97e20b6e6d1699c60296b66ab337941724f9bd06ac279d893eda89601fc4b2a (release v1.57.2; reported version1.57.2) |
| Pin record | docs/december-2026/tool-pins.md, verified by scripts/resolve-image-pin.sh and a browser check |
| Run mode | docker run --network none --read-only, tmpfs /tmp, --cap-drop ALL, no-new-privileges, non-root uid, input mounted read-only |
| Source | the docker-archive tarball saved by build-scan after Trivy passed (the exact scanned image) |

## Where it runs
A separate job, sbom, with needs: build-scan, permissions contents: read, no id-token, no AWS. The publish job does not depend on it, so a stretch failure cannot block the Must path. A failing sbom job turns the run red but cannot undo or prevent a push; that visibility is intentional.

## Evidence that the SBOM corresponds to the tested image
1. Identity binding: the image identity Syft read from the tarball (matched on imageID) equals the image ID recorded before the scan:sha256:88f70b7bffc193f120a9ea8899f394e9c7446c200393da42f1d97fcbd1c67fb7.
2. Independent cross-check: the CI image was loaded locally and every package reported by pip and dpkg inside it appears in the SBOM.
3. Integrity: SHA256SUMS covers the published files; the checker verifies it.

Checker result on the CI artifact (scripts/sbom-check.sh with the recorded ID and the loaded CI image):
```text
--- artifact ---
PASS  artifact contains exactly sbom.spdx.json, sbom-binding.json and SHA256SUMS
PASS  SHA256SUMS verifies
--- SPDX structure ---
PASS  SPDX file parses as JSON
PASS  spdxVersion is SPDX-x.y
PASS  dataLicense is CC0-1.0
PASS  document SPDXID is SPDXRef-DOCUMENT
PASS  created by a Syft tool entry
PASS  packages are present
PASS  relationships are present
PASS  every package has an SPDXID and a name
PASS  package SPDXIDs are unique
PASS  relationships reference known elements only
PASS  contains Python (pypi) packages
PASS  contains OS (deb) packages
--- binding to the scanned image ---
PASS  binding file has the required keys
PASS  binding: recorded image ID equals the ID file
PASS  binding: SBOM source identity matched the ID
PASS  binding: package_count equals the SPDX packages
--- independent cross-check against the image (flask-capstone:33886c051d43b17e5bbf3d05dceb68a2817a5186) ---
PASS  every pip-listed package appears in the SBOM (23 packages)
PASS  every dpkg package appears in the SBOM (87 packages)
RESULT: 20 PASS / 0 FAIL
```

## Artifact
- Name: sbom-33886c051d43b17e5bbf3d05dceb68a2817a5186 (retention 30 days), from run https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/50479078260
- Files: sbom.spdx.json, sbom-binding.json, SHA256SUMS
- Packages described: 138
- Copy kept in the repository: docs/december-2026/sbom/ (the checksum file matches the files there)

## Negative tests (the checks can fail)
| Test | Result |
|------|--------|
| N1: valid SBOM checked against a different recorded image ID | check fails (binding), exit 1 |
| N2: SBOM with packages removed and the checksum file untouched | check fails (checksum and structure), exit 1 |
| N3: Syft referenced by tag instead of digest | generator refuses, exit 1 |
| N4: SBOM of a different image bound to this image's ID | generator refuses with both IDs shown, exit 1 |

## Limits (what this does not prove)
- The SBOM is bound to the image identity inside the tarball, not yet to the ECR manifest digest; Day 20 resolves the pushed digest and Day 22 binds them.
- The SBOM is unsigned until Cosign signing (Day 19).
- Syft reports what its catalogers can find in package metadata. Vendored code, binaries copied in without metadata, and bundled native libraries inside wheels may be missing or unversioned. It is an inventory, not a guarantee of completeness.
- License fields are often NOASSERTION. An SBOM is not a vulnerability report; Trivy is the vulnerability gate.
- The Syft image digest was verified by agreement between two registries and a release check; authenticity of the image signature: checked with Cosign on Day 19: NOT-FOUND (Detail: Error: no signatures found).

## Reproduce
1. docker build, docker save to a tarball, and record docker image inspect --format {{.Id}}.
2. SYFT_IMAGE=anchore/syft@<pinned digest> scripts/sbom-generate.sh <tarball> <id file> <out dir>
3. scripts/sbom-check.sh <out dir> <id file> <local image tag>

## Update (Day 22)
The limit that the SBOM was bound to the image identity in the tarball and not to the ECR digest is closed for CI runs: the publish job proves the pushed manifest corresponds to the scanned image ID (S6c) and the evidence job checks the SBOM against that same ID and records both with the digest and the verified signature. The record is an unsigned workflow artifact. See ci-stretch-integration.md.

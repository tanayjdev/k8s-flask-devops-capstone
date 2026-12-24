# Evidence Pack Build Record (Day 24)

Status: COMPLETE
Date (UTC): 2026-12-24
Pack: docs/december-2026/evidence-pack/ (62 files)
Built from commit: 5cf7d138d5ef3ecb3d47e375fbed86beb12717d1
Reviewed by: tanayjdev

## How it was built
- Sources are committed files only; scripts/build-evidence-pack.py reads git blobs at the commit above and writes the pack. The mapping is scripts/evidence-pack.map; accepted findings are scripts/evidence-pack.allow.
- Two modes: sanitize (redact, count) and verbatim (checksummed artifacts: any finding fails the build).
- Credentials and the live lab secret are never redacted: finding one stops the build.
- Raw screenshots stay outside the repository; the builder strips non-rendering PNG chunks and bounds size (ALLOW_NO_OCR=yes recorded).

## Redactions applied
Totals: {}
Per-file counts and policy: evidence-pack/SANITIZATION.md.

## Verification results
Tier A, offline (pack's own tools/verify-pack.py):
```text
PASS  A1  manifest: every file listed once, none missing, extra or changed
PASS  A2  PACK.json is well formed and agrees with the manifest
PASS  A3  layout: every expected file and folder exists
PASS  A4  no credential, key, VCS, log or tarball file names
PASS  A5  no credential shape, account ID, registry host, email, IP or local path
PASS  A6  no unfinished document (no placeholders, none IN PROGRESS)
PASS  A7  every repository path mentioned in the documents exists in repo-tree.txt
PASS  A8  screenshots: valid PNGs, no metadata, bounded size
PASS  A9  screenshots: each is described and marked as checked
PASS  A10 headline evidence record: well formed, signed and verified, checksum ok
PASS  A11 headline SBOM: checksums, counts, hashes and image IDs agree with the record
PASS  A12 earlier SBOM and evidence folders verify
PASS  A13 headline digest, commit and run id agree across the documents
PASS  A14 manual review is attested (README and PACK.json agree)
PASS  A15 README and REPRODUCE.md carry the headline identifiers and the verifier
RESULT: 15 PASS / 0 FAIL / 0 SKIP
```
First build, review still pending:
```text
FAIL  A14 manual review is attested (README and PACK.json agree) [README says the manual review is not completed]
RESULT: 14 PASS / 1 FAIL / 0 SKIP
```
Tier B, public GitHub and Rekor:
```text
PASS  A1  manifest: every file listed once, none missing, extra or changed
PASS  A2  PACK.json is well formed and agrees with the manifest
PASS  A3  layout: every expected file and folder exists
PASS  A4  no credential, key, VCS, log or tarball file names
PASS  A5  no credential shape, account ID, registry host, email, IP or local path
PASS  A6  no unfinished document (no placeholders, none IN PROGRESS)
PASS  A7  every repository path mentioned in the documents exists in repo-tree.txt
PASS  A8  screenshots: valid PNGs, no metadata, bounded size
PASS  A9  screenshots: each is described and marked as checked
PASS  A10 headline evidence record: well formed, signed and verified, checksum ok
PASS  A11 headline SBOM: checksums, counts, hashes and image IDs agree with the record
PASS  A12 earlier SBOM and evidence folders verify
PASS  A13 headline digest, commit and run id agree across the documents
PASS  A14 manual review is attested (README and PACK.json agree)
PASS  A15 README and REPRODUCE.md carry the headline identifiers and the verifier
PASS  B1  GitHub: the headline run succeeded for the recorded commit on main
PASS  B2  GitHub: build-scan, sbom, publish and evidence all succeeded
PASS  B3  GitHub: the commit is on main
SKIP  B4  Rekor: the entry's certificate carries the workflow identity and was logged during the run [HTTP 406]
RESULT: 18 PASS / 0 FAIL / 1 SKIP
```
Determinism check:
```text
build: commit 5cf7d138d5ef, date 2026-12-24, review tanayjdev
files: 62 (43 mapped rows, 3 screenshots)
replacements: none
INFO sources changed since the build commit: none
CHECK: IDENTICAL: the committed pack is exactly what the build commit produces
```

## Manual review
- Screenshots viewed at full size before build; zero browser chrome or private info.
- Findings: redacted literal registry-host example in ci-design.md line 76.

# Verified Tool Image Pins

Policy: container images that CI runs are referenced by sha256 digest, never by tag. Actions are pinned separately in action-pins.md.

| Image | Release | Pinned digest | Published | Release source | Browser check |
|-------|---------|---------------|-----------|----------------|---------------|
| anchore/syft | v1.57.2 | `sha256:e97e20b6e6d1699c60296b66ab337941724f9bd06ac279d893eda89601fc4b2a` | 2026-11-16 | https://github.com/anchore/syft/releases/tag/v1.57.2 | YES 2026-12-19 |

Pinned reference: anchore/syft@sha256:e97e20b6e6d1699c60296b66ab337941724f9bd06ac279d893eda89601fc4b2a

Verification (scripts/resolve-image-pin.sh, 2026-12-19): release stable and at least 14 days old; digest read from docker.io and ghcr.io and identical; image pulled by digest and its reported version equals the tag.

Limits: agreement between two registries shows consistency, not authenticity. Day 19 Cosign check result: NOT-FOUND (Detail: Error: no signatures found).

## Cosign release (installed in CI by the pinned installer action; used locally from a checksum-verified download)
Cosign release: v2.6.6
Verified on (UTC): 2026-12-19: stable release at least 14 days old; Security tab and release notes checked; installer pinned in action-pins.md.
Browser check: YES 2026-12-19
How the installer obtains and checks the binary (from its source at the pinned commit): downloads the requested cosign-release binary from sigstore/cosign GitHub Releases and verifies its SHA-256 checksum against the release checksums file before installing it on PATH.

Syft image signature (Day 19): NOT-FOUND
Detail: Error: no signatures found

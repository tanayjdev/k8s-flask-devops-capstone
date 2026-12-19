# Verified Tool Image Pins

Policy: container images that CI runs are referenced by sha256 digest, never by tag. Actions are pinned separately in action-pins.md.

| Image | Release | Pinned digest | Published | Release source | Browser check |
|-------|---------|---------------|-----------|----------------|---------------|
| anchore/syft | v1.57.2 | `sha256:e97e20b6e6d1699c60296b66ab337941724f9bd06ac279d893eda89601fc4b2a` | 2026-11-16 | https://github.com/anchore/syft/releases/tag/v1.57.2 | YES 2026-12-19 |

Pinned reference: anchore/syft@sha256:e97e20b6e6d1699c60296b66ab337941724f9bd06ac279d893eda89601fc4b2a

Verification (scripts/resolve-image-pin.sh, 2026-12-19): release stable and at least 14 days old; digest read from docker.io and ghcr.io and identical; image pulled by digest and its reported version equals the tag.

Limits: agreement between two registries shows consistency, not authenticity. Image signature not verified yet; follow-up on Day 19 with Cosign.

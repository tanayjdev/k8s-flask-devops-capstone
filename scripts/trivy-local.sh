#!/usr/bin/env bash
# Usage: TRIVY_CLI_TAG=vX.Y.Z scripts/trivy-local.sh IMAGE
# Scans a LOCAL image tarball with the same policy as CI: CRITICAL,HIGH, ignore-unfixed, exit-code 1.
# Uses docker save + --input so the Docker socket is never mounted into the scanner.
set -euo pipefail
img=${1:?usage: $0 IMAGE}
tag=${TRIVY_CLI_TAG:?set TRIVY_CLI_TAG to a verified Trivy release}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
docker save "$img" --output "$work/image.tar"
[ -f .trivyignore ] && cp .trivyignore "$work/.trivyignore"
docker run --rm \
  -v "$work":/work:ro \
  -v trivy-cache:/root/.cache/ \
  "aquasec/trivy:${tag#v}" image \
  --input /work/image.tar \
  --ignorefile /work/.trivyignore \
  --severity CRITICAL,HIGH \
  --ignore-unfixed \
  --exit-code 1 \
  --no-progress

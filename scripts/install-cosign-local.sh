#!/usr/bin/env bash
# Usage: scripts/install-cosign-local.sh [INSTALL_DIR]     (repo root; needs gh and sha256sum)
# Installs the Cosign release recorded in docs/december-2026/tool-pins.md after verifying the release checksum.
set -euo pipefail
unset GITHUB_TOKEN
dir=${1:-/tmp/dec-d19-bin}
tag=$(grep -m1 -E '^Cosign release: ' docs/december-2026/tool-pins.md | sed 's/^Cosign release: //')
[[ "$tag" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "FAIL: no valid Cosign release in tool-pins.md"; exit 1; }
case "$(uname -s)-$(uname -m)" in
  Linux-x86_64) plat=linux-amd64 ;; Linux-aarch64|Linux-arm64) plat=linux-arm64 ;;
  Darwin-arm64) plat=darwin-arm64 ;; Darwin-x86_64) plat=darwin-amd64 ;;
  *) echo "FAIL: unsupported platform"; exit 1 ;;
esac
asset=cosign-$plat
ck=$(gh release view "$tag" -R sigstore/cosign --json assets \
     --jq '[.assets[].name | select(test("checksum")) | select(test("\\.(sig|pem|sbom)$") | not)][0]')
[ -n "$ck" ] && [ "$ck" != null ] || { echo "FAIL: checksum asset not found on the release"; exit 1; }
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
gh release download "$tag" -R sigstore/cosign -p "$asset" -p "$ck" -D "$work"
( cd "$work" && grep -E "[ *]${asset}\$" "$ck" | sha256sum -c - )
mkdir -p "$dir"; install -m 0755 "$work/$asset" "$dir/cosign"
got=$("$dir/cosign" version 2>&1 | awk '/^GitVersion:/ {print $2; exit}')
[ "$got" = "$tag" ] || { echo "FAIL: installed $got, expected $tag"; exit 1; }
echo "cosign $got installed in $dir"

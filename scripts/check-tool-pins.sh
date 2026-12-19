#!/usr/bin/env bash
set -euo pipefail
W=.github/workflows/devsecops-ci.yml; P=docs/december-2026/tool-pins.md
rc=0
want=$(grep -m1 '^Pinned reference: ' "$P" | sed 's/^Pinned reference: //')
got=$(grep -m1 -E '^[[:space:]]+SYFT_IMAGE:' "$W" | sed -E 's/^[[:space:]]+SYFT_IMAGE:[[:space:]]*//; s/[[:space:]]+#.*$//')
[[ "$want" =~ ^anchore/syft@sha256:[0-9a-f]{64}$ ]] || { echo "FAIL tool-pins.md has no valid Syft pinned reference"; rc=1; }
[ "$got" = "$want" ] || { echo "FAIL workflow SYFT_IMAGE ('$got') differs from tool-pins.md ('$want')"; rc=1; }
cwant=$(grep -m1 -E '^Cosign release: ' "$P" | sed 's/^Cosign release: //' || true)
cgot=$(grep -m1 -E '^[[:space:]]+COSIGN_VERSION:' "$W" | sed -E 's/^[[:space:]]+COSIGN_VERSION:[[:space:]]*//; s/[[:space:]]+#.*$//' || true)
[[ "$cwant" =~ ^v[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "FAIL tool-pins.md has no valid Cosign release line"; rc=1; }
[ "$cgot" = "$cwant" ] || { echo "FAIL workflow COSIGN_VERSION ('$cgot') differs from tool-pins.md ('$cwant')"; rc=1; }
! grep -q PENDING "$P" || { echo "FAIL tool-pins.md has an unfinished browser check"; rc=1; }
! grep -q '<FILL' "$P" || { echo "FAIL tool-pins.md has an unfilled line"; rc=1; }
[ "$rc" -eq 0 ] && echo "OK: workflow tool pins (Syft digest, Cosign release) match the verified records"
exit "$rc"

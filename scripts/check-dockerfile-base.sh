#!/usr/bin/env bash
# Usage: scripts/check-dockerfile-base.sh [Dockerfile]
# Every FROM line must be python:3.<minor>[.<patch>]-slim (optional stage alias, optional @sha256 digest).
set -euo pipefail
df=${1:-Dockerfile}
[ -f "$df" ] || { echo "FAIL: $df not found"; exit 1; }
rc=0
while IFS= read -r line; do
  if grep -Eiq '^FROM[[:space:]]+(--platform=[^[:space:]]+[[:space:]]+)?python:3\.[0-9]+(\.[0-9]+)?-slim(@sha256:[0-9a-f]{64})?([[:space:]]+AS[[:space:]]+[A-Za-z0-9_-]+)?[[:space:]]*$' <<<"$line"; then
    echo "PASS  $line"
  else
    echo "FAIL  $line"; rc=1
  fi
done < <(grep -Ei '^FROM[[:space:]]' "$df")
[ "$rc" -eq 0 ] && echo "OK: all FROM lines are python:3.x-slim"
exit "$rc"

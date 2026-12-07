#!/usr/bin/env bash
# Fails if any workflow action is not pinned to a 40-char SHA recorded in action-pins.md.
set -euo pipefail
shopt -s nullglob

pins=docs/december-2026/action-pins.md
rc=0

for f in .github/workflows/*.yml .github/workflows/*.yaml; do
  while IFS= read -r hit; do
    ln=${hit%%:*}
    content=${hit#*:}
    spec=$(sed -E 's/^[[:space:]]*(-[[:space:]]+)?uses:[[:space:]]*//; s/[[:space:]]+#.*$//; s/["'\'']//g' <<<"$content")
    case "$spec" in ./*) continue ;; esac
    if [[ "$spec" =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+@[0-9a-f]{40}$ ]]; then
      sha=${spec##*@}
      if ! grep -q "$sha" "$pins"; then
        echo "FAIL $f:$ln pinned SHA not recorded in action-pins.md: $spec"; rc=1
      fi
    else
      echo "FAIL $f:$ln not a verified 40-char SHA pin: $spec"; rc=1
    fi
  done < <(grep -nE '^[[:space:]]*(-[[:space:]]+)?uses:' "$f" || true)
done

[ "$rc" -eq 0 ] && echo "OK: all uses: lines are SHA-pinned and recorded"
exit "$rc"

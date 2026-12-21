#!/usr/bin/env bash
set -uo pipefail
D=docs/december-2026
for n in 1 2 3 4; do
  f=$D/oss-week-$n.md
  [ -s "$f" ] || { echo "| $n | MISSING | | | |"; continue; }
  date=$(grep -m1 '^Date (UTC):' "$f" | sed 's/^Date (UTC): *//')
  theme=$(grep -m1 '^Theme:' "$f" | sed 's/^Theme: *//')
  proj=$(grep -m1 -E '^- Name and URL:' "$f" | sed 's/^- Name and URL: *//')
  cand=$(grep -m1 -oE 'https://github.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/issues/[0-9]+' "$f" || true)
  echo "| $n | ${date:-?} | ${theme:-?} | ${proj:-?} | ${cand:-none} |"
done

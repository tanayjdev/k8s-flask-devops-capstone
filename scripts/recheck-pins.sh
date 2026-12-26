#!/usr/bin/env bash
set -uo pipefail
P=docs/december-2026/action-pins.md
npass=0; nfail=0; n=0
while IFS= read -r line; do
  repo=$(awk -F'|' '{gsub(/ /,"",$2); print $2}' <<<"$line")
  sha=$(awk -F'|' '{gsub(/[ `]/,"",$3); print $3}' <<<"$line")
  tag=$(awk -F'|' '{gsub(/ /,"",$4); print $4}' <<<"$line")
  n=$((n+1))
  type=$(gh api "repos/$repo/git/ref/tags/$tag" --jq .object.type 2>/dev/null) || { echo "FAIL  $repo $tag: the tag no longer exists upstream"; nfail=$((nfail+1)); continue; }
  obj=$(gh api "repos/$repo/git/ref/tags/$tag" --jq .object.sha)
  while [ "$type" = tag ]; do t2=$(gh api "repos/$repo/git/tags/$obj" --jq '.object.type + " " + .object.sha'); type=${t2% *}; obj=${t2#* }; done
  if [ "$type" = commit ] && [ "$obj" = "$sha" ]; then echo "PASS  $repo $tag -> ${sha:0:12} (unchanged)"; npass=$((npass+1))
  else echo "FAIL  $repo $tag now resolves to ${obj:0:12}; recorded ${sha:0:12}"; nfail=$((nfail+1)); fi
done < <(grep -E '^\| [A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+ \| `[0-9a-f]{40}` \|' "$P")
[ "$n" -ge 7 ] || { echo "FAIL  only $n pins found (expected at least 7)"; nfail=$((nfail+1)); }
echo "RESULT: ${npass} PASS / ${nfail} FAIL"
[ "$nfail" -eq 0 ]

#!/usr/bin/env bash
set -uo pipefail
TAG=${1:-december-2026-final}; D=docs/december-2026
npass=0; nfail=0
ok()  { echo "PASS  $1"; npass=$((npass+1)); }
bad() { echo "FAIL  $1"; nfail=$((nfail+1)); }
chk() { local n=$1; shift; if "$@" >/dev/null 2>&1; then ok "$n"; else bad "$n"; fi; }
git fetch -q origin --tags 2>/dev/null
chk "T1 the tag exists on the remote" bash -c '[ -n "$(git ls-remote --tags origin "refs/tags/$1")" ]' _ "$TAG"
chk "T2 the tag is annotated" bash -c '[ "$(git cat-file -t "refs/tags/$1")" = tag ]' _ "$TAG"
TC=$(git rev-parse "$TAG^{commit}" 2>/dev/null)
chk "T3 the remote tag peels to the same commit as the local tag" bash -c '[ -n "$2" ] && [ "$(git ls-remote origin "refs/tags/$1*" | awk "/\^\{\}\$/ {print \$1}")" = "$2" ]' _ "$TAG" "$TC"
chk "T4 the tagged commit is on origin/main" git merge-base --is-ancestor "${TC:-HEAD}" origin/main
ADD=$(git log --diff-filter=A --format=%H -- "$D/december-exit-gate.md" | tail -1)
chk "T5 the tagged commit is the commit that adds december-exit-gate.md" bash -c '[ -n "$1" ] && [ "$1" = "$2" ]' _ "$ADD" "$TC"
EV=$(git show "$TC:$D/exit-gate-results.json" 2>/dev/null | jq -r .evaluated_commit 2>/dev/null)
chk "T6 the evaluated commit is an ancestor of the tag" bash -c '[[ "$1" =~ ^[0-9a-f]{40}$ ]] && git merge-base --is-ancestor "$1" "$2"' _ "$EV" "$TC"
extra=$(git diff --name-only "$EV" "$TC" 2>/dev/null | grep -vxF -e "$D/december-exit-gate.md" -e "$D/exit-gate.md" -e "$D/exit-gate-results.json" -e "$D/exit-gate-notes.md" -e "$D/exit-gate-overrides.tsv" -e "$D/evidence-index.md" -e "$D/execution-log.md")
chk "T7 the tag differs from the evaluated commit only in the exit-gate documents${extra:+ (also: $(echo $extra | cut -c1-80))}" [ -z "$extra" ]
chk "T8 the tag message names the evaluated commit" bash -c 'git tag -n99 "$1" | grep -q "$2"' _ "$TAG" "$EV"
chk "T9 the tagged results record 15 gates" bash -c '[ "$(git show "$1:$2/exit-gate-results.json" | jq ".gates|length")" = 15 ]' _ "$TC" "$D"
echo "RESULT: ${npass} PASS / ${nfail} FAIL"
[ "$nfail" -eq 0 ]

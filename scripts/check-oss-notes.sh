#!/usr/bin/env bash
set -uo pipefail
unset GITHUB_TOKEN
D=docs/december-2026; S=$D/good-first-issue-shortlist.md
npass=0; nfail=0
ok()  { echo "PASS  $1"; npass=$((npass+1)); }
bad() { echo "FAIL  $1"; nfail=$((nfail+1)); }
chk() { if eval "$2" >/dev/null 2>&1; then ok "$1"; else bad "$1"; fi; }

dates=""
for n in 1 2 3 4; do
  f=$D/oss-week-$n.md
  chk "session $n: note exists and is dated" "[ -s $f ] && grep -Eq '^Date \\(UTC\\): 20[0-9]{2}-[0-9]{2}-[0-9]{2}' $f"
  chk "session $n: Project, Technical insight, Potential contribution sections" "grep -q '^## Project' $f && grep -q '^## Technical insight' $f && grep -q '^## Potential contribution' $f"
  chk "session $n: no placeholders, has GitHub links" "! grep -q '<FILL' $f && [ \"\$(grep -oE 'https://github.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+' $f | wc -l)\" -ge 1 ]"
  dates="$dates $(grep -m1 '^Date (UTC):' $f 2>/dev/null | sed 's/^Date (UTC): *//')"
done
chk "the four dates are in order (not decreasing)" "[ \"\$(echo $dates | wc -w)\" = 4 ] && echo $dates | tr ' ' '\\n' | sort -c"

prim=$(awk '/^## Primary/{p=1;next} /^## /{p=0} p' "$S")
chk "shortlist: exactly one primary issue URL" '[ "$(grep -cE "^- Issue URL: https://github.com/[^/]+/[^/]+/issues/[0-9]+$" <<<"$prim")" = 1 ]'
URL=$(grep -m1 -E '^- Issue URL: https://github.com/' <<<"$prim" | sed 's/^- Issue URL: //')
chk "shortlist: a decision is recorded (exactly one valid line)" '[ "$(grep -cE "^Decision: (CONTINUE|SWITCHED-TO-BACKUP|REPLACED)$" '"$S"')" = 1 ]'
chk "shortlist: re-check log has at least two rows" '[ "$(grep -cE "^\| 20[0-9]{2}-[0-9]{2}-[0-9]{2} \|" '"$S"')" -ge 2 ]'
chk "shortlist: no placeholders" "! grep -q '<FILL' $S"
if [[ "$URL" =~ ^https://github.com/([^/]+/[^/]+)/issues/([0-9]+)$ ]]; then
  slug=${BASH_REMATCH[1]}; num=${BASH_REMATCH[2]}
  chk "LIVE: the shortlisted issue passes vetting (0 FAIL)" "out=\$(scripts/vet-issue.sh $slug $num); grep -q ' / 0 FAIL' <<<\"\$out\""
  chk "LIVE: open, unassigned, not a pull request" "[ \"\$(gh api repos/$slug/issues/$num --jq '[.state, (.assignees|length), has(\"pull_request\")]|@csv')\" = '\"open\",0,false' ]"
  me=$(gh api user --jq .login 2>/dev/null)
  chk "no comment by me on the issue (not claimed)" "[ -n '$me' ] && [ \"\$(gh api --paginate repos/$slug/issues/$num/comments --jq '[.[]|select(.user.login==\"$me\")]|length' | jq -s 'add // 0')\" = 0 ]"
else bad "shortlist: primary URL is not well-formed"; fi
chk "summary: four session rows and no placeholders" "[ \"\$(grep -cE '^\\| [1-4] \\| 20' $D/oss-notes-summary.md)\" = 4 ] && ! grep -q '<FILL' $D/oss-notes-summary.md"
echo "RESULT: ${npass} PASS / ${nfail} FAIL"
[ "$nfail" -eq 0 ]

#!/usr/bin/env bash
unset GITHUB_TOKEN
# Usage: scripts/vet-issue.sh OWNER/REPO NUMBER
# Read-only vetting of a candidate issue with the gh CLI and jq. FAIL = disqualifying, WARN = read it manually.
# Prints a SNAPSHOT line suitable for the shortlist document. Exit code 1 if any FAIL.
set -uo pipefail
r=${1:?usage: $0 OWNER/REPO NUMBER}; n=${2:?usage: $0 OWNER/REPO NUMBER}
npass=0; nwarn=0; nfail=0
pass() { echo "PASS  $1"; npass=$((npass+1)); }
warn() { echo "WARN  $1"; nwarn=$((nwarn+1)); }
fail() { echo "FAIL  $1"; nfail=$((nfail+1)); }
age_days() { python3 -c 'import sys,datetime as d; t=d.datetime.fromisoformat(sys.argv[1].replace("Z","+00:00")); print((d.datetime.now(d.timezone.utc)-t).days)' "$1"; }

issue=$(gh api "repos/$r/issues/$n" 2>/dev/null) || { echo "FAIL  issue $r#$n not found or not readable"; exit 1; }
repo=$(gh api "repos/$r" 2>/dev/null)            || { echo "FAIL  repository $r not readable"; exit 1; }
ji() { jq -r "$1" <<<"$issue"; }
jr() { jq -r "$1" <<<"$repo"; }
comments=$(gh api --paginate "repos/$r/issues/$n/comments" 2>/dev/null | jq -s 'add // []')
timeline=$(gh api --paginate -H "Accept: application/vnd.github+json" "repos/$r/issues/$n/timeline" 2>/dev/null | jq -s 'add // []')

echo "== $r#$n: $(ji .title)"
echo "   $(ji .html_url)"

echo "--- hard requirements ---"
[ "$(ji 'has("pull_request")')" = false ] && pass "is an issue, not a pull request" || fail "this is a pull request"
[ "$(ji .state)" = open ]                 && pass "state is open"                    || fail "state is $(ji .state)"
[ "$(ji .locked)" = false ]               && pass "not locked"                       || fail "locked"
assignees=$(ji '[.assignees[].login]|join(",")')
[ -z "$assignees" ]                       && pass "no assignee"                      || fail "assigned to: $assignees"
linked=$(jq -r '[.[]|select(.event=="cross-referenced" and (.source.issue.pull_request!=null) and .source.issue.state=="open")|.source.issue.number]|unique|map("#"+tostring)|join(" ")' <<<"$timeline")
[ -z "$linked" ]                          && pass "no open pull request references it" || fail "open PR(s) reference it: $linked"
[ "$(jr .archived)" = false ]             && pass "repository not archived"          || fail "repository archived"

echo "--- activity (WARN means judge it yourself) ---"
upd_age=$(age_days "$(ji .updated_at)")
[ "$upd_age" -le 180 ] && pass "issue updated ${upd_age} days ago" || warn "issue idle for ${upd_age} days"
push_age=$(age_days "$(jr .pushed_at)")
[ "$push_age" -le 60 ] && pass "repository pushed ${push_age} days ago" || warn "repository last push ${push_age} days ago"
contrib=$(gh api "repos/$r/community/profile" --jq '.files.contributing.html_url // empty' 2>/dev/null)
[ -n "$contrib" ] && pass "contribution guide: $contrib" || warn "no CONTRIBUTING file detected (check the README)"

maint='["OWNER","MEMBER","COLLABORATOR"]'
mcount=$(jq --argjson m "$maint" '[.[]|select(.author_association as $a|$m|index($a))]|length' <<<"$comments")
author_assoc=$(ji .author_association)
if [ "$mcount" -gt 0 ] || [[ "$author_assoc" =~ ^(OWNER|MEMBER|COLLABORATOR)$ ]]; then
  last=$(jq -r --argjson m "$maint" '[.[]|select(.author_association as $a|$m|index($a))]|last|.created_at // empty' <<<"$comments")
  pass "maintainer involvement: ${mcount} maintainer comment(s)${last:+, latest ${last:0:10}}; issue author is ${author_assoc}"
else
  warn "no maintainer comment and the author is not a maintainer: scope may not be agreed"
fi

CLAIM_RE="(i'?ll|i will|let me|can i|may i|could i)[^.]{0,20}(take|work|pick|try|tackle|fix)|working on (this|it)|i'?d like to (work|take|pick|try)|assign (this )?(to )?me|i can take"
claims=$(jq -r --arg re "$CLAIM_RE" '.[]|select(.body|test($re;"i"))|"\(.created_at[:10]) \(.user.login) (\(.author_association))"' <<<"$comments")
if [ -z "$claims" ]; then pass "no claim-style comments"
else warn "claim-style comments (read them; a stale claim is fine, a recent one is not):"; sed 's/^/        /' <<<"$claims"; fi

labels=$(ji '[.labels[].name]|join(", ")')
echo "   labels: ${labels:-none}"
echo "   comments: $(ji .comments), reactions: $(ji '.reactions.total_count // 0')"
echo "RESULT: ${npass} PASS / ${nwarn} WARN / ${nfail} FAIL"
echo "SNAPSHOT url=$(ji .html_url) state=$(ji .state) assignees=${assignees:-none} open_linked_prs=${linked:-none} labels=\"${labels:-none}\" updated=$(ji '.updated_at[:10]') comments=$(ji .comments) checked=$(date -u +%Y-%m-%dT%H:%MZ)"
[ "$nfail" -eq 0 ]

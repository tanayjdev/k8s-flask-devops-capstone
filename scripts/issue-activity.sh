#!/usr/bin/env bash
# Usage: scripts/issue-activity.sh OWNER/REPO NUMBER SINCE_YYYY-MM-DD
set -uo pipefail
unset GITHUB_TOKEN
r=${1:?usage: $0 OWNER/REPO NUMBER SINCE_YYYY-MM-DD}; n=${2:?}; since=${3:?}
[[ "$since" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || { echo "SINCE must be YYYY-MM-DD"; exit 2; }
issue=$(gh api "repos/$r/issues/$n" 2>/dev/null) || { echo "cannot read the issue"; exit 1; }
tl=$(gh api --paginate -H "Accept: application/vnd.github+json" "repos/$r/issues/$n/timeline" 2>/dev/null | jq -s 'add // []') \
  || { echo "cannot read the timeline"; exit 1; }
S="${since}T00:00:00Z"
CLAIM_RE="(i'?ll|i will|let me|can i|may i|could i)[^.]{0,20}(take|work|pick|try|tackle|fix)|working on (this|it)|i'?d like to (work|take|pick|try)|assign (this )?(to )?me|i can take"
new=$(jq --arg s "$S" '[.[] | select((.created_at // .submitted_at // "") >= $s)]' <<<"$tl")
cnt() { jq -r "$1" <<<"$new"; }
events=$(cnt 'length')
comments=$(cnt '[.[]|select(.event=="commented")]|length')
maint=$(cnt '[.[]|select(.event=="commented" and ((.author_association // "")|IN("OWNER","MEMBER","COLLABORATOR")))]|length')
claims=$(jq -r --arg re "$CLAIM_RE" '[.[]|select(.event=="commented" and ((.body // "")|test($re;"i")))]|length' <<<"$new")
prs_open=$(cnt '[.[]|select(.event=="cross-referenced" and .source.issue.pull_request!=null and .source.issue.state=="open")]|length')
prs_merged=$(cnt '[.[]|select(.event=="cross-referenced" and .source.issue.pull_request.merged_at!=null)]|length')
assigned=$(cnt '[.[]|select(.event=="assigned")]|length')
statechg=$(cnt '[.[]|select(.event=="closed" or .event=="reopened" or .event=="locked")]|length')
labelchg=$(cnt '[.[]|select(.event=="labeled" or .event=="unlabeled")]|length')
renamed=$(cnt '[.[]|select(.event=="renamed")]|length')
last_maint=$(jq -r '[.[]|select(.event=="commented" and ((.author_association // "")|IN("OWNER","MEMBER","COLLABORATOR")))]|last|.created_at // "none"' <<<"$tl")
upd=$(jq -r '.updated_at' <<<"$issue")
age=$(python3 -c 'import sys,datetime as d; t=d.datetime.fromisoformat(sys.argv[1].replace("Z","+00:00")); print((d.datetime.now(d.timezone.utc)-t).days)' "$upd")

echo "ACTIVITY since=$since events=$events comments=$comments maintainer_comments=$maint claim_style_comments=$claims open_linked_prs=$prs_open merged_linked_prs=$prs_merged assignments=$assigned state_changes=$statechg label_changes=$labelchg renames=$renamed"
echo "STATE now: $(jq -r '"state=\(.state) locked=\(.locked) assignees=\(.assignees|length) comments_total=\(.comments) labels=" + ([.labels[].name]|join(","))' <<<"$issue")"
echo "STATE last maintainer comment (all time)=${last_maint:0:10}  issue last updated ${age} day(s) ago"
flags=""
[ "$statechg" -gt 0 ] && flags="$flags state-changed"; [ "$assigned" -gt 0 ] && flags="$flags assigned"
[ "$prs_open" -gt 0 ] && flags="$flags open-PR"; [ "$prs_merged" -gt 0 ] && flags="$flags merged-PR"
[ "$claims" -gt 0 ] && flags="$flags claim-comments"; [ "$renamed" -gt 0 ] && flags="$flags scope-renamed"
echo "FLAGS:${flags:- none}"
echo "--- events since $since ---"
jq -r --arg s "$S" '.[] | select((.created_at // .submitted_at // "") >= $s)
  | [(.created_at // .submitted_at // "")[:10], .event, (.actor.login // .user.login // "-"), (.author_association // "-"),
     ((.label.name // .assignee.login // .rename.to // .source.issue.html_url // "") | tostring | .[:80])] | @tsv' <<<"$tl" | head -40
[ "$events" -eq 0 ] && echo "(no events since $since)"
exit 0

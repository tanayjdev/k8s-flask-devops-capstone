#!/usr/bin/env bash
# Usage: scripts/contrib-changes.sh OWNER/REPO SINCE_YYYY-MM-DD
set -uo pipefail
unset GITHUB_TOKEN
r=${1:?usage: $0 OWNER/REPO SINCE_YYYY-MM-DD}; since=${2:?}
[[ "$since" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]] || { echo "SINCE must be YYYY-MM-DD"; exit 2; }
files=(CONTRIBUTING.md .github/CONTRIBUTING.md docs/CONTRIBUTING.md CONTRIBUTING.rst DEVELOPMENT.md docs/development.md
       CODE_OF_CONDUCT.md .github/PULL_REQUEST_TEMPLATE.md .github/pull_request_template.md .github/ISSUE_TEMPLATE)
changed=0
for f in "${files[@]}"; do
  out=$(gh api "repos/$r/commits?path=$f&since=${since}T00:00:00Z&per_page=10" \
        --jq '.[] | "\(.commit.committer.date[:10]) \(.sha[:7]) \(.commit.message|split("\n")[0][:70])"' 2>/dev/null)
  if [ -n "$out" ]; then echo "CHANGED $f"; sed 's/^/    /' <<<"$out"; changed=$((changed+1)); fi
done
echo "CONTRIB-CHANGES files_changed=$changed since=$since"

prs=$(gh pr list -R "$r" --state merged --limit 20 --json number,createdAt,mergedAt,authorAssociation,author 2>/dev/null)
python3 - "${prs:-[]}" <<'PY'
import json, statistics, sys, datetime as d
prs = json.loads(sys.argv[1])
p = lambda v: d.datetime.fromisoformat(v.replace("Z", "+00:00"))
human = [x for x in prs if not (x.get("author") or {}).get("is_bot")]
hrs = [(p(x["mergedAt"]) - p(x["createdAt"])).total_seconds() / 3600 for x in human]
inside = {"OWNER", "MEMBER", "COLLABORATOR"}
outside = [x for x in human if x.get("authorAssociation") not in inside]
first = [x for x in human if x.get("authorAssociation") in ("FIRST_TIME_CONTRIBUTOR", "FIRST_TIMER")]
med = "%.0f" % statistics.median(hrs) if hrs else "n/a"
print("PR-FLOW sample=%d human=%d median_hours_open_to_merge=%s outside_contributor_merges=%d first_time_contributor_merges=%d"
      % (len(prs), len(human), med, len(outside), len(first)))
PY
gh api "repos/$r" --jq '"REPO last_push=\(.pushed_at[:10]) archived=\(.archived) default_branch=\(.default_branch)"'
gh release list -R "$r" --limit 1 --exclude-pre-releases 2>/dev/null | head -1 | sed 's/^/LATEST-RELEASE /' || true
exit 0

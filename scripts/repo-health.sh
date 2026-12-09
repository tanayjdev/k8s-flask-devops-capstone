#!/usr/bin/env bash
# Usage: scripts/repo-health.sh OWNER/REPO
# Read-only snapshot of project health and contribution signals. Uses the gh CLI.
set -uo pipefail
r=${1:?usage: $0 OWNER/REPO}
echo "=== $r ==="
gh api "repos/$r" --jq '"archived=\(.archived) license=\(.license.spdx_id // "none") default_branch=\(.default_branch) last_push=\(.pushed_at[:10]) open_issues=\(.open_issues_count)"'
echo "--- community files"
gh api "repos/$r/community/profile" --jq '.files | {contributing: (.contributing.html_url // null), code_of_conduct: (.code_of_conduct.html_url // null)}'
echo "--- last 5 merged PRs (opened -> merged)"
gh pr list -R "$r" --state merged --limit 5 --json number,title,createdAt,mergedAt \
  --jq '.[] | "#\(.number) \(.createdAt[:10]) -> \(.mergedAt[:10])  \(.title[:60])"'
echo "--- latest stable release"
gh release list -R "$r" --limit 1 --exclude-pre-releases 2>/dev/null || echo "none"
echo "--- open issues labelled for newcomers (first 5 per label)"
for l in "good first issue" "good-first-issue" "help wanted"; do
  gh issue list -R "$r" --label "$l" --state open --limit 5 --json number,title,url,updatedAt \
    --jq '.[] | "  #\(.number) updated \(.updatedAt[:10])  \(.title[:60])\n     \(.url)"' 2>/dev/null || true
done

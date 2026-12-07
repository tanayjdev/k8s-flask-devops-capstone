#!/usr/bin/env bash
set -euo pipefail

repo=${1:?usage: $0 OWNER/REPO TAG}
tag=${2:?usage: $0 OWNER/REPO TAG}
bad=0

say() { printf '%-6s %-34s %s\n' "$1" "$2" "$3" >&2; }
ok()  { say PASS "$1" "$2"; }
no()  { say FAIL "$1" "$2"; bad=1; }

echo "== $repo @ $tag ==" >&2

type=$(gh api "repos/$repo/git/ref/tags/$tag" --jq '.object.type')
sha=$(gh api "repos/$repo/git/ref/tags/$tag" --jq '.object.sha')
while [ "$type" = "tag" ]; do
  next_type=$(gh api "repos/$repo/git/tags/$sha" --jq '.object.type')
  sha=$(gh api "repos/$repo/git/tags/$sha" --jq '.object.sha')
  type=$next_type
done
api_sha=$sha

ls_sha=$(git ls-remote "https://github.com/$repo.git" "refs/tags/${tag}^{}" | cut -f1)
[ -n "$ls_sha" ] || ls_sha=$(git ls-remote "https://github.com/$repo.git" "refs/tags/${tag}" | cut -f1)

[ "$api_sha" = "$ls_sha" ] && ok "API == ls-remote" "$api_sha" \
  || no "API == ls-remote" "api=$api_sha ls-remote=$ls_sha"
[[ "$api_sha" =~ ^[0-9a-f]{40}$ ]] && ok "40 lowercase hex chars" "" \
  || no "40 lowercase hex chars" "got: $api_sha"
[ "$type" = "commit" ] && ok "resolves to a commit object" "" \
  || no "resolves to a commit object" "type=$type"

default=$(gh api "repos/$repo" --jq .default_branch)
rel=$(gh api "repos/$repo/compare/$default...$api_sha" --jq .status)
case "$rel" in
  behind|identical) ok "reachable from $default" "compare status=$rel" ;;
  *) no "reachable from $default" "status=$rel (release branch or fork-only commit: review manually)" ;;
esac

if meta=$(gh release view "$tag" -R "$repo" --json isPrerelease,isDraft,publishedAt,url \
          --jq '[.isPrerelease,.isDraft,.publishedAt,.url]|@tsv' 2>/dev/null); then
  IFS=$'\t' read -r pre draft pub url <<<"$meta"
  [ "$pre" = false ] && [ "$draft" = false ] && ok "stable published release" "$url" \
    || no "stable published release" "prerelease=$pre draft=$draft"
  age=$(python3 -c 'import sys,datetime as d; t=d.datetime.fromisoformat(sys.argv[1].replace("Z","+00:00")); print((d.datetime.now(d.timezone.utc)-t).days)' "$pub")
  [ "$age" -ge 14 ] && ok "release age >= 14 days" "${age} days" \
    || no "release age >= 14 days" "${age} days (too new: pick an older release)"
else
  pub=""
  url="https://github.com/$repo/releases/tag/$tag"
  no "GitHub Release exists for tag" "tag-only: review manually before accepting"
fi

if [ "$bad" -ne 0 ]; then
  say "RESULT" "NOT VERIFIED" "do not pin this"
  exit 1
fi
say "RESULT" "automated checks passed" "(browser check still required)"
echo "PIN|$repo|$tag|$api_sha|$pub|$url|https://github.com/$repo/commit/$api_sha"

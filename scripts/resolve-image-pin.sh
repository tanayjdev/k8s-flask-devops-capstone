#!/usr/bin/env bash
# Usage: scripts/resolve-image-pin.sh GH_REPO IMAGE_PATH TAG
set -uo pipefail
unset GITHUB_TOKEN
gh_repo=${1:?usage: $0 GH_REPO IMAGE_PATH TAG}; image=${2:?}; tag=${3:?}
bad=0
say() { printf '%-6s %s\n' "$1" "$2" >&2; }
ok()  { say PASS "$1"; }
no()  { say FAIL "$1"; bad=1; }

if meta=$(gh release view "$tag" -R "$gh_repo" --json isPrerelease,isDraft,publishedAt,url \
          --jq '[.isPrerelease,.isDraft,.publishedAt,.url]|@tsv' 2>/dev/null); then
  IFS=$'\t' read -r pre draft pub url <<<"$meta"
  [ "$pre" = false ] && [ "$draft" = false ] && ok "stable published release: $url" || no "release is a prerelease or draft"
  age=$(python3 -c 'import sys,datetime as d; t=d.datetime.fromisoformat(sys.argv[1].replace("Z","+00:00")); print((d.datetime.now(d.timezone.utc)-t).days)' "$pub")
  [ "$age" -ge 14 ] && ok "release age >= 14 days (${age})" || no "release is only ${age} days old"
else
  no "no GitHub release for tag $tag"; pub=""; url=""
fi

digest_of() {
  local reg=$1 t d
  for t in "$tag" "${tag#v}"; do
    d=$(docker buildx imagetools inspect "$reg/$image:$t" 2>/dev/null | awk '/^Digest:/ {print $2; exit}')
    [ -n "$d" ] && { echo "$d"; return; }
  done
}
dh=$(digest_of docker.io); gh_=$(digest_of ghcr.io)
say INFO "docker.io digest: ${dh:-none}"
say INFO "ghcr.io  digest: ${gh_:-none}"
digest=""
if [ -n "$dh" ] && [ "$dh" = "$gh_" ]; then ok "both registries serve the same digest"; digest=$dh
elif [ "${ALLOW_SINGLE_REGISTRY:-}" = yes ] && { [ -n "$dh" ] || [ -n "$gh_" ]; }; then
  digest=${dh:-$gh_}; say WARN "single-registry verification only (ALLOW_SINGLE_REGISTRY=yes): record this as weaker"
else no "registries do not agree or one is unreachable: do NOT pin until you understand why"; fi
[[ "$digest" =~ ^sha256:[0-9a-f]{64}$ ]] || no "not a sha256 digest: '${digest}'"

if [ "$bad" -eq 0 ]; then
  docker pull -q "$image@$digest" >/dev/null 2>&1 && ok "pulled by digest" || no "cannot pull by digest"
  ver=$(docker run --rm --network none "$image@$digest" version 2>/dev/null | awk '/^Version:/ {print $2; exit}')
  say INFO "image reports version: ${ver:-unknown} (tag asked for: $tag)"
  [ "${ver#v}" = "${tag#v}" ] && ok "image-reported version equals the tag" || no "image-reported version differs from the tag"
fi
[ "$bad" -eq 0 ] || { say RESULT "NOT VERIFIED"; exit 1; }
say RESULT "automated checks passed (browser check still required)"
echo "IMGPIN|$image|$tag|$digest|$pub|$url"

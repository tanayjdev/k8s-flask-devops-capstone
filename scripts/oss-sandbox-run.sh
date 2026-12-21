#!/usr/bin/env bash
# Usage: scripts/oss-sandbox-run.sh REPO_URL IMAGE "COMMAND" [TIMEOUT_MINUTES]
set -uo pipefail
url=${1:?usage: $0 REPO_URL IMAGE "COMMAND" [TIMEOUT_MINUTES]}; image=${2:?}; cmd=${3:?}; tmo=${4:-25}
[[ "$url" =~ ^https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+(\.git)?$ ]] || { echo "FAIL: only public https://github.com/OWNER/REPO URLs"; exit 2; }
[[ "$image" =~ ^[a-z0-9][a-z0-9./_-]*(:[A-Za-z0-9._-]+)?(@sha256:[0-9a-f]{64})?$ ]] || { echo "FAIL: unsafe image reference"; exit 2; }
for t in docker git timeout; do command -v "$t" >/dev/null || { echo "FAIL: $t not found"; exit 2; }; done
work=$(mktemp -d /tmp/dec-d21-sbx.XXXXXX); name="dec-d21-sbx-$$"
trap 'docker rm -f "$name" >/dev/null 2>&1; rm -rf "$work"' EXIT
GIT_TERMINAL_PROMPT=0 git clone -q --depth 1 --no-tags "$url" "$work/src" || { echo "FAIL: clone failed"; exit 2; }
commit=$(git -C "$work/src" rev-parse HEAD)
docker pull -q "$image" >/dev/null 2>&1 || { echo "FAIL: cannot pull $image"; exit 2; }
digest=$(docker image inspect "$image" --format '{{if .RepoDigests}}{{index .RepoDigests 0}}{{else}}{{.Id}}{{end}}')
echo "commit under test: $commit"
start=$(date +%s)
timeout "${tmo}m" docker run --rm --name "$name" -u "$(id -u):$(id -g)" -e HOME=/tmp -e CI=true \
  --cap-drop ALL --security-opt no-new-privileges --memory 4g --pids-limit 1024 \
  -v "$work/src":/work -w /work "$image" sh -c "$cmd" 2>&1 | tail -n 60
rc=${PIPESTATUS[0]}
echo "SANDBOX repo=${url##*/} commit=$commit image=$digest exit=$rc seconds=$(( $(date +%s) - start )) timeout_minutes=$tmo"
exit "$rc"

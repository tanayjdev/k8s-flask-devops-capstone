#!/usr/bin/env bash
set -uo pipefail
: "${ROLE_NAME:?}" "${ECR_REPO:?}" "${GH_REPO:?}"
BR=test/trivy-no-push-day17
O=/tmp/dec-d17-vuln
npass=0; nfail=0
ok()   { echo "PASS  $1"; npass=$((npass+1)); }
bad()  { echo "FAIL  $1"; nfail=$((nfail+1)); }
chk()  { local n=$1; shift; if "$@" >/dev/null 2>&1; then ok "$n"; else bad "$n"; fi; }
snap() { aws ecr list-images --repository-name "$ECR_REPO" --query 'imageIds[].imageDigest' --output text | tr '\t' '\n' | sort -u; }

[ "$(git branch --show-current)" = main ] || { echo "run from main"; exit 2; }
[ -z "$(git status --porcelain)" ] || { echo "working tree is not clean"; exit 2; }
git fetch -q origin main
[ "$(git rev-parse HEAD)" = "$(git rev-parse origin/main)" ] || { echo "local main differs from origin/main"; exit 2; }
git ls-remote --exit-code --heads origin "$BR" >/dev/null 2>&1 && { echo "remote branch $BR already exists; resolve it first"; exit 2; }
ROLE_NAME=$ROLE_NAME ECR_REPO=$ECR_REPO GH_REPO=$GH_REPO scripts/verify-oidc-trust.sh | tail -1 | grep -q '17 PASS / 0 FAIL' \
  || { echo "live IAM trust is not 17/17; fix it first"; exit 2; }
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
san() { sed "s/${ACCOUNT_ID}/<AWS_ACCOUNT_ID>/g"; }
snap > "$O-before.txt"

cleanup() { git switch -q main 2>/dev/null; git push -q origin --delete "$BR" 2>/dev/null; git branch -D "$BR" >/dev/null 2>&1; }
git switch -q -c "$BR"
trap cleanup EXIT

printf '\n# TEST ONLY (Day 17): deliberately vulnerable pins. Never merge this branch.\nUSER root\nRUN pip install --no-cache-dir "flask==0.12.2" "jinja2==2.10"\n' >> Dockerfile
python3 - <<'PY' || { echo "workflow edit failed"; exit 2; }
p = '.github/workflows/devsecops-ci.yml'
s = open(p).read()
old = "    if: github.event_name == 'push' && github.ref == 'refs/heads/main'\n"
new = "    if: github.event_name == 'push'  # TEST BRANCH ONLY: never merge\n"
assert s.count(old) == 1, "publish condition not found exactly once"
open(p, 'w').write(s.replace(old, new))
PY
chk "V0  base-image guard still passes (a failure must come from Trivy, not S2a)" scripts/check-dockerfile-base.sh ./Dockerfile
git add Dockerfile .github/workflows/devsecops-ci.yml
git commit -q -m "test(ci): TEST ONLY - vulnerable image and relaxed publish gate (never merge) [Day 17]"
git push -q -u origin "$BR"
V_SHA=$(git rev-parse HEAD)

RUN=""
for _ in $(seq 1 18); do
  RUN=$(gh run list --branch "$BR" --workflow devsecops-ci.yml --limit 5 --json databaseId,headSha \
        --jq ".[]|select(.headSha==\"$V_SHA\")|.databaseId" | head -1)
  [ -n "$RUN" ] && break; sleep 5
done
[ -n "$RUN" ] || { bad "CI run for the test commit did not appear"; echo "RESULT: ${npass} PASS / ${nfail} FAIL"; exit 1; }
printf 'RUN_V=%s\nV_SHA=%s\n' "$RUN" "$V_SHA" > "$O.env"
gh run watch "$RUN" >/dev/null 2>&1

JOBS=$(gh run view "$RUN" --json jobs)
jj() { jq -e "$@" <<<"$JOBS"; }
jq -r '.jobs[] | "\(.name): \(.conclusion)"' <<<"$JOBS" > "$O-jobs.txt"
jq -r '.jobs[] | select(.name=="build-scan") | .steps[] | "\(.number) \(.conclusion)  \(.name)"' <<<"$JOBS" > "$O-steps.txt"
jq -r '.jobs[] | select(.name=="publish") | "publish conclusion=\(.conclusion) steps_executed=\([.steps[]? | .conclusion] | map(select(.=="success" or .=="failure")) | length)"' <<<"$JOBS" > "$O-publish.txt"
ART=$(gh api "repos/$GH_REPO/actions/runs/$RUN/artifacts" --jq .total_count)
echo "artifacts in run: $ART" > "$O-artifacts.txt"
gh run view "$RUN" --log-failed > "$O-failed.raw" 2>&1
grep -E 'Total:|exit code' "$O-failed.raw" | san | head -20 > "$O-excerpt.txt"
aws ecr describe-images --repository-name "$ECR_REPO" --image-ids imageTag="$V_SHA" 2>&1 | san > "$O-ecr-missing.txt"
snap > "$O-after.txt"

chk "V1  S2 build succeeded (the vulnerable image was built)" jj '.jobs[]|select(.name=="build-scan")|.steps[]|select(.name|startswith("S2 local build"))|.conclusion=="success"'
chk "V2  S3 Trivy step failed"                              jj '.jobs[]|select(.name=="build-scan")|.steps[]|select(.name|startswith("S3 Trivy"))|.conclusion=="failure"'
chk "V3  build-scan job failed"                             jj '.jobs[]|select(.name=="build-scan")|.conclusion=="failure"'
chk "V4  image artifact upload was skipped"                 jj '.jobs[]|select(.name=="build-scan")|.steps[]|select(.name|startswith("H1 upload"))|.conclusion=="skipped"'
chk "V5  publish job was skipped"                           jj '.jobs[]|select(.name=="publish")|.conclusion=="skipped"'
chk "V6  publish executed zero steps"                       jj '.jobs[]|select(.name=="publish")|([.steps[]?|.conclusion]|map(select(.=="success" or .=="failure"))|length)==0'
chk "V7  the run produced zero artifacts"                   [ "$ART" = 0 ]
chk "V8  log shows findings (Total:) and exit code 1"       bash -c 'grep -Eq "Total: [1-9]" "$1" && grep -q "exit code 1" "$1"' _ "$O-failed.raw"
chk "V9  no account ID in the failing log"                  bash -c '! grep -qF "$1" "$2"' _ "$ACCOUNT_ID" "$O-failed.raw"
chk "V10 tested tag is absent from ECR (ImageNotFound)"     grep -q ImageNotFoundException "$O-ecr-missing.txt"
chk "V11 ECR digest set is unchanged"                       diff -q "$O-before.txt" "$O-after.txt"

cleanup; trap - EXIT
chk "V12 throwaway branch deleted on the remote"            bash -c '! git ls-remote --exit-code --heads origin "$1"' _ "$BR"
chk "V13 back on main, clean tree, no vulnerable pins"      bash -c '[ "$(git branch --show-current)" = main ] && [ -z "$(git status --porcelain)" ] && ! grep -q "flask==0.12.2" Dockerfile'
echo "RESULT: ${npass} PASS / ${nfail} FAIL"
[ "$nfail" -eq 0 ]

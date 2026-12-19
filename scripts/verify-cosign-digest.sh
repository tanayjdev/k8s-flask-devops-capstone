#!/usr/bin/env bash
# Usage (workstation, repo root):
#   GH_REPO=owner/repo ECR_REPO=name COMMIT_SHA=<40 hex> [WORKFLOW_DIGEST=sha256:..] [RUN_ID=n] [RUN_NEGATIVES=yes] scripts/verify-cosign-digest.sh
# CI mode (Day 22):  DIGEST=sha256:.. REG_URI=<registry>/<repo> SKIP_LOGIN=yes GH_REPO=.. ECR_REPO=.. COMMIT_SHA=.. scripts/verify-cosign-digest.sh
set -uo pipefail
unset GITHUB_TOKEN
: "${GH_REPO:?set GH_REPO}" "${ECR_REPO:?set ECR_REPO}" "${COMMIT_SHA:?set COMMIT_SHA}"
OUT=${OUT_PREFIX:-/tmp/dec-d20}
WF=.github/workflows/devsecops-ci.yml; TP=docs/december-2026/tool-pins.md
ISSUER=https://token.actions.githubusercontent.com
IDENT="https://github.com/${GH_REPO}/${WF}@refs/heads/main"
npass=0; nfail=0
ok()   { echo "PASS  $1"; npass=$((npass+1)); }
bad()  { echo "FAIL  $1"; nfail=$((nfail+1)); }
info() { echo "INFO  $1"; }
chk()  { local n=$1; shift; if "$@" >/dev/null 2>&1; then ok "$n"; else bad "$n"; fi; }

[[ "$COMMIT_SHA" =~ ^[0-9a-f]{40}$ ]] || { echo "FAIL  COMMIT_SHA must be 40 lowercase hex characters"; exit 2; }
[ -f "$WF" ] && [ -f "$TP" ] || { echo "FAIL  run from the repository root"; exit 2; }
for t in cosign jq docker python3; do command -v "$t" >/dev/null || { echo "FAIL  $t not found"; exit 2; }; done
WF_NAME=$(awk '/^name:/ {print $2; exit}' "$WF")
EXPECT_COSIGN=$(grep -m1 -E '^Cosign release: ' "$TP" | sed 's/^Cosign release: //')
RUN_NEG=${RUN_NEGATIVES:-no}

if [ -n "${DIGEST:-}" ]; then
  MODE=ci; : "${REG_URI:?CI mode needs REG_URI}"
else
  MODE=workstation; command -v aws >/dev/null || { echo "FAIL  aws CLI not found"; exit 2; }
  REG_URI=$(aws ecr describe-repositories --repository-names "$ECR_REPO" --query 'repositories[0].repositoryUri' --output text) || exit 2
fi
REG_HOST=${REG_URI%%/*}; ACCOUNT_ID=${REG_HOST%%.*}
redact() { sed "s#${REG_HOST}#<registry>#g; s/${ACCOUNT_ID}/<AWS_ACCOUNT_ID>/g"; }

if [ "${SKIP_LOGIN:-}" != yes ]; then
  DOCKER_CONFIG=$(mktemp -d); export DOCKER_CONFIG; trap 'rm -rf "$DOCKER_CONFIG"' EXIT
  aws ecr get-login-password 2>/dev/null | docker login --username AWS --password-stdin "$REG_HOST" >/dev/null 2>&1 \
    || { echo "FAIL  registry login failed"; exit 2; }
fi

echo "--- digest resolution (three independent sources) ---"
API_DIGEST=""
if [ "$MODE" = workstation ]; then
  DETAIL=$(aws ecr describe-images --repository-name "$ECR_REPO" --image-ids imageTag="$COMMIT_SHA" --query 'imageDetails[0]' --output json 2>/dev/null)
  API_DIGEST=$(jq -r '.imageDigest // empty' <<<"$DETAIL")
  chk "D1 ECR has the commit-tagged image with exactly one tag, equal to the commit" jq -e --arg t "$COMMIT_SHA" '.imageTags==[$t]' <<<"$DETAIL"
  DIGEST=$API_DIGEST
fi
chk "D2 the digest to verify is a sha256 digest" bash -c '[[ "$1" =~ ^sha256:[0-9a-f]{64}$ ]]' _ "${DIGEST:-}"
[[ "${DIGEST:-}" =~ ^sha256:[0-9a-f]{64}$ ]] || { echo "RESULT: ${npass} PASS / $((nfail)) FAIL"; exit 1; }
REG_DIGEST=$(docker buildx imagetools inspect "${REG_URI}:${COMMIT_SHA}" 2>/dev/null | awk '/^Digest:/ {print $2; exit}')
if [ -n "$REG_DIGEST" ]; then chk "D3 the registry's own tag resolution equals the digest" [ "$REG_DIGEST" = "$DIGEST" ]
else bad "D3 the registry did not answer a tag resolution (login or buildx problem)"; fi
if [ -n "${WORKFLOW_DIGEST:-}" ]; then chk "D4 the digest recorded by the signing workflow equals the digest" [ "$WORKFLOW_DIGEST" = "$DIGEST" ]
else info "D4 skipped: WORKFLOW_DIGEST not provided"; fi
if [ "$MODE" = workstation ]; then
  git fetch -q origin main 2>/dev/null
  chk "D5 the tagged commit is on origin/main" git merge-base --is-ancestor "$COMMIT_SHA" origin/main
fi
{ echo "| Source | Digest |"; echo "|--------|--------|"
  [ -n "$API_DIGEST" ]  && echo "| ECR API (describe-images by tag) | ${API_DIGEST} |"
  [ -n "$REG_DIGEST" ]  && echo "| registry resolution (buildx imagetools inspect) | ${REG_DIGEST} |"
  [ -n "${WORKFLOW_DIGEST:-}" ] && echo "| signing workflow (push output, S6 and S6b) | ${WORKFLOW_DIGEST} |"; } > "$OUT-digests.txt"

echo "--- tooling ---"
GOT=$(cosign version 2>&1 | awk '/^GitVersion:/ {print $2; exit}')
chk "T1 installed cosign equals the pinned release (${EXPECT_COSIGN})" [ "$GOT" = "$EXPECT_COSIGN" ]
HELP=$(cosign verify --help 2>&1); miss=""
for f in certificate-identity certificate-oidc-issuer certificate-github-workflow-repository certificate-github-workflow-ref \
         certificate-github-workflow-trigger certificate-github-workflow-sha certificate-github-workflow-name; do
  grep -q -- "--$f" <<<"$HELP" || miss="$miss $f"
done
chk "T2 this cosign supports every constraint flag the verifier uses${miss:+ (missing:$miss)}" [ -z "$miss" ]
[ -z "$miss" ] || { echo "RESULT: ${npass} PASS / ${nfail} FAIL"; exit 1; }

REF="${REG_URI}@${DIGEST}"
run_verify() {
  cosign verify \
    --certificate-identity "${V_IDENT:-$IDENT}" \
    --certificate-oidc-issuer "${V_ISSUER:-$ISSUER}" \
    --certificate-github-workflow-repository "${V_REPO:-$GH_REPO}" \
    --certificate-github-workflow-ref "${V_REFNAME:-refs/heads/main}" \
    --certificate-github-workflow-trigger "${V_TRIGGER:-push}" \
    --certificate-github-workflow-sha "${V_SHA:-$COMMIT_SHA}" \
    --certificate-github-workflow-name "${V_NAME:-$WF_NAME}" \
    "$1"
}

echo "--- positive verification of ${ECR_REPO}@${DIGEST} ---"
run_verify "$REF" > "$OUT-verify.json" 2> "$OUT-verify.raw"; VRC=$?
redact < "$OUT-verify.raw" > "$OUT-verify.err"; rm -f "$OUT-verify.raw"
chk "P1 cosign verify succeeds for the exact digest (identity, issuer, repository, ref, trigger, commit and workflow name constrained)" [ "$VRC" -eq 0 ]
vj() { jq -e "$@" "$OUT-verify.json"; }
chk "P2 verification output is a non-empty JSON array" vj 'type=="array" and length>=1'
PD=$(jq -r '[.[]?|.critical.image["docker-manifest-digest"]//empty]|unique|join(",")' "$OUT-verify.json" 2>/dev/null)
if [ -n "$PD" ]; then chk "P3 the signed payload names exactly this digest" [ "$PD" = "$DIGEST" ]; else info "P3 skipped: this cosign output does not include the signed payload digest (record this in the document)"; fi
DR=$(jq -r '[.[]?|.critical.identity["docker-reference"]//empty]|unique|join(",")' "$OUT-verify.json" 2>/dev/null)
if [ -n "$DR" ]; then chk "P4 the signed reference names this repository" bash -c '[[ "$1" == */"$2" ]]' _ "$DR" "$ECR_REPO"; else info "P4 skipped: no docker-reference in the output"; fi
chk "P5 certificate subject and issuer are exactly the expected workflow identity" vj --arg s "$IDENT" --arg i "$ISSUER" 'all(.[]; .optional.Subject==$s and .optional.Issuer==$i)'
chk "P6 certificate extensions: repository, ref, trigger and workflow name" vj --arg r "$GH_REPO" --arg n "$WF_NAME" 'all(.[]; .optional.githubWorkflowRepository==$r and .optional.githubWorkflowRef=="refs/heads/main" and .optional.githubWorkflowTrigger=="push" and .optional.githubWorkflowName==$n)'
chk "P7 the certificate's workflow commit equals the ECR tag" vj --arg c "$COMMIT_SHA" 'all(.[]; .optional.githubWorkflowSha==$c)'
IT=$(jq -r '.[0].optional.Bundle.Payload.integratedTime // empty' "$OUT-verify.json" 2>/dev/null)
LI=$(jq -r '.[0].optional.Bundle.Payload.logIndex // empty' "$OUT-verify.json" 2>/dev/null)
if [ -n "$IT" ] && [ -n "${RUN_ID:-}" ] && [ "$MODE" = workstation ]; then
  S=$(gh run view "$RUN_ID" -R "$GH_REPO" --json startedAt --jq .startedAt 2>/dev/null); U=$(gh run view "$RUN_ID" -R "$GH_REPO" --json updatedAt --jq .updatedAt 2>/dev/null)
  win() { python3 - "$IT" "$S" "$U" <<'PY'
import sys, datetime as d
it = int(sys.argv[1]); p = lambda v: d.datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp()
sys.exit(0 if p(sys.argv[2]) - 60 <= it <= p(sys.argv[3]) + 60 else 1)
PY
  }
  chk "P8 the transparency-log timestamp lies inside the signing run's time window" win
else info "P8 skipped: needs the Rekor timestamp in the output and RUN_ID (record this in the document)"; fi
jq '.[0] | {issuer: .optional.Issuer, subject: .optional.Subject, trigger: .optional.githubWorkflowTrigger,
            workflow_name: .optional.githubWorkflowName, repository: .optional.githubWorkflowRepository,
            ref: .optional.githubWorkflowRef, commit_sha: .optional.githubWorkflowSha,
            payload_digest: .critical.image["docker-manifest-digest"], log_index: .optional.Bundle.Payload.logIndex,
            integrated_time: .optional.Bundle.Payload.integratedTime}' "$OUT-verify.json" 2>/dev/null | redact > "$OUT-identity.json"

if [ "$RUN_NEG" = yes ]; then
  echo "--- negative cases: each changes ONE constraint and must be rejected for a verification reason ---"
  : > "$OUT-negatives.md"
  INFRA='dial tcp|i/o timeout|no such host|connection refused|TLS handshake|toomanyrequests|AccessDenied|UNAUTHORIZED|DENIED|status code 40[13]|status code 429|status code 50[0-9]'
  neg() {
    local id=$1 desc=$2 ref=$3 err rc first
    err=$(run_verify "$ref" 2>&1 >/dev/null); rc=$?
    first=$(grep -m1 -iE 'error|no (matching )?signatures|none of|expected|mismatch|does not' <<<"$err" | redact | cut -c1-140)
    if   [ "$rc" -eq 0 ]; then bad "$id ${desc}: ACCEPTED (must be rejected)"
    elif grep -qE "$INFRA" <<<"$err"; then bad "$id ${desc}: failed for an infrastructure reason, which proves nothing: ${first}"
    else ok "$id ${desc}: rejected (exit ${rc})"; fi
    printf '| %s | %s | %s | %s |\n' "$id" "$desc" "$rc" "$(printf %s "${first:-no message}" | tr '|' '/')" >> "$OUT-negatives.md"
  }
  PARENT=$(git rev-parse "${COMMIT_SHA}^" 2>/dev/null || printf '%040d' 0)
  V_IDENT="${IDENT%@*}@refs/heads/other"                                              neg N1 "wrong certificate identity (other ref)" "$REF"
  V_IDENT="https://github.com/${GH_REPO}/.github/workflows/other.yml@refs/heads/main" neg N2 "wrong certificate identity (other workflow file)" "$REF"
  V_ISSUER=https://accounts.google.com                                                neg N3 "wrong OIDC issuer" "$REF"
  V_REPO="not-${GH_REPO}"                                                             neg N4 "wrong workflow repository (identity still exact)" "$REF"
  V_REFNAME=refs/heads/other                                                          neg N5 "wrong workflow ref (identity still exact)" "$REF"
  V_TRIGGER=pull_request                                                              neg N6 "wrong workflow trigger" "$REF"
  V_SHA="$PARENT"                                                                     neg N7 "wrong workflow commit (the parent commit)" "$REF"
  V_NAME=other-workflow                                                               neg N8 "wrong workflow name" "$REF"
  if [ "$MODE" = workstation ]; then
    PREV=$(aws ecr describe-images --repository-name "$ECR_REPO" --query 'sort_by(imageDetails,&imagePushedAt)[].[imageDigest,imageTags[0]]' --output text 2>/dev/null \
           | awk -v t="$DIGEST" '$1==t {exit} {print}' | awk '$2 ~ /^[0-9a-f]{40}$/ {print $1" "$2}')
    n=0
    while read -r d t; do
      [ -z "${d:-}" ] && continue; n=$((n+1))
      neg "N9.$n" "pre-signing image ${t:0:12} (digest ${d:7:12}) has no valid signature" "${REG_URI}@${d}"
    done <<<"$PREV"
    echo "$n" > "$OUT-prev-count.txt"
    [ "$n" -ge 1 ] || info "N9 found no pre-signing pipeline images to test"
  fi
  terr=$(run_verify "${REG_URI}:${COMMIT_SHA}" 2>&1 >/dev/null); trc=$?
  twarn=$(grep -m1 -i 'tag' <<<"$terr" | redact | cut -c1-140)
  info "verify by TAG (informational only, NOT accepted as evidence): exit=${trc}; ${twarn:-no warning printed}"
  printf '| T | verify by tag (informational, not evidence) | %s | %s |\n' "$trc" "$(printf %s "${twarn:-no warning printed}" | tr '|' '/')" >> "$OUT-negatives.md"
fi

echo "RESULT: ${npass} PASS / ${nfail} FAIL"
[ "$nfail" -eq 0 ]

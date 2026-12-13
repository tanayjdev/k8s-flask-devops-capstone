#!/usr/bin/env bash
# Usage: scripts/integration-legs.sh ci|vault      (run from the repo root)
# Runs ONE independent leg of the Day 16 integration test and prints PASS/FAIL per check.
#   ci    : image build + Trivy, action pins, workflow audit, OIDC trust, latest main run, ECR.
#           Needs gh, aws (read), docker. kubectl, helm and kind are blocked by a tripwire.
#   vault : Vault lab runtime flow. Runs with a scrubbed environment (no AWS_* variables).
#           aws and gh are blocked by a tripwire.
# A blocked tool prints a message, exits 99 and is recorded in a tripwire log inspected by the final check.
set -uo pipefail
LEG=${1:-}
case "$LEG" in ci|vault) ;; *) echo "usage: $0 ci|vault"; exit 2 ;; esac
SELF=$(readlink -f "$0")
STUBS=/tmp/dec-d16-stubs-${LEG}
TRIP=/tmp/dec-d16-tripwire-${LEG}.log
OUT=/tmp/dec-d16-${LEG}-out

make_stubs() {
  rm -rf "$STUBS"; mkdir -p "$STUBS"; : > "$TRIP"
  local t
  for t in "$@"; do
    printf '#!/bin/sh\necho "%s" >> "%s"\necho "BLOCKED by independence tripwire: %s" >&2\nexit 99\n' "$t" "$TRIP" "$t" > "$STUBS/$t"
    chmod +x "$STUBS/$t"
  done
}

if [ "$LEG" = vault ] && [ -z "${DEC_ISOLATED:-}" ]; then
  : "${VAULT_ADMIN_TOKEN:?set VAULT_ADMIN_TOKEN (dev root token, lab only)}" "${APP_PORT:?}" "${VMOD:?}" "${APP_DIR:?}" "${LAB_IMAGE:?}"
  make_stubs aws gh
  exec env -i DEC_ISOLATED=1 HOME="$HOME" PATH="$STUBS:$PATH" \
       VAULT_ADMIN_TOKEN="$VAULT_ADMIN_TOKEN" APP_PORT="$APP_PORT" VMOD="$VMOD" APP_DIR="$APP_DIR" LAB_IMAGE="$LAB_IMAGE" \
       bash "$SELF" vault
fi
if [ "$LEG" = ci ]; then
  : "${APP_FILE:?}" "${APP_DIR:?}" "${TRIVY_CLI_TAG:?}" "${ECR_REPO:?}" "${GH_REPO:?}" "${ROLE_NAME:?}"
  make_stubs kubectl helm kind
  export PATH="$STUBS:$PATH"
fi

npass=0; nfail=0
ok()  { echo "PASS  $1"; npass=$((npass+1)); }
bad() { echo "FAIL  $1"; nfail=$((nfail+1)); }
chk() { local n=$1; shift; if "$@" >/dev/null 2>&1; then ok "$n"; else bad "$n"; fi; }
sub() {  # label command...  : run a sub-check, keep its output, report its own result line
  local n=$1 f line rc; shift
  f="${OUT}-${n%% *}.txt"
  "$@" > "$f" 2>&1; rc=$?
  line=$(grep -E '^(RESULT|OK:|Ran [0-9]+ tests)' "$f" | tail -1)
  if [ "$rc" -eq 0 ]; then ok "$n ${line:+[$line]}"; else bad "$n ${line:+[$line]} (exit $rc, output: $f)"; fi
}

run_ci() {
  sub "A1 Dockerfile base is python:3.x-slim" scripts/check-dockerfile-base.sh ./Dockerfile
  sub "A2 image builds from the current tree (docker build --pull)" docker build --network=host --pull -t flask-capstone:day16-ci -f ./Dockerfile .
  sub "A3 Trivy gate (CRITICAL,HIGH, exit-code 1) passes on that image" env TRIVY_CLI_TAG="$TRIVY_CLI_TAG" scripts/trivy-local.sh flask-capstone:day16-ci
  sub "A4 every workflow action is a recorded 40-char SHA" scripts/check-action-pins.sh
  sub "A5 workflow audit: permissions, tags, error paths" scripts/audit-workflows.py
  sub "A6 live IAM trust: exact aud and sub, one repo, no wildcards" env ROLE_NAME="$ROLE_NAME" ECR_REPO="$ECR_REPO" GH_REPO="$GH_REPO" scripts/verify-oidc-trust.sh

  local newest run rid rsha jobs files
  newest=$(gh run list --branch main --workflow devsecops-ci.yml --limit 1 --json status,conclusion 2>/dev/null)
  chk "A7 newest pipeline run on main completed successfully" jq -e '.[0].status=="completed" and .[0].conclusion=="success"' <<<"$newest"
  run=$(gh run list --branch main --workflow devsecops-ci.yml --status success --limit 1 --json databaseId,headSha 2>/dev/null)
  rid=$(jq -r '.[0].databaseId // empty' <<<"$run"); rsha=$(jq -r '.[0].headSha // empty' <<<"$run")
  if [ -z "$rid" ] || [ -z "$rsha" ]; then bad "A8 no successful pipeline run found on main"; return; fi
  printf 'RUN_ID=%s\nRUN_SHA=%s\n' "$rid" "$rsha" > /tmp/dec-d16-ci-run.env
  jobs=$(gh run view "$rid" --json jobs 2>/dev/null)
  jj() { jq -e "$@" <<<"$jobs"; }
  chk "A8 build-scan job succeeded in that run"            jj '.jobs[]|select(.name=="build-scan")|.conclusion=="success"'
  chk "A9 publish job succeeded in that run"               jj '.jobs[]|select(.name=="publish")|.conclusion=="success"'
  chk "A10 Trivy step succeeded (in the credential-free job)" jj '.jobs[]|select(.name=="build-scan")|.steps[]|select(.name|startswith("S3 Trivy"))|.conclusion=="success"'
  chk "A11 OIDC authentication step succeeded in publish"  jj '.jobs[]|select(.name=="publish")|.steps[]|select(.name|startswith("S4 OIDC"))|.conclusion=="success"'
  chk "A12 that run's commit is an ancestor of HEAD"       git merge-base --is-ancestor "$rsha" HEAD
  files=$(git ls-files Dockerfile .dockerignore 'requirements*.txt' "$APP_FILE" "$APP_DIR/vault_secrets.py" "$APP_DIR/vault_blueprint.py" .github/workflows/devsecops-ci.yml)
  chk "A13 image inputs and workflow unchanged since that run" bash -c '[ -n "$1" ] && git diff --quiet "$2" HEAD -- $1' _ "$files" "$rsha"
  chk "A14 ECR holds that commit's image with exactly one tag" bash -c '[ "$(aws ecr describe-images --repository-name "$1" --image-ids imageTag="$2" --query "length(imageDetails[0].imageTags)" --output text)" = 1 ]' _ "$ECR_REPO" "$rsha"
  aws ecr describe-images --repository-name "$ECR_REPO" --image-ids imageTag="$rsha" --query 'imageDetails[0].imageDigest' --output text > /tmp/dec-d16-ci-digest.txt 2>/dev/null
  chk "A15 no cluster tool was invoked (tripwire log empty)" test ! -s "$TRIP"
}

run_vault() {
  sub "B1 unit tests: fake-Vault suite" env PYTHONPATH="$PWD/$APP_DIR" python3 -m unittest tests.test_vault_secrets
  sub "B2 lab verifier: kind cluster and Vault" scripts/verify-vault-lab.sh
  sub "B3 Kubernetes Auth verifier: role, policy, login enforcement" scripts/verify-vault-k8s-auth.sh
  sub "B4 runtime verifier: app reads the secret; value absent from logs, env, spec, Git" scripts/verify-vault-runtime.sh
  sub "B5 validation suite: unauthorized access, invalid secrets, Vault outage" scripts/vault-validation-tests.sh all
  chk "B6 no AWS_* variable existed in this leg" bash -c '[ "$(env | grep -c "^AWS_")" = 0 ]'
  chk "B7 aws and gh were never invoked (tripwire log empty)" test ! -s "$TRIP"
}

case "$LEG" in ci) run_ci ;; vault) run_vault ;; esac
echo "RESULT: ${npass} PASS / ${nfail} FAIL"
[ "$nfail" -eq 0 ]

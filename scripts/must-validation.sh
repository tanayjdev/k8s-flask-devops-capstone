#!/usr/bin/env bash
set -uo pipefail
: "${ECR_REPO:?}" "${GH_REPO:?}" "${ROLE_NAME:?}" "${APP_PORT:?}" "${VMOD:?}" "${VAULT_ADMIN_TOKEN:?}"
export ECR_REPO GH_REPO ROLE_NAME APP_PORT VMOD VAULT_ADMIN_TOKEN
D=docs/december-2026; W=.github/workflows/devsecops-ci.yml; OUT=/tmp/dec-must
npass=0; nfail=0
ok()   { echo "PASS  $1"; npass=$((npass+1)); }
bad()  { echo "FAIL  $1"; nfail=$((nfail+1)); }
info() { echo "INFO  $1"; }
chk()  { local n=$1; shift; if "$@" >/dev/null 2>&1; then ok "$n"; else bad "$n"; fi; }
sub()  { local n=$1 f rc line; shift; f="${OUT}-${n%% *}.txt"; "$@" >"$f" 2>&1; rc=$?
         line=$(grep -E '^(RESULT|OK:)' "$f" | tail -1)
         if [ "$rc" -eq 0 ]; then ok "$n${line:+ [$line]}"; else bad "$n${line:+ [$line]} (output: $f)"; fi; }
complete() { [ -s "$1" ] && grep -q '^Status: COMPLETE' "$1" && ! grep -q '<FILL' "$1"; }

ABSENT=$( { grep -oE '\b[0-9a-f]{40}\b' "$D/trivy-no-push-test.md" 2>/dev/null
            grep -E '^- Never-pushed commit' "$D/must-validation-checklist.md" 2>/dev/null | grep -oE '\b[0-9a-f]{40}\b'
          } | sort -u | tr '\n' ' ')
PV='AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}|hv[sbr]\.[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|eyJ[A-Za-z0-9_-]{15,}\.eyJ[A-Za-z0-9_-]{10,}\.'

pins_doc()   { [ "$(grep -cE '^\| (actions|aws-actions|aquasecurity)/' "$D/action-pins.md")" -ge 6 ] && ! grep -q PENDING "$D/action-pins.md" && ! grep -q '<FILL' "$D/action-pins.md"; }
base_step()  { grep -q 'check-dockerfile-base.sh' "$W"; }
local_gate() { grep -Eq 'trivy-gate-test:vulnerable \(test image\) \| [1-9]' "$D/trivy-local-test.md"; }
no_static()  { ! git grep -qEi 'aws-access-key-id|aws-secret-access-key|AWS_ACCESS_KEY|AWS_SECRET_ACCESS|AKIA[0-9A-Z]{16}' -- .github/workflows; }
no_gh_aws()  { ! gh secret list | grep -Eiq 'AWS_ACCESS|AWS_SECRET|ACCESS_KEY|SECRET_KEY'; }
immutable()  { [ "$(aws ecr describe-repositories --repository-names "$ECR_REPO" --query 'repositories[0].imageTagMutability' --output text)" = IMMUTABLE ]; }
one_push()   { [ "$(grep -c 'docker push' "$W")" = 1 ]; }
tag_guard()  { grep -qF '^[0-9a-f]{40}$' "$W"; }
needs_gate() { grep -q 'needs: build-scan' "$W"; }
no_latest()  { ! git grep -q -e ':latest' -e '--all-tags' -- .github/workflows; }
oidc_doc()   { complete "$D/oidc-failure-test.md" && grep -q 'refs/heads/master' "$D/oidc-failure-test.md" && grep -q '^## Diagnosis' "$D/oidc-failure-test.md" && grep -q '^## Fix' "$D/oidc-failure-test.md" && grep -q '^## Recovery' "$D/oidc-failure-test.md"; }
oidc_rerun() { grep -q '^## Negative test re-runs' "$D/must-validation-checklist.md" && grep -q '^### O:' "$D/must-validation-checklist.md"; }
vuln_doc()   { complete "$D/trivy-no-push-test.md" && grep -q 'ImageNotFound' "$D/trivy-no-push-test.md" && grep -q 'identical to before' "$D/trivy-no-push-test.md"; }
vuln_rerun() { grep -q '^### V:' "$D/must-validation-checklist.md"; }
absent_all() { [ -n "$ABSENT" ] || return 1; local s o; for s in $ABSENT; do
                 o=$(aws ecr describe-images --repository-name "$ECR_REPO" --image-ids imageTag="$s" 2>&1); grep -q ImageNotFoundException <<<"$o" || return 1; done; }
vault_doc()  { complete "$D/vault-runtime-validation.md" && grep -q 'RESULT: 30 PASS / 0 FAIL' "$D/vault-runtime-validation.md"; }
oss_notes()  { local n; for n in 1 2 3; do f="$D/oss-week-$n.md"; [ -s "$f" ] && grep -q '^## Project' "$f" && grep -q '^## Technical insight' "$f" && grep -q '^## Potential contribution' "$f" && ! grep -q '<FILL' "$f" || return 1; done; }
shortlist_live() { local url slug num; url=$(grep -m1 -E '^- Issue URL: https://github.com/' "$D/good-first-issue-shortlist.md" | sed 's/^- Issue URL: //' | tr -d '\r')
                   slug=$(sed -E 's#https://github.com/([^/]+/[^/]+)/issues/[0-9]+#\1#' <<<"$url")
                   num=$(sed -E 's#.*/issues/([0-9]+)#\1#' <<<"$url")
                   [ -n "$slug" ] && [ -n "$num" ] && scripts/vet-issue.sh "$slug" "$num" | grep -q ' / 0 FAIL'; }
tree_clean() { ! git grep -qEI "$PV"; }
hist_clean() { [ -z "$(git log --all --oneline -G"$PV")" ]; }
no_ids()     { ! grep -rEq '\b[0-9]{12}\b' "$D" secrets; }

echo "== G1 Actions pinned to verified 40-character SHAs"
sub "1.1 every uses: line is a recorded 40-char SHA" scripts/check-action-pins.sh
chk "1.2 action-pins.md: all rows recorded, browser checks done" pins_doc
echo "== G2 Local Docker build uses python:3.x-slim"
sub "2.1 Dockerfile FROM lines are python:3.x-slim" scripts/check-dockerfile-base.sh ./Dockerfile
chk "2.2 workflow asserts the base image before building" base_step
echo "== G3 Trivy fails closed on CRITICAL,HIGH before AWS and ECR"
sub "3.1 workflow audit (exit-code 1, CRITICAL,HIGH, before upload and publish, no AWS in build-scan)" scripts/audit-workflows.py
chk "3.2 Day 5 local gate: vulnerable image exited non-zero" local_gate
chk "3.3 Day 10 no-push test document complete" vuln_doc
echo "== G4 AWS OIDC restricted by sub and aud; no static AWS keys"
sub "4.1 live IAM trust: exact aud and sub, one repo, no wildcards" env ROLE_NAME="$ROLE_NAME" ECR_REPO="$ECR_REPO" GH_REPO="$GH_REPO" scripts/verify-oidc-trust.sh
chk "4.2 no static AWS credential names in workflows" no_static
chk "4.3 no AWS-style secrets in GitHub" no_gh_aws
echo "== G5 ECR push uses the immutable commit-SHA tag, only after the scan passes"
chk "5.1 ECR repository tags are IMMUTABLE" immutable
chk "5.2 exactly one docker push in the workflow" one_push
chk "5.3 push guarded to a 40-char SHA tag" tag_guard
chk "5.4 publish needs build-scan" needs_gate
chk "5.5 no latest tag and no --all-tags" no_latest
sub "5.6 ECR review: one tag each, explained by successful runs, on main, nothing for failed runs" env ABSENT_SHAS="$ABSENT" scripts/review-ecr.py
echo "== G6 OIDC mismatch test diagnosed, fixed, documented"
chk "6.1 Day 8 document complete (diagnosis, fix, recovery)" oidc_doc
chk "6.2 Day 17 re-run recorded" oidc_rerun
echo "== G7 Vulnerable-image test fails at Trivy and proves no ECR push"
chk "7.1 Day 10 evidence includes ECR not-found and unchanged digest set" vuln_doc
chk "7.2 Day 17 re-run recorded" vuln_rerun
chk "7.3 every never-pushed commit has no image in ECR (live)" absent_all
echo "== G8 Vault in local kind with Kubernetes Auth retrieves a runtime secret without logging it"
sub "8.1 Kubernetes Auth: role, policy, login enforcement (live)" scripts/verify-vault-k8s-auth.sh
sub "8.2 runtime: app reads the secret; value absent from logs, env, spec, Git (live)" scripts/verify-vault-runtime.sh
chk "8.3 validation document complete, 30/30 recorded" vault_doc
echo "== G9 OSS sessions and good-first-issue shortlist"
chk "9.1 OSS notes for sessions 1-3 complete" oss_notes
chk "9.2 shortlisted issue is open, unassigned, unlinked (live)" shortlist_live
[ -s "$D/oss-week-4.md" ] && info "oss-week-4.md present" || info "oss-week-4.md not present: Session 4 is scheduled for Day 21 (gate 9 stays PARTIAL until then)"
echo "== H Repository hygiene"
chk "H.1 no credential-shaped strings in the current tree" tree_clean
chk "H.2 no credential-shaped strings in any history" hist_clean
chk "H.3 no 12-digit numbers in docs or secrets" no_ids
echo "RESULT: ${npass} PASS / ${nfail} FAIL"
[ "$nfail" -eq 0 ]

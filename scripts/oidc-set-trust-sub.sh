#!/usr/bin/env bash
# Usage: ROLE_NAME=... [GH_REPO=owner/repo] [ALLOW_BREAK=yes] scripts/oidc-set-trust-sub.sh [SUB]
# No argument  -> applies the canonical trust policy (main branch only) = RESTORE.
# With SUB     -> applies a deliberately wrong exact sub. Requires ALLOW_BREAK=yes. Wildcards refused.
set -euo pipefail
: "${ROLE_NAME:?set ROLE_NAME}"
GH_REPO=${GH_REPO:-tanayjdev/k8s-flask-devops-capstone}
HOST=token.actions.githubusercontent.com
tmpl=docs/december-2026/iam/oidc-trust-policy.sanitized.json
sub_prefix=$(gh api "repos/${GH_REPO}/actions/oidc/customization/sub" --jq .sub_claim_prefix 2>/dev/null || echo "repo:${GH_REPO}")
canonical="${sub_prefix}:ref:refs/heads/main"
sub=${1:-$canonical}

if [ "$sub" != "$canonical" ] && [ "${ALLOW_BREAK:-}" != yes ]; then
  echo "refusing: non-canonical sub requires ALLOW_BREAK=yes (controlled test only)"; exit 2
fi
case "$sub" in
  *'*'*|*'?'*) echo "refusing: wildcard characters are never allowed in sub"; exit 2 ;;
esac
[ -f "$tmpl" ] || { echo "template not found: $tmpl (run from the repo root)"; exit 1; }

acct=$(aws sts get-caller-identity --query Account --output text)
out=$(mktemp); trap 'rm -f "$out"' EXIT
jq --arg a "$acct" --arg h "$HOST" --arg s "$sub" '
  (.Statement[0].Principal.Federated |= sub("<AWS_ACCOUNT_ID>"; $a)) |
  (.Statement[0].Condition.StringEquals[$h+":sub"] = $s)' "$tmpl" > "$out"

aws iam update-assume-role-policy --role-name "$ROLE_NAME" --policy-document "file://$out"
echo "trust sub now: $sub"

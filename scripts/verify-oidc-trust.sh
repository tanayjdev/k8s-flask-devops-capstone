#!/usr/bin/env bash
# Usage: ROLE_NAME=... ECR_REPO=... [GH_REPO=owner/repo] scripts/verify-oidc-trust.sh
# Reads the LIVE IAM role and checks trust and permissions. Prints no account IDs.
set -uo pipefail
: "${ROLE_NAME:?set ROLE_NAME}" "${ECR_REPO:?set ECR_REPO}"
GH_REPO=${GH_REPO:-tanayjdev/k8s-flask-devops-capstone}
HOST=token.actions.githubusercontent.com
SUB_PREFIX=$(gh api "repos/${GH_REPO}/actions/oidc/customization/sub" --jq .sub_claim_prefix 2>/dev/null || echo "repo:${GH_REPO}")
EXPECTED_SUB="${SUB_PREFIX}:ref:refs/heads/main"
rc=0; npass=0; nfail=0
pass() { echo "PASS  $1"; npass=$((npass+1)); }
fail() { echo "FAIL  $1"; nfail=$((nfail+1)); rc=1; }
t()   { local n=$1; shift; if "$@" >/dev/null 2>&1; then pass "$n"; else fail "$n"; fi; }
chk() { if eval "$2" >/dev/null 2>&1; then pass "$1"; else fail "$1"; fi; }

trust=$(aws iam get-role --role-name "$ROLE_NAME" --query 'Role.AssumeRolePolicyDocument' --output json) \
  || { echo "FAIL  cannot read role $ROLE_NAME"; exit 1; }
pol=$(aws iam get-role-policy --role-name "$ROLE_NAME" --policy-name ecr-push-flask-capstone \
      --query PolicyDocument --output json) || { echo "FAIL  cannot read inline policy"; exit 1; }
tj() { echo "$trust" | jq -e "$@"; }
pj() { echo "$pol"   | jq -e "$@"; }

echo "--- trust policy ---"
t "trust: exactly one statement"                tj '(.Statement|length)==1'
t "trust: Allow + AssumeRoleWithWebIdentity"    tj '.Statement[0].Effect=="Allow" and .Statement[0].Action=="sts:AssumeRoleWithWebIdentity"'
t "trust: principal is only the GitHub provider" tj --arg h "$HOST" '(.Statement[0].Principal|keys)==["Federated"] and (.Statement[0].Principal.Federated|endswith("oidc-provider/"+$h))'
t "trust: only the StringEquals operator"       tj '(.Statement[0].Condition|keys)==["StringEquals"]'
t "trust: conditions are exactly aud and sub"   tj --arg h "$HOST" '(.Statement[0].Condition.StringEquals|keys|sort)==([$h+":aud",$h+":sub"]|sort)'
t "trust: aud is exactly sts.amazonaws.com"     tj --arg h "$HOST" '.Statement[0].Condition.StringEquals[$h+":aud"]=="sts.amazonaws.com"'
t "trust: sub is exactly the main-branch subject" tj --arg h "$HOST" --arg s "$EXPECTED_SUB" '.Statement[0].Condition.StringEquals[$h+":sub"]==$s'
t "trust: sub contains no wildcard characters"  tj --arg h "$HOST" '.Statement[0].Condition.StringEquals[$h+":sub"]|(contains("*") or contains("?"))|not'

echo "--- permissions ---"
chk "no managed policies attached"  '[ "$(aws iam list-attached-role-policies --role-name "$ROLE_NAME" --query "length(AttachedPolicies)" --output text)" = 0 ]'
chk "exactly one inline policy"     '[ "$(aws iam list-role-policies --role-name "$ROLE_NAME" --query "length(PolicyNames)" --output text)" = 1 ]'
t "policy: no wildcard actions"     pj '[.Statement[].Action]|flatten|map(select(contains("*")))|length==0'
t 'policy: Resource "*" only for GetAuthorizationToken' pj '[.Statement[]|select(.Resource=="*")|.Action]|flatten==["ecr:GetAuthorizationToken"]'
t "policy: all other statements scoped to the one repo" pj --arg r "$ECR_REPO" '[.Statement[]|select(.Resource!="*")|.Resource] as $x | ($x|length)>=1 and ($x|all(type=="string" and endswith(":repository/"+$r)))'

echo "--- IAM policy simulation ---"
role_arn=$(aws iam get-role --role-name "$ROLE_NAME" --query Role.Arn --output text)
repo_arn=$(aws ecr describe-repositories --repository-names "$ECR_REPO" --query 'repositories[0].repositoryArn' --output text 2>/dev/null || true)
if [ -z "$repo_arn" ] || [ "$repo_arn" = "None" ]; then
  acct=$(aws sts get-caller-identity --query Account --output text)
  reg=$(aws configure get region || echo "ap-south-1")
  repo_arn="arn:aws:ecr:${reg}:${acct}:repository/${ECR_REPO}"
fi
other_arn="${repo_arn%/*}/oidc-verify-nonexistent-repo"
sim() { local res=$1; shift
  aws iam simulate-principal-policy --policy-source-arn "$role_arn" --resource-arns "$res" \
    --action-names "$@" --query 'EvaluationResults[].EvalDecision' --output text; }
push5=$(sim "$repo_arn" ecr:BatchCheckLayerAvailability ecr:InitiateLayerUpload ecr:UploadLayerPart ecr:CompleteLayerUpload ecr:PutImage)
auth=$(sim '*' ecr:GetAuthorizationToken)
destr=$(sim "$repo_arn" ecr:DeleteRepository ecr:BatchDeleteImage ecr:SetRepositoryPolicy)
other=$(sim "$other_arn" ecr:PutImage)
chk "sim: 5 push actions allowed on the repo"        '[ "$(tr "\t" "\n" <<<"$push5" | grep -cx allowed)" -eq 5 ]'
chk "sim: GetAuthorizationToken allowed"             '[ "$auth" = allowed ]'
chk "sim: delete / policy-change actions denied"     '[ -n "$destr" ] && ! grep -qw allowed <<<"$destr"'
chk "sim: PutImage denied on any other repository"   '[ -n "$other" ] && ! grep -qw allowed <<<"$other"'

echo "RESULT: ${npass} PASS / ${nfail} FAIL"
exit "$rc"

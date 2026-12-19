#!/usr/bin/env bash
set -uo pipefail
: "${ROLE_NAME:?}" "${ECR_REPO:?}"
npass=0; nfail=0
ok()  { echo "PASS  $1"; npass=$((npass+1)); }
bad() { echo "FAIL  $1"; nfail=$((nfail+1)); }
chk() { if eval "$2" >/dev/null 2>&1; then ok "$1"; else bad "$1"; fi; }
pol=$(aws iam get-role-policy --role-name "$ROLE_NAME" --policy-name ecr-push-flask-capstone --query PolicyDocument --output json) || { echo "FAIL  cannot read inline policy"; exit 1; }
trust=$(aws iam get-role --role-name "$ROLE_NAME" --query 'Role.AssumeRolePolicyDocument' --output json) || exit 1
EXPECTED='["ecr:BatchCheckLayerAvailability","ecr:BatchGetImage","ecr:CompleteLayerUpload","ecr:GetAuthorizationToken","ecr:GetDownloadUrlForLayer","ecr:InitiateLayerUpload","ecr:PutImage","ecr:UploadLayerPart"]'
pj() { jq -e "$@" <<<"$pol"; }
trust_aud() { jq -e '.Statement[0].Condition.StringEquals["token.actions.githubusercontent.com:aud"]=="sts.amazonaws.com"' <<<"$trust"; }
chk "policy: exactly three statements"                                  'pj "(.Statement|length)==3"'
chk "policy: statements are auth, push, read-for-signing"               'pj "[.Statement[].Sid]|sort==[\"EcrAuthToken\",\"EcrPushSingleRepo\",\"EcrReadSingleRepoForSigning\"]"'
chk "policy: allowed actions are exactly the expected eight"            'pj --argjson e "$EXPECTED" "[.Statement[].Action]|flatten|sort==\$e"'
chk "policy: read statement is scoped to the one repository"            'pj --arg r "$ECR_REPO" ".Statement[]|select(.Sid==\"EcrReadSingleRepoForSigning\")|(.Resource|type==\"string\") and (.Resource|endswith(\":repository/\"+\$r))"'
chk "trust: audience is still only sts.amazonaws.com"                   trust_aud
role_arn=$(aws iam get-role --role-name "$ROLE_NAME" --query Role.Arn --output text)
repo_arn=$(aws ecr describe-repositories --repository-names "$ECR_REPO" --query 'repositories[0].repositoryArn' --output text)
other_arn="${repo_arn%/*}/oidc-verify-nonexistent-repo"
sim() { local res=$1; shift
  aws iam simulate-principal-policy --policy-source-arn "$role_arn" --resource-arns "$res" --action-names "$@" --query 'EvaluationResults[].EvalDecision' --output text; }
read_ok=$(sim "$repo_arn" ecr:BatchGetImage ecr:GetDownloadUrlForLayer)
read_other=$(sim "$other_arn" ecr:BatchGetImage ecr:GetDownloadUrlForLayer)
admin=$(sim "$repo_arn" ecr:DeleteRepository ecr:BatchDeleteImage ecr:SetRepositoryPolicy ecr:PutLifecyclePolicy)
listing=$(sim "$repo_arn" ecr:DescribeImages ecr:ListImages)
chk "sim: both read actions allowed on the repository"                  '[ "$(tr "\t" "\n" <<<"$read_ok" | grep -cx allowed)" -eq 2 ]'
chk "sim: both read actions denied on any other repository"             '[ -n "$read_other" ] && ! grep -qw allowed <<<"$read_other"'
chk "sim: delete and policy-change actions denied"                      '[ -n "$admin" ] && ! grep -qw allowed <<<"$admin"'
chk "sim: image listing denied (CI cannot enumerate the registry)"      '[ -n "$listing" ] && ! grep -qw allowed <<<"$listing"'
echo "RESULT: ${npass} PASS / ${nfail} FAIL"
[ "$nfail" -eq 0 ]

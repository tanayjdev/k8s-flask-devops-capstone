]633;E;cat <<EOF\x0a# IAM OIDC Trust for GitHub Actions (Sanitized)\x0a\x0aDate (UTC): $(date -u +%Y-%m-%d)\x0aRepository: ${GH_REPO}\x0aRole name: ${ROLE_NAME}\x0aRegion: ${AWS_REGION_REC}\x0aECR repository: ${ECR_REPO}\x0aAccount ID: <AWS_ACCOUNT_ID redacted>\x0a\x0a## Purpose\x0aLets the publish job of devsecops-ci.yml obtain short-lived AWS credentials through GitHub OIDC so it can push one image tag to one ECR repository. No static AWS keys exist for this pipeline. See ci-design.md section 7.\x0a\x0a## Provider\x0a- URL: https://${PROVIDER_HOST}\x0a- Client ID (audience): sts.amazonaws.com\x0a\x0a## Token claims this design depends on (default GitHub subject format)\x0a| Claim | Value for a push to main | Matched by |\x0a|-------|--------------------------|------------|\x0a| aud | sts.amazonaws.com | StringEquals (exact) |\x0a| sub | repo:${GH_REPO}:ref:refs/heads/main | StringEquals (exact, no wildcard) |\x0a\x0aOther events produce other subjects and are therefore denied: pull_request runs, other branches, tags, and environment-scoped jobs.\x0a\x0a## Trust policy (who may assume the role)\x0aEOF\x0a;a9e30b62-1969-4f3d-a979-c6dd0cad7eb2]633;C# IAM OIDC Trust for GitHub Actions (Sanitized)

Date (UTC): 2026-12-08
Repository: tanayjdev/k8s-flask-devops-capstone
Role name: github-actions-ecr-push-flask-capstone
Region: ap-south-1
ECR repository: k8s-flask-devops-capstone
Account ID: <AWS_ACCOUNT_ID redacted>

## Purpose
Lets the publish job of devsecops-ci.yml obtain short-lived AWS credentials through GitHub OIDC so it can push one image tag to one ECR repository. No static AWS keys exist for this pipeline. See ci-design.md section 7.

## Provider
- URL: https://token.actions.githubusercontent.com
- Client ID (audience): sts.amazonaws.com

## Token claims this design depends on (default GitHub subject format)
| Claim | Value for a push to main | Matched by |
|-------|--------------------------|------------|
| aud | sts.amazonaws.com | StringEquals (exact) |
| sub | repo:tanayjdev/k8s-flask-devops-capstone:ref:refs/heads/main | StringEquals (exact, no wildcard) |

Other events produce other subjects and are therefore denied: pull_request runs, other branches, tags, and environment-scoped jobs.

## Trust policy (who may assume the role)
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "GitHubActionsOidcMainOnly",
      "Effect": "Allow",
      "Principal": {
        "Federated": "arn:aws:iam::<AWS_ACCOUNT_ID>:oidc-provider/token.actions.githubusercontent.com"
      },
      "Action": "sts:AssumeRoleWithWebIdentity",
      "Condition": {
        "StringEquals": {
          "token.actions.githubusercontent.com:aud": "sts.amazonaws.com",
          "token.actions.githubusercontent.com:sub": "repo:tanayjdev/k8s-flask-devops-capstone:ref:refs/heads/main"
        }
      }
    }
  ]
}
```

## Permissions policy (what the role can do)
Inline policy: ecr-push-flask-capstone
```json
{
  "Version": "2012-10-17",
  "Statement": [
    {
      "Sid": "EcrAuthToken",
      "Effect": "Allow",
      "Action": "ecr:GetAuthorizationToken",
      "Resource": "*"
    },
    {
      "Sid": "EcrPushSingleRepo",
      "Effect": "Allow",
      "Action": [
        "ecr:BatchCheckLayerAvailability",
        "ecr:InitiateLayerUpload",
        "ecr:UploadLayerPart",
        "ecr:CompleteLayerUpload",
        "ecr:PutImage"
      ],
      "Resource": "arn:aws:ecr:ap-south-1:<AWS_ACCOUNT_ID>:repository/k8s-flask-devops-capstone"
    }
  ]
}
```

## Design notes
- ecr:GetAuthorizationToken does not support resource-level scoping, so Resource "*" is required for that one action. The token it returns can only do what the role is permitted to do.
- No ecr:*, no delete actions, no repository-policy actions, no other repositories.
- Session duration capped at 3600 seconds.
- Additional read actions needed later for digest resolution and Cosign verification (Days 19-20) will be added then, individually and recorded.

## Verification (live role, scripts/verify-oidc-trust.sh)
Run at (UTC): 2026-12-08T13:15Z
```text
--- trust policy ---
PASS  trust: exactly one statement
PASS  trust: Allow + AssumeRoleWithWebIdentity
PASS  trust: principal is only the GitHub provider
PASS  trust: only the StringEquals operator
PASS  trust: conditions are exactly aud and sub
PASS  trust: aud is exactly sts.amazonaws.com
PASS  trust: sub is exactly the main-branch subject
PASS  trust: sub contains no wildcard characters
--- permissions ---
PASS  no managed policies attached
PASS  exactly one inline policy
PASS  policy: no wildcard actions
PASS  policy: Resource "*" only for GetAuthorizationToken
PASS  policy: all other statements scoped to the one repo
--- IAM policy simulation ---
PASS  sim: 5 push actions allowed on the repo
PASS  sim: GetAuthorizationToken allowed
PASS  sim: delete / policy-change actions denied
PASS  sim: PutImage denied on any other repository
RESULT: 17 PASS / 0 FAIL
```

## What this does NOT prove yet
- That a real workflow run can assume the role (Day 7).
- That a wrong subject is rejected (Day 8).

## Change log
- 2026-12-19 (Day 19): added statement EcrReadSingleRepoForSigning (ecr:BatchGetImage, ecr:GetDownloadUrlForLayer on the one repository) so the publish job can read before it signs. Trust policy unchanged. See cosign-signing-stage.md.

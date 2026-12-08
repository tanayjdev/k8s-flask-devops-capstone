# ECR Push Evidence (Day 7)

## Baseline (before first CI push)
- Captured (UTC): 2026-12-08T13:24Z
- ECR repository: k8s-flask-devops-capstone
- Region: ap-south-1
- Tag mutability set to: IMMUTABLE
- Images in repository before first push: 0

## First gated push (workflow run on main)
- Run: https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/48070487293 (attempt 2 after immutable OIDC sub update)
- Commit and ECR tag (identical): 19aaf82fa7b8237d6c4a2fbb92cb740eaef783b4
- ECR image digest: sha256:25d2bf45ecb10b24e8d809ca4e3b28cb776a76450481139957aaa1325eff32b2
- Tags on that image: exactly one (the commit SHA)
- Images in repository after: 1 (before: 0)
- Jobs: build-scan success, publish success; all publish steps success
- Authentication: GitHub OIDC (immutable subject format) to role github-actions-ecr-push-flask-capstone; no static AWS keys; session 900 seconds
- Account ID and registry hostname: not recorded (redacted)

## Not yet proven
- A wrong sub is rejected and blocks login and push (Day 8)
- A Trivy failure leaves ECR untouched (Day 10)

#!/usr/bin/env bash
set -uo pipefail
: "${GH_REPO:?}" "${ECR_REPO:?}"
out=${1:-/tmp/dec-exit/inventory.tsv}; mkdir -p "$(dirname "$out")"
command -v cosign >/dev/null || { echo "cosign not found"; exit 2; }
REG_URI=$(aws ecr describe-repositories --repository-names "$ECR_REPO" --query 'repositories[0].repositoryUri' --output text) || exit 2
DOCKER_CONFIG=$(mktemp -d); export DOCKER_CONFIG; trap 'rm -rf "$DOCKER_CONFIG"' EXIT
aws ecr get-login-password 2>/dev/null | docker login --username AWS --password-stdin "${REG_URI%%/*}" >/dev/null 2>&1 || { echo "registry login failed"; exit 2; }
IDENT="https://github.com/${GH_REPO}/.github/workflows/devsecops-ci.yml@refs/heads/main"; ISS=https://token.actions.githubusercontent.com
INFRA='dial tcp|i/o timeout|no such host|connection refused|TLS handshake|toomanyrequests|AccessDenied|UNAUTHORIZED|DENIED|status code 40[13]|status code 429|status code 50[0-9]'
: > "$out"; n=0; s=0; u=0; e=0; o=0
while IFS=$'\t' read -r pushed digest tag; do
  [[ "$tag" =~ ^[0-9a-f]{40}$ ]] || { o=$((o+1)); continue; }
  n=$((n+1))
  err=$(cosign verify --certificate-identity "$IDENT" --certificate-oidc-issuer "$ISS" --certificate-github-workflow-sha "$tag" "${REG_URI}@${digest}" 2>&1 >/dev/null); rc=$?
  if   [ "$rc" -eq 0 ]; then st=signed;   s=$((s+1))
  elif grep -qE "$INFRA" <<<"$err"; then st=error;    e=$((e+1))
  else st=unsigned; u=$((u+1)); fi
  printf '%s\t%s\t%s\t%s\n' "$pushed" "$tag" "$digest" "$st" >> "$out"
done < <(aws ecr describe-images --repository-name "$ECR_REPO" --query 'sort_by(imageDetails,&imagePushedAt)[].[imagePushedAt,imageDigest,imageTags[0]]' --output text)
echo "INVENTORY commit_images=${n} signed=${s} unsigned=${u} error=${e} other_objects=${o} (signature artifacts and non-commit tags)"
[ "$e" -eq 0 ]

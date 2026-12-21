#!/usr/bin/env bash
# Usage: scripts/release-evidence.sh SBOM_DIR OUT_DIR
set -euo pipefail
sbom=${1:?usage: $0 SBOM_DIR OUT_DIR}; out=${2:?usage: $0 SBOM_DIR OUT_DIR}
here=$(cd "$(dirname "$0")" && pwd)
fail() { echo "FAIL: $1" >&2; exit 1; }
for v in PUBLISHED_DIGEST PUBLISHED_IMAGE_ID BOUND_VIA SIGN_LOG_INDEX CI_VERIFIED GITHUB_SHA GITHUB_RUN_ID GITHUB_REPOSITORY; do
  [ -n "${!v:-}" ] || fail "$v is empty (did the publish job finish and expose its outputs?)"
done
[[ "$PUBLISHED_DIGEST" =~ ^sha256:[0-9a-f]{64}$ ]]   || fail "PUBLISHED_DIGEST is not a sha256 digest"
[[ "$PUBLISHED_IMAGE_ID" =~ ^sha256:[0-9a-f]{64}$ ]] || fail "PUBLISHED_IMAGE_ID is not sha256:<64 hex>"
[[ "$BOUND_VIA" =~ ^(manifest-digest|config-digest)$ ]] || fail "BOUND_VIA must be manifest-digest or config-digest"
[[ "$SIGN_LOG_INDEX" =~ ^([0-9]+|none)$ ]]           || fail "SIGN_LOG_INDEX must be a number or none"
[ "$CI_VERIFIED" = true ]                             || fail "the signature was not verified in CI"
[[ "$GITHUB_SHA" =~ ^[0-9a-f]{40}$ ]]                || fail "GITHUB_SHA is not a 40-character commit"
[[ "$GITHUB_RUN_ID" =~ ^[0-9]+$ ]]                   || fail "GITHUB_RUN_ID is not numeric"
[[ "$GITHUB_REPOSITORY" =~ ^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$ ]] || fail "GITHUB_REPOSITORY is malformed"
for t in jq sha256sum; do command -v "$t" >/dev/null || fail "$t not found"; done

work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
printf '%s\n' "$PUBLISHED_IMAGE_ID" > "$work/image-id.txt"
"$here/sbom-check.sh" "$sbom" "$work/image-id.txt" > "$work/check.txt" 2>&1 \
  || { cat "$work/check.txt" >&2; fail "the SBOM does not validate against the published image ID"; }
check_result=$(tail -1 "$work/check.txt")

identity="https://github.com/${GITHUB_REPOSITORY}/.github/workflows/devsecops-ci.yml@refs/heads/main"
rm -rf "$out"; mkdir -p "$out"
jq -n \
  --arg repo "$GITHUB_REPOSITORY" --arg commit "$GITHUB_SHA" --arg run "$GITHUB_RUN_ID" \
  --arg url "${GITHUB_SERVER_URL:-https://github.com}/${GITHUB_REPOSITORY}/actions/runs/${GITHUB_RUN_ID}" \
  --arg digest "$PUBLISHED_DIGEST" --arg id "$PUBLISHED_IMAGE_ID" --arg via "$BOUND_VIA" \
  --arg sbomsha "$(sha256sum "$sbom/sbom.spdx.json" | cut -d' ' -f1)" \
  --arg bindsha "$(sha256sum "$sbom/sbom-binding.json" | cut -d' ' -f1)" \
  --slurpfile bind "$sbom/sbom-binding.json" \
  --arg idx "$SIGN_LOG_INDEX" --arg ident "$identity" --arg check "$check_result" --arg ts "$(date -u +%Y-%m-%dT%H:%M:%SZ)" '
  {schema: "devsecops-release-evidence/1", repository: $repo, commit: $commit, run_id: $run, run_url: $url,
   image: {ecr_tag: $commit, ecr_digest: $digest, image_id: $id, manifest_bound_via: $via},
   sbom: {format: "spdx-json", spdx_version: $bind[0].spdx_version, sha256: $sbomsha, binding_sha256: $bindsha,
          package_count: $bind[0].package_count, syft_image: $bind[0].syft_image, syft_version: $bind[0].syft_version,
          recorded_image_id: $bind[0].recorded_image_id, matched_on: $bind[0].matched_on, check_result: $check},
   signature: {signed: true, verified_in_ci: true, transparency_log_index: $idx, certificate_identity: $ident,
               issuer: "https://token.actions.githubusercontent.com"},
   chain: ["image ID recorded before the Trivy scan",
           "SBOM source identity equals that image ID",
           "publish loaded the same image ID before any AWS call",
           "pushed manifest bound to that image ID before signing",
           "exact digest signed and the signature verified in CI"],
   generated_at: $ts}' > "$out/release-evidence.json"
( cd "$out" && sha256sum release-evidence.json > SHA256SUMS )
echo "evidence record written: commit ${GITHUB_SHA:0:12}, digest ${PUBLISHED_DIGEST:0:19}..., $(jq .sbom.package_count "$out/release-evidence.json") SBOM packages"
{
  echo "### Release evidence"
  echo "- commit: ${GITHUB_SHA}"
  echo "- ECR digest: ${PUBLISHED_DIGEST}"
  echo "- image ID (bound via ${BOUND_VIA}): ${PUBLISHED_IMAGE_ID}"
  echo "- SBOM check: ${check_result}"
  echo "- signature verified in CI; transparency log index: ${SIGN_LOG_INDEX}"
} >> "${GITHUB_STEP_SUMMARY:-/dev/null}"

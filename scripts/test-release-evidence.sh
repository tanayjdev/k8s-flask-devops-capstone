#!/usr/bin/env bash
set -uo pipefail
S=docs/december-2026/sbom
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
mkdir -p "$T/sbom"
if [ -f "$S/sbom.spdx.json" ]; then
  cp "$S/sbom.spdx.json" "$S/sbom-binding.json" "$S/SHA256SUMS" "$T/sbom/"
elif [ -f "$S/sbom.spdx.json.gz" ]; then
  gunzip -c "$S/sbom.spdx.json.gz" > "$T/sbom/sbom.spdx.json"; cp "$S/sbom-binding.json" "$T/sbom/"
  ( cd "$T/sbom" && sha256sum sbom.spdx.json sbom-binding.json > SHA256SUMS )
else echo "FAIL  no committed SBOM in $S"; exit 2; fi
ID=$(jq -r .recorded_image_id "$T/sbom/sbom-binding.json")
D="sha256:$(printf '%064d' 1)"; C="$(printf '%040d' 2)"; R=scripts/release-evidence.sh
npass=0; nfail=0
ok()  { echo "PASS  $1"; npass=$((npass+1)); }
bad() { echo "FAIL  $1"; nfail=$((nfail+1)); }
chk() { local n=$1; shift; if "$@" >/dev/null 2>&1; then ok "$n"; else bad "$n"; fi; }
rej() { local n=$1; shift; if "$@" >/dev/null 2>&1; then bad "$n (was ACCEPTED)"; else ok "$n"; fi; }
base() { env PUBLISHED_DIGEST="$D" PUBLISHED_IMAGE_ID="$ID" BOUND_VIA=config-digest SIGN_LOG_INDEX=12345 CI_VERIFIED=true \
             GITHUB_SHA="$C" GITHUB_RUN_ID=1 GITHUB_REPOSITORY=owner/repo "$@"; }

chk "T1  valid inputs produce an evidence record"                  base $R "$T/sbom" "$T/out1"
chk "T2  the record carries commit, digest, image ID and SBOM data" jq -e --arg id "$ID" --arg d "$D" --arg c "$C" \
      '.image.image_id==$id and .image.ecr_digest==$d and .commit==$c and .sbom.package_count>0 and .signature.verified_in_ci==true and .signature.transparency_log_index=="12345"' "$T/out1/release-evidence.json"
chk "T3  the record's SHA256SUMS verifies"                         bash -c 'cd "$1" && sha256sum -c --quiet SHA256SUMS' _ "$T/out1"
rej "T4  an image ID different from the SBOM's is rejected"        base PUBLISHED_IMAGE_ID="sha256:$(printf '%064d' 0)" $R "$T/sbom" "$T/out2"
rej "T5  an unverified signature is rejected"                      base CI_VERIFIED=false $R "$T/sbom" "$T/out3"
rej "T6  a malformed digest is rejected"                           base PUBLISHED_DIGEST=sha256:abc $R "$T/sbom" "$T/out4"
rej "T7  an invalid binding method is rejected"                    base BOUND_VIA=none $R "$T/sbom" "$T/out5"
mkdir -p "$T/bad"; cp "$T/sbom/"* "$T/bad/"; jq 'del(.packages)' "$T/sbom/sbom.spdx.json" > "$T/bad/sbom.spdx.json"
rej "T8  a tampered SBOM is rejected"                              base $R "$T/bad" "$T/out6"
rej "T9  a missing publish output is rejected"                     base SIGN_LOG_INDEX= $R "$T/sbom" "$T/out7"
chk "T10 every rejected run left no evidence directory"            bash -c '[ ! -e "$1/out2" ] && [ ! -e "$1/out3" ] && [ ! -e "$1/out4" ] && [ ! -e "$1/out5" ] && [ ! -e "$1/out6" ] && [ ! -e "$1/out7" ]' _ "$T"
echo "RESULT: ${npass} PASS / ${nfail} FAIL"
[ "$nfail" -eq 0 ]

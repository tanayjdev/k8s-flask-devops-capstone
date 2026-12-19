#!/usr/bin/env bash
set -euo pipefail
tar_path=${1:?usage: $0 IMAGE_TAR IMAGE_ID_FILE OUT_DIR}; id_file=${2:?}; out=${3:?}
: "${SYFT_IMAGE:?set SYFT_IMAGE (pinned by digest)}"
[[ "$SYFT_IMAGE" =~ ^[a-z0-9][a-z0-9./_-]*@sha256:[0-9a-f]{64}$ ]] \
  || { echo "FAIL: SYFT_IMAGE must be pinned by sha256 digest (got a tag or an unsafe form)"; exit 1; }
[ -s "$tar_path" ] || { echo "FAIL: image tarball missing or empty: $tar_path"; exit 1; }
[ -s "$id_file" ]  || { echo "FAIL: recorded image ID file missing or empty: $id_file"; exit 1; }
recorded=$(tr -d '[:space:]' < "$id_file")
[[ "$recorded" =~ ^sha256:[0-9a-f]{64}$ ]] || { echo "FAIL: recorded image ID is not sha256:<64 hex>"; exit 1; }
for t in docker jq sha256sum; do command -v "$t" >/dev/null || { echo "FAIL: $t not found"; exit 1; }; done

rm -rf "$out"; mkdir -p "$out"
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
in_dir=$(cd "$(dirname "$tar_path")" && pwd); in_name=$(basename "$tar_path")

docker pull -q "$SYFT_IMAGE" >/dev/null
syft_version=$(docker run --rm --network none "$SYFT_IMAGE" version 2>/dev/null | awk '/^Version:/ {print $2; exit}')
syft_version=${syft_version:-unknown}

docker run --rm --network none --read-only --tmpfs /tmp:rw,mode=1777 \
  --cap-drop ALL --security-opt no-new-privileges -u "$(id -u):$(id -g)" \
  -e HOME=/tmp -e XDG_CACHE_HOME=/tmp/.cache -e SYFT_CHECK_FOR_APP_UPDATE=false \
  -v "$in_dir:/in:ro" -v "$work:/out" \
  "$SYFT_IMAGE" "docker-archive:/in/$in_name" \
  -o spdx-json=/out/sbom.spdx.json -o json=/out/sbom.syft.json -q
[ -s "$work/sbom.spdx.json" ] && [ -s "$work/sbom.syft.json" ] || { echo "FAIL: Syft produced no output"; exit 1; }

src_id=$(jq -r '.source.metadata.imageID // .target.imageID // empty' "$work/sbom.syft.json")
src_manifest=$(jq -r '.source.metadata.manifestDigest // .target.manifestDigest // empty' "$work/sbom.syft.json")
matched=""
if   [ -n "$src_id" ]       && [ "$src_id" = "$recorded" ];       then matched=imageID
elif [ -n "$src_manifest" ] && [ "$src_manifest" = "$recorded" ]; then matched=manifestDigest
fi
if [ -z "$matched" ]; then
  echo "FAIL: the SBOM does not describe the scanned image"
  echo "      recorded image ID : $recorded"
  echo "      SBOM image ID     : ${src_id:-<not reported>}"
  echo "      SBOM manifest     : ${src_manifest:-<not reported>}"
  exit 1
fi

cp "$work/sbom.spdx.json" "$out/sbom.spdx.json"
jq -n --arg rec "$recorded" --arg sid "$src_id" --arg sman "$src_manifest" --arg m "$matched" \
      --arg si "$SYFT_IMAGE" --arg sv "$syft_version" --arg spdx "$(jq -r .spdxVersion "$work/sbom.spdx.json")" \
      --argjson pc "$(jq '.packages|length' "$work/sbom.spdx.json")" --arg ts "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
      '{recorded_image_id:$rec, sbom_source_image_id:$sid, sbom_manifest_digest:$sman, matched_on:$m,
        syft_image:$si, syft_version:$sv, spdx_version:$spdx, package_count:$pc, generated_at:$ts,
        source_kind:"docker-archive", format:"spdx-json"}' > "$out/sbom-binding.json"
( cd "$out" && sha256sum sbom.spdx.json sbom-binding.json > SHA256SUMS )
echo "bound on $matched; syft $syft_version; $(jq '.packages|length' "$out/sbom.spdx.json") packages"
exec "$(dirname "$0")/sbom-check.sh" "$out" "$id_file"

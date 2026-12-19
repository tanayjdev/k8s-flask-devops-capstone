#!/usr/bin/env bash
set -uo pipefail
dir=${1:?usage: $0 SBOM_DIR [IMAGE_ID_FILE [LOCAL_IMAGE_TAG]]}; idf=${2:-}; img=${3:-}
S="$dir/sbom.spdx.json"; B="$dir/sbom-binding.json"
npass=0; nfail=0
ok()  { echo "PASS  $1"; npass=$((npass+1)); }
bad() { echo "FAIL  $1"; nfail=$((nfail+1)); }
t()   { local n=$1; shift; if "$@" >/dev/null 2>&1; then ok "$n"; else bad "$n"; fi; }
sj()  { jq -e "$@" "$S"; }

echo "--- artifact ---"
only_three() { [ "$(ls -1 "$dir" | sort | tr '\n' ' ')" = "SHA256SUMS sbom-binding.json sbom.spdx.json " ]; }
t "artifact contains exactly sbom.spdx.json, sbom-binding.json and SHA256SUMS" only_three
t "SHA256SUMS verifies" bash -c 'cd "$1" && sha256sum -c --quiet SHA256SUMS' _ "$dir"
echo "--- SPDX structure ---"
t "SPDX file parses as JSON"                          jq empty "$S"
t "spdxVersion is SPDX-x.y"                           sj '.spdxVersion|test("^SPDX-[0-9]+\\.[0-9]+$")'
t "dataLicense is CC0-1.0"                            sj '.dataLicense=="CC0-1.0"'
t "document SPDXID is SPDXRef-DOCUMENT"               sj '.SPDXID=="SPDXRef-DOCUMENT"'
t "created by a Syft tool entry"                      sj '.creationInfo.creators|any(startswith("Tool: syft"))'
t "packages are present"                              sj '(.packages|length)>0'
t "relationships are present"                         sj '(.relationships|length)>0'
t "every package has an SPDXID and a name"            sj 'all(.packages[]; (.SPDXID|type=="string") and (.name|type=="string" and length>0))'
t "package SPDXIDs are unique"                        sj '([.packages[].SPDXID]|length)==([.packages[].SPDXID]|unique|length)'
t "relationships reference known elements only"       sj '([.packages[].SPDXID]+[(.files//[])[].SPDXID]+["SPDXRef-DOCUMENT","NOASSERTION","NONE"]) as $ids
                                                          | all(.relationships[]|(.spdxElementId,.relatedSpdxElement); . as $x | ($ids|index($x)) != null)'
t "contains Python (pypi) packages"                   sj '[.packages[]?.externalRefs[]?|select(.referenceType=="purl")|.referenceLocator]|any(startswith("pkg:pypi/"))'
t "contains OS (deb) packages"                        sj '[.packages[]?.externalRefs[]?|select(.referenceType=="purl")|.referenceLocator]|any(startswith("pkg:deb/"))'

if [ -n "$idf" ]; then
  echo "--- binding to the scanned image ---"
  rec=$(tr -d '[:space:]' < "$idf" 2>/dev/null)
  t "binding file has the required keys"              jq -e 'has("recorded_image_id") and has("matched_on") and has("package_count") and has("syft_image")' "$B"
  t "binding: recorded image ID equals the ID file"   jq -e --arg r "$rec" '.recorded_image_id==$r' "$B"
  t "binding: SBOM source identity matched the ID"    jq -e '.matched_on=="imageID" or .matched_on=="manifestDigest"' "$B"
  t "binding: package_count equals the SPDX packages" bash -c '[ "$(jq .package_count "$2")" = "$(jq ".packages|length" "$1")" ]' _ "$S" "$B"
fi

if [ -n "$img" ]; then
  echo "--- independent cross-check against the image ($img) ---"
  pip_sbom=$(jq -c '[.packages[]?.externalRefs[]?|select(.referenceType=="purl")|.referenceLocator|select(startswith("pkg:pypi/"))|sub("^pkg:pypi/";"")|sub("[@?#].*$";"")|ascii_downcase|gsub("[-_.]+";"-")]|unique' "$S")
  deb_sbom=$(jq -c '[.packages[]?.externalRefs[]?|select(.referenceType=="purl")|.referenceLocator|select(startswith("pkg:deb/"))|sub("^pkg:deb/[^/]+/";"")|sub("[@?#].*$";"")|gsub("%2[Bb]";"+")]|unique' "$S")
  pipl=$(docker run --rm --network none --entrypoint python "$img" -m pip list --format=json 2>/dev/null)
  if [ -n "$pipl" ] && jq -e 'length>0' <<<"$pipl" >/dev/null 2>&1; then
    miss=$(jq -r --argjson s "$pip_sbom" '[.[].name|ascii_downcase|gsub("[-_.]+";"-")] - $s | .[]' <<<"$pipl")
    [ -z "$miss" ] && ok "every pip-listed package appears in the SBOM ($(jq length <<<"$pipl") packages)" || bad "pip packages missing from the SBOM: $(echo $miss)"
  else bad "could not list pip packages inside the image"; fi
  dpkl=$(docker run --rm --network none --entrypoint dpkg-query "$img" -W -f '${Package}\n' 2>/dev/null)
  if [ -n "$dpkl" ]; then
    miss=$(jq -R -s -c 'split("\n")|map(select(length>0))' <<<"$dpkl" | jq -r --argjson s "$deb_sbom" '. - $s | .[]')
    [ -z "$miss" ] && ok "every dpkg package appears in the SBOM ($(grep -c . <<<"$dpkl") packages)" || bad "dpkg packages missing from the SBOM: $(echo $miss | cut -c1-200)"
  else bad "could not list dpkg packages inside the image"; fi
fi
echo "RESULT: ${npass} PASS / ${nfail} FAIL"
[ "$nfail" -eq 0 ]

#!/usr/bin/env bash
# Usage: ACCOUNT_ID=.. SCAN_LITERAL=.. [TRIVY_CLI_TAG=vX.Y.Z] scripts/scan-for-secrets.sh [--log FILE] [--dir DIR]... [--image-tar FILE]
set -uo pipefail
: "${ACCOUNT_ID:?set ACCOUNT_ID}" "${SCAN_LITERAL:?set SCAN_LITERAL}"
[[ "$ACCOUNT_ID" =~ ^[0-9]{12}$ ]] || { echo "ACCOUNT_ID must be 12 digits"; exit 2; }
LOG=""; DIRS=(); TAR=""
while [ $# -gt 0 ]; do
  case "$1" in
    --log) LOG=${2:?}; shift 2 ;;
    --dir) DIRS+=("${2:?}"); shift 2 ;;
    --image-tar) TAR=${2:?}; shift 2 ;;
    *) echo "unknown argument: $1"; exit 2 ;;
  esac
done
HI='AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}|hv[sbr]\.[A-Za-z0-9_-]{20,}|gh[opusr]_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,}|xox[baprs]-[A-Za-z0-9-]{10,}|eyJ[A-Za-z0-9_-]{15,}\.eyJ[A-Za-z0-9_-]{10,}\.'
KEY='-----BEGIN [A-Z ]*PRIVATE KEY-----'
HOST='[0-9]{12}\.dkr\.ecr\.'
CRED='PASSWORD|PASSWD|SECRET|TOKEN|API_?KEY|ACCESS_?KEY|PRIVATE_?KEY|CREDENTIAL'
npass=0; nfail=0
ok()   { echo "PASS  $1"; npass=$((npass+1)); }
bad()  { echo "FAIL  $1"; nfail=$((nfail+1)); }
info() { echo "INFO  $1"; }
chk()  { local n=$1; shift; if "$@" >/dev/null 2>&1; then ok "$n"; else bad "$n"; fi; }
nomatch() { "$@" >/dev/null 2>&1; [ $? -eq 1 ]; }

if [ -n "$LOG" ]; then
  [ -s "$LOG" ] || { echo "FAIL: log file missing or empty"; exit 2; }
  echo "--- workflow log ---"
  chk "L1 no credential-shaped strings" nomatch grep -qE "$HI" "$LOG"
  chk "L2 no private-key blocks" nomatch grep -qE "$KEY" "$LOG"
  chk "L3 the account ID does not appear (platform masking verified by absence)" nomatch grep -qF -- "$ACCOUNT_ID" "$LOG"
  chk "L4 no unmasked registry host" nomatch grep -qE "$HOST" "$LOG"
  chk "L5 the live lab secret value does not appear" nomatch grep -qF -- "$SCAN_LITERAL" "$LOG"
  chk "L6 debug logging was off (no debug lines)" nomatch grep -qF '##[debug]' "$LOG"
  info "masked values in the log: $(grep -o '\*\*\*' "$LOG" | wc -l) occurrence(s) of ***"
  info "warnings in the log (review each): $(grep -c '##\[warning\]' "$LOG")"
  grep -o '##\[warning\].*' "$LOG" | sed 's/^##\[warning\]//' | cut -c1-160 | sort -u | head -8 | sed 's/^/        /'
fi

for d in "${DIRS[@]}"; do
  echo "--- directory $d ---"
  if [ ! -d "$d" ] || [ -z "$(ls -A "$d")" ]; then bad "$d is missing or empty"; continue; fi
  chk "D1 $d: no credential-shaped strings" nomatch grep -rIqE "$HI" "$d"
  chk "D2 $d: no private-key blocks" nomatch grep -rIqE "$KEY" "$d"
  if nomatch grep -rIqF -- "$ACCOUNT_ID" "$d" && nomatch grep -rIqE "$HOST" "$d"; then ok "D3 $d: no account ID or registry host"; else bad "D3 $d: account ID or registry host present"; fi
  chk "D4 $d: no live secret value" nomatch grep -rIqF -- "$SCAN_LITERAL" "$d"
done

if [ -n "$TAR" ]; then
  echo "--- image tarball ---"
  [ -s "$TAR" ] || { echo "FAIL: image tarball missing"; exit 2; }
  T=$(mktemp -d); R=$(mktemp -d)
  trap 'chmod -R u+rwX "$T" "$R" 2>/dev/null; rm -rf "$T" "$R"' EXIT
  tar -xf "$TAR" -C "$T" || { echo "FAIL: cannot unpack the tarball"; exit 2; }
  cfg=$(jq -r '.[0].Config' "$T/manifest.json") || { echo "FAIL: no manifest.json in the tarball"; exit 2; }
  CFGJ="$T/$cfg"
  names=$(jq -r '(.config.Env // [])[] | split("=")[0]' "$CFGJ")
  chk "I1 image config: no credential-named environment variables" nomatch grep -qiE "^[A-Za-z0-9_]*(${CRED})[A-Za-z0-9_]*$" <<<"$names"
  vals=$(jq -r '((.config.Env // []) + ((.config.Labels // {}) | to_entries | map(.key + "=" + .value)))[]' "$CFGJ")
  if nomatch grep -qE "$HI" <<<"$vals" && nomatch grep -qE "$KEY" <<<"$vals" && nomatch grep -qF -- "$ACCOUNT_ID" <<<"$vals" && nomatch grep -qF -- "$SCAN_LITERAL" <<<"$vals"; then
    ok "I2 image config: environment and labels hold no credential-shaped value, account ID or live secret"
  else bad "I2 image config: environment or labels hold a credential-shaped value, account ID or live secret"; fi
  hist=$(jq -r '[.history[]?.created_by // empty] | .[]' "$CFGJ")
  chk "I3 build history: no credential-named ARG, ENV or build argument" nomatch grep -qiE "(\|[0-9]+ [A-Za-z0-9_]*(${CRED})[A-Za-z0-9_]*=)|((ARG|ENV)[ =][A-Za-z0-9_]*(${CRED}))" <<<"$hist"
  while IFS= read -r l; do
    tar -xf "$T/$l" -C "$R" --no-same-owner --no-same-permissions --exclude='dev/*' 2>/dev/null || true
  done < <(jq -r '.[0].Layers[]' "$T/manifest.json")
  chmod -R u+rX "$R" 2>/dev/null
  nfiles=$(find "$R" -type f | wc -l)
  chk "I4 layers unpacked ($nfiles files; at least ${MIN_FILES:-200})" [ "$nfiles" -ge "${MIN_FILES:-200}" ]
  hits=$(find "$R" \( -name '.env' -o -name '.env.*' -o -name '.netrc' -o -name '.pypirc' -o -name '.npmrc' -o -name 'id_rsa*' -o -name 'id_ed25519*' -o -name 'kubeconfig*' -o -name '*.pfx' -o -name '*.kdbx' -o -name 'terraform.tfstate*' -o -name '.git' -o -name '.ssh' -o -path '*/.aws/credentials' \) 2>/dev/null | sed "s#^$R##" | head -5 | tr '\n' ' ')
  chk "I5 no credential, key or version-control files by name${hits:+ (found: $hits)}" [ -z "$hits" ]
  chk "I6 no credential-shaped strings in any layer file" nomatch grep -rIqE "$HI" "$R"
  if nomatch grep -rIqF -- "$ACCOUNT_ID" "$R" && nomatch grep -rIqF -- "$SCAN_LITERAL" "$R"; then ok "I7 no account ID or live secret value in any layer file"; else bad "I7 account ID or live secret value present in a layer file"; fi
  if [ "${SKIP_TRIVY:-}" = yes ]; then
    info "I8 Trivy secret scan skipped (SKIP_TRIVY=yes; tests only)"
  else
    : "${TRIVY_CLI_TAG:?set TRIVY_CLI_TAG}"
    chk "I8 Trivy's secret scanner finds nothing in the image" docker run --rm -v "$(cd "$(dirname "$TAR")" && pwd)":/work:ro -v trivy-cache:/root/.cache/ "aquasec/trivy:${TRIVY_CLI_TAG#v}" image --input "/work/$(basename "$TAR")" --scanners secret --exit-code 1 --no-progress
  fi
fi
echo "RESULT: ${npass} PASS / ${nfail} FAIL"
[ "$nfail" -eq 0 ]

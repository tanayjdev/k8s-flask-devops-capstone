#!/usr/bin/env bash
set -uo pipefail
npass=0; nfail=0
ok()  { echo "PASS  $1"; npass=$((npass+1)); }
bad() { echo "FAIL  $1"; nfail=$((nfail+1)); }
chk() { if eval "$2" >/dev/null 2>&1; then ok "$1"; else bad "$1"; fi; }
BLOCK='BEGIN (ENCRYPTED )?(SIGSTORE|COSIGN|PRIVATE) KEY'
NAMES='COSIGN_PRIVATE_KEY|COSIGN_PASSWORD|COSIGN_KEY|awskms://|gcpkms://|azurekms://|hashivault://|generate-key-pair'
chk "no key blocks in the tree (docs included)"                      '! git grep -qEI "$BLOCK"'
chk "no key blocks in any history"                                   '[ -z "$(git log --all --oneline -G"$BLOCK")" ]'
chk "no key-related names in workflows or scripts"                   '! git grep -qEI "$NAMES" -- .github/workflows scripts ":!scripts/check-no-signing-keys.sh" ":!scripts/check-signing-stage.py"'
chk "no --key flag on any cosign command in workflows"               '! git grep -qE "cosign[^#]*--key" -- .github/workflows'
chk "no key files tracked (cosign.key, cosign.pub, *.key)"           '[ -z "$(git ls-files | grep -Ei "(^|/)(cosign\.(key|pub)|[^/]*\.key)$")" ]'
chk "no key files lying in the working directory"                    '[ -z "$(find . -path ./.git -prune -o \( -name "cosign.key" -o -name "cosign.pub" \) -print)" ]'
chk "no signing-related GitHub secrets"                              '! gh secret list | grep -Eiq "cosign|sigstore|signing"'
chk "no signing-related GitHub variables"                            '! gh variable list | grep -Eiq "cosign|sigstore|signing"'
echo "RESULT: ${npass} PASS / ${nfail} FAIL"
[ "$nfail" -eq 0 ]

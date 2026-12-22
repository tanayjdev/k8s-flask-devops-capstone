#!/usr/bin/env bash
set -uo pipefail
S=scripts/scan-for-secrets.sh
T=$(mktemp -d); trap 'docker rmi dec-scan-clean dec-scan-bad >/dev/null 2>&1; chmod -R u+rwX "$T" 2>/dev/null; rm -rf "$T"' EXIT
export ACCOUNT_ID=123456789012 SCAN_LITERAL=lab-canary-value-7f3a9c SKIP_TRIVY=yes MIN_FILES=1
aws_key="AK""IAIOSFODNN7EXAMPLE"
h=$(printf '{"alg":"none"}' | base64 | tr -d '=\n'); p=$(printf '{"sub":"canary"}' | base64 | tr -d '=\n')
jwt="${h}.${p}.sig"
vtok="hv""s.CANARYCANARYCANARYCANARY"
keyline=$(printf -- '-----BEGIN %s PRIVATE KEY-----' RSA)
npass=0; nfail=0
ok()  { echo "PASS  $1"; npass=$((npass+1)); }
bad() { echo "FAIL  $1"; nfail=$((nfail+1)); }
accept() { local n=$1; shift; if "$@" >/dev/null 2>&1; then ok "$n"; else bad "$n (was rejected)"; fi; }
reject() { local n=$1 want=$2 out rc; shift 2; out=$("$@" 2>&1); rc=$?
           if [ "$rc" -ne 0 ] && grep -q "FAIL  $want" <<<"$out"; then ok "$n"; else bad "$n (exit $rc, expected a FAIL on $want)"; fi; }
mkd() { mkdir -p "$T/$1"; printf '%s\n' "$2" > "$T/$1/f.txt"; }
mkl() { printf '%s\n' "$2" > "$T/$1.log"; }

mkd clean "nothing to see"; mkl clean "build output and all steps passed"
accept "T1  a clean log and directory are accepted" $S --log "$T/clean.log" --dir "$T/clean"
mkd aws "key=$aws_key";           reject "T2  an AWS access key in a directory is caught" "D1" $S --dir "$T/aws"
mkl jwt "token=$jwt";             reject "T3  a JWT in a log is caught" "L1" $S --log "$T/jwt.log"
mkd vault "t=$vtok";              reject "T4  a Vault token in a directory is caught" "D1" $S --dir "$T/vault"
mkd key "$keyline";               reject "T5  a private-key header in a directory is caught" "D2" $S --dir "$T/key"
mkd acct "account $ACCOUNT_ID";   reject "T6  the account ID in a directory is caught" "D3" $S --dir "$T/acct"
mkd lit "value=$SCAN_LITERAL";    reject "T7  the live secret value in a directory is caught" "D4" $S --dir "$T/lit"
mkl dbg '##[debug]Evaluating: secrets.X'; reject "T8  a debug line in a log is caught" "L6" $S --log "$T/dbg.log"
mkl host "push refers to 999999999999.dkr.ecr.eu-west-1.amazonaws.com/r"; reject "T9  an unmasked registry host in a log is caught" "L4" $S --log "$T/host.log"
mkl litlog "x $SCAN_LITERAL y";   reject "T10 the live secret value in a log is caught" "L5" $S --log "$T/litlog.log"

if command -v docker >/dev/null 2>&1; then
  mkdir -p "$T/ctx-clean" "$T/ctx-bad"
  printf 'harmless\n' > "$T/ctx-clean/readme.txt"
  printf 'FROM scratch\nCOPY readme.txt /readme.txt\n' > "$T/ctx-clean/Dockerfile"
  printf 'x=1\n' > "$T/ctx-bad/.env"; printf 'k=%s\n' "$aws_key" > "$T/ctx-bad/leak.txt"
  printf 'FROM scratch\nENV DB_PASSWORD=hunter2\nCOPY .env /app/.env\nCOPY leak.txt /leak.txt\n' > "$T/ctx-bad/Dockerfile"
  if docker build -q -t dec-scan-clean "$T/ctx-clean" >/dev/null 2>&1 && docker build -q -t dec-scan-bad "$T/ctx-bad" >/dev/null 2>&1 \
     && docker save dec-scan-clean -o "$T/clean.tar" && docker save dec-scan-bad -o "$T/bad.tar"; then
    accept "T11 a clean image tarball is accepted" $S --image-tar "$T/clean.tar"
    out=$($S --image-tar "$T/bad.tar" 2>&1); rc=$?
    if [ "$rc" -ne 0 ] && grep -q "FAIL  I1" <<<"$out" && grep -q "FAIL  I5" <<<"$out" && grep -q "FAIL  I6" <<<"$out"; then
      ok "T12 a leaky image is caught three ways (credential-named env, .env file, credential-shaped string)"
    else bad "T12 a leaky image was not caught on I1, I5 and I6 (exit $rc)"; fi
  else bad "T11/T12 could not build and save the test images"; fi
else echo "SKIP  T11/T12 need docker"; fi
echo "RESULT: ${npass} PASS / ${nfail} FAIL"
[ "$nfail" -eq 0 ]

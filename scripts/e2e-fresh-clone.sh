#!/usr/bin/env bash
set -uo pipefail
url=$(git remote get-url origin) || exit 2
T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
git clone -q --depth 1 "$url" "$T/repo" || { echo "FAIL  clone failed"; exit 2; }
cd "$T/repo" || exit 2
npass=0; nfail=0
ok()  { echo "PASS  $1"; npass=$((npass+1)); }
bad() { echo "FAIL  $1"; nfail=$((nfail+1)); }
clean() { env -i PATH="$PATH" HOME="$HOME" "$@"; }
chk() { local n=$1; shift; if clean "$@" >/dev/null 2>&1; then ok "$n"; else bad "$n"; fi; }
echo "fresh clone at $(git rev-parse --short=12 HEAD)"
chk "F1  every shell script parses" bash -c 'for f in scripts/*.sh; do bash -n "$f" || exit 1; done'
chk "F2  every Python script compiles" bash -c 'for f in scripts/*.py; do python3 -m py_compile "$f" || exit 1; done'
chk "F3  every action is a recorded 40-character SHA" scripts/check-action-pins.sh
chk "F4  tool pins match the workflow" scripts/check-tool-pins.sh
chk "F5  workflow audit" scripts/audit-workflows.py
chk "F6  stretch-design checker (33 checks)" bash -c 'scripts/check-signing-stage.py | tail -1 | grep -q "33 PASS / 0 FAIL"'
chk "F7  evidence-record tests (10 checks)" bash -c 'scripts/test-release-evidence.sh | tail -1 | grep -q "10 PASS / 0 FAIL"'
chk "F8  base-image guard on the committed Dockerfile" scripts/check-dockerfile-base.sh ./Dockerfile
chk "F9  committed IAM JSON parses and holds no account ID" bash -c 'jq empty docs/december-2026/iam/*.json && ! grep -rEq "[0-9]{12}" docs/december-2026/iam/'
if miss=$(clean python3 -c '
import os, sys
missing = []
for line in open("docs/december-2026/evidence-index.md"):
    p = [c.strip() for c in line.split("|")]
    if len(p) < 8 or not p[1].startswith("E") or p[6] != "CAPTURED":
        continue
    for path in [x.strip() for x in p[4].split(",") if x.strip()]:
        if path != "n/a" and not os.path.exists(path):
            missing.append(p[1] + ": " + path)
sys.stdout.write(" ".join(missing))
sys.exit(1 if missing else 0)
'); then ok "F10 evidence index: every CAPTURED row points at files that exist"; else bad "F10 evidence index: missing files: $miss"; fi
echo "RESULT: ${npass} PASS / ${nfail} FAIL"
[ "$nfail" -eq 0 ]

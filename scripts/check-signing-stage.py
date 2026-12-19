#!/usr/bin/env python3
import re, sys, yaml

W = sys.argv[1] if len(sys.argv) > 1 else ".github/workflows/devsecops-ci.yml"
raw = open(W).read()
code = "\n".join(l for l in raw.splitlines() if not l.lstrip().startswith("#"))
doc = yaml.safe_load(raw)
jobs = doc.get("jobs") or {}
pub = jobs.get("publish") or {}
steps = pub.get("steps") or []
res = []
ok = lambda name, cond: res.append((bool(cond), name))

def find(prefix):
    for i, s in enumerate(steps):
        if str(s.get("name", "")).startswith(prefix):
            return i, s
    return None, None

prefixes = ("S4 OIDC", "S5 ECR", "S6 tag and push", "S6b", "S7 install", "S7b", "S8 sign")
found = [find(p) for p in prefixes]
idx = [i for i, _ in found]
ok("publish has the S4, S5, S6, S6b, S7, S7b and S8 steps", all(i is not None for i in idx))
if all(i is not None for i in idx):
    s4, s5, s6, s6b, s7, s7b, s8 = [s for _, s in found]
    ok("steps run in that order", idx == sorted(idx))
    ok("S8 (signing) is the last step of publish", idx[-1] == len(steps) - 1)
    ok("S6 exposes the digest (id push, tee, digest guard)", s6.get("id") == "push" and "tee push.log" in s6["run"] and "^sha256:[0-9a-f]{64}$" in s6["run"])
    ok("S6b cross-checks against the registry and refuses on mismatch", s6b.get("id") == "digest" and "imagetools inspect" in s6b["run"] and "refusing to sign" in s6b["run"] and s6b["env"].get("PUSHED_DIGEST") == "${{ steps.push.outputs.digest }}")
    ok("S7 uses the installer pinned to a 40-char SHA", re.fullmatch(r"sigstore/cosign-installer@[0-9a-f]{40}", str(s7.get("uses", ""))) is not None)
    ok("S7 installs the exact release from job env COSIGN_VERSION", (s7.get("with") or {}).get("cosign-release") == "${{ env.COSIGN_VERSION }}")
    ok("COSIGN_VERSION is an exact vX.Y.Z", re.fullmatch(r"v\d+\.\d+\.\d+", str((pub.get("env") or {}).get("COSIGN_VERSION", ""))) is not None)
    ok("S7b compares the installed version with COSIGN_VERSION", "COSIGN_VERSION" in s7b["run"] and "exit 1" in s7b["run"])
    r8 = s8["run"]
    ok("S8 signs a digest reference, not a tag", "cosign sign --yes" in r8 and "@${DIGEST}" in r8 and ":${IMAGE_TAG}" not in r8)
    ok("S8 takes the digest from S6b and guards its form", s8["env"].get("DIGEST") == "${{ steps.digest.outputs.digest }}" and "^sha256:[0-9a-f]{64}$" in r8)
ok("exactly one cosign sign command in the workflow", len(re.findall(r"\bcosign sign\b", code)) == 1)
ok("no key-based signing (no --key, key env, KMS or key generation)", not re.search(r"--key\b|COSIGN_KEY|COSIGN_PASSWORD|COSIGN_PRIVATE_KEY|awskms://|gcpkms://|azurekms://|hashivault://|generate-key-pair", code))
ok("id-token write appears exactly once", code.count("id-token: write") == 1)
ok("no other job mentions cosign", not any("cosign" in yaml.dump(j).lower() for n, j in jobs.items() if n != "publish"))
ok("publish still needs only build-scan", pub.get("needs") in ("build-scan", ["build-scan"]))
ok("publish permissions are exactly id-token write and contents read", pub.get("permissions") == {"id-token": "write", "contents": "read"})
ok("publish is restricted to push on main", "refs/heads/main" in str(pub.get("if", "")))
fails = [n for good, n in res if not good]
for good, n in res:
    print(("PASS  " if good else "FAIL  ") + n)
print("RESULT: %d PASS / %d FAIL" % (len(res) - len(fails), len(fails)))
sys.exit(1 if fails else 0)

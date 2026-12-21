#!/usr/bin/env python3
"""Static checks of the stretch stages (signing, verification, SBOM, evidence) in the CI workflow."""
import re, sys, yaml

W = sys.argv[1] if len(sys.argv) > 1 else ".github/workflows/devsecops-ci.yml"
raw = open(W).read()
code = "\n".join(l for l in raw.splitlines() if not l.lstrip().startswith("#"))
doc = yaml.safe_load(raw)
jobs = doc.get("jobs") or {}
pub, sbm, evi = (jobs.get(n) or {} for n in ("publish", "sbom", "evidence"))
steps = pub.get("steps") or []
res = []
def ok(name, cond): res.append((bool(cond), name))
def as_list(x): return [] if x is None else (x if isinstance(x, list) else [x])
def find(prefix):
    for i, s in enumerate(steps):
        if str(s.get("name", "")).startswith(prefix):
            return i, s
    return None, None

prefixes = ("S4 OIDC", "S5 ECR", "S6 tag and push", "S6b", "S6c", "S7 install", "S7b", "S8 sign", "S9 verify", "S9b")
found = [find(p) for p in prefixes]
idx = [i for i, _ in found]
ok("publish has the steps S4, S5, S6, S6b, S6c, S7, S7b, S8, S9 and S9b", all(i is not None for i in idx))
if all(i is not None for i in idx):
    s4, s5, s6, s6b, s6c, s7, s7b, s8, s9, s9b = [s for _, s in found]
    r6, r6b, r6c, r7b, r8, r9, r9b = (str(x.get("run", "")) for x in (s6, s6b, s6c, s7b, s8, s9, s9b))
    penv = pub.get("env") or {}
    ok("steps run in that order", idx == sorted(idx))
    ok("S9b (the negative control) is the last step of publish", idx[-1] == len(steps) - 1)
    ok("S6 exposes the pushed digest (id push, tee, digest guard)", s6.get("id") == "push" and "tee push.log" in r6 and "^sha256:[0-9a-f]{64}$" in r6)
    ok("S6b cross-checks the registry digest and refuses on mismatch", s6b.get("id") == "digest" and "imagetools inspect" in r6b and "refusing to sign" in r6b and (s6b.get("env") or {}).get("PUSHED_DIGEST") == "${{ steps.push.outputs.digest }}")
    ok("S6c binds the pushed manifest to the scanned image ID and refuses on mismatch", s6c.get("id") == "bind" and "imagetools inspect --raw" in r6c and "handoff/image-id.txt" in r6c and "refusing to sign" in r6c and "image_id=" in r6c and "bound_via=" in r6c and (s6c.get("env") or {}).get("DIGEST") == "${{ steps.digest.outputs.digest }}")
    ok("S7 uses the installer pinned to a 40-character SHA", re.fullmatch(r"sigstore/cosign-installer@[0-9a-f]{40}", str(s7.get("uses", ""))) is not None)
    ok("S7 installs the exact release from the job env COSIGN_VERSION", (s7.get("with") or {}).get("cosign-release") == "${{ env.COSIGN_VERSION }}")
    ok("COSIGN_VERSION is an exact vX.Y.Z", re.fullmatch(r"v\d+\.\d+\.\d+", str(penv.get("COSIGN_VERSION", ""))) is not None)
    ok("S7b compares the installed version with COSIGN_VERSION", "COSIGN_VERSION" in r7b and "exit 1" in r7b)
    ok("S8 signs a digest reference, never a tag, and exposes the log index", "cosign sign --yes" in r8 and "@${DIGEST}" in r8 and ":${IMAGE_TAG}" not in r8 and s8.get("id") == "sign" and "^sha256:[0-9a-f]{64}$" in r8 and "log_index=" in r8 and (s8.get("env") or {}).get("DIGEST") == "${{ steps.digest.outputs.digest }}")
    flags = ("--certificate-identity ", "--certificate-oidc-issuer ", "--certificate-github-workflow-repository ", "--certificate-github-workflow-ref ", "--certificate-github-workflow-trigger ", "--certificate-github-workflow-sha ", "--certificate-github-workflow-name ")
    ok("S9 verifies the digest reference with identity, issuer and five workflow constraints", all(f in r9 for f in flags) and "@${DIGEST}" in r9 and ":${IMAGE_TAG}" not in r9 and (s9.get("env") or {}).get("DIGEST") == "${{ steps.digest.outputs.digest }}")
    ok("no weakening flag on any cosign command (regexp identity, ignore-tlog, offline, key and similar)", not re.search(r"--(insecure-ignore-tlog|insecure-ignore-sct|offline|private-infrastructure|certificate-identity-regexp|certificate-oidc-issuer-regexp|allow-insecure-registry|allow-http-registry|key|sk)\b", code))
    ok("S9 reads back digest, subject, issuer, commit, trigger and ref", all(t in r9 for t in ("docker-manifest-digest", ".optional.Subject", ".optional.Issuer", "githubWorkflowSha", "githubWorkflowTrigger", "githubWorkflowRef")))
    ok("S9 sets verified=true only after the read-back", s9.get("id") == "verify" and "verified=true" in r9 and r9.index("verified=true") > r9.index("jq -e"))
    ok("S9b rejects a wrong identity and fails if one is accepted", "if cosign verify" in r9b and "ACCEPTED" in r9b and "exit 1" in r9b and "not-main" in r9b)
    ok("the expected identity and issuer are exact literals in the job env", penv.get("EXPECTED_IDENTITY") == "https://github.com/${{ github.repository }}/.github/workflows/devsecops-ci.yml@refs/heads/main" and penv.get("EXPECTED_ISSUER") == "https://token.actions.githubusercontent.com")

ok("exactly one cosign sign command in the workflow", len(re.findall(r"\bcosign sign\b", code)) == 1)
ok("exactly two cosign verify commands (S9 and S9b)", len(re.findall(r"\bcosign verify\b", code)) == 2)
ok("no key-based signing (key env, KMS, key generation)", not re.search(r"COSIGN_KEY|COSIGN_PASSWORD|COSIGN_PRIVATE_KEY|awskms://|gcpkms://|azurekms://|hashivault://|generate-key-pair", code))
ok("id-token write appears exactly once", code.count("id-token: write") == 1)
ok("publish needs only build-scan", as_list(pub.get("needs")) == ["build-scan"])
ok("sbom needs only build-scan", as_list(sbm.get("needs")) == ["build-scan"])
ok("evidence needs exactly sbom and publish", sorted(as_list(evi.get("needs"))) == ["publish", "sbom"])
ok("nothing depends on evidence and publish does not depend on sbom", not any("evidence" in as_list(j.get("needs")) for j in jobs.values()) and "sbom" not in as_list(pub.get("needs")))
def reaches_gate(n, seen=()):
    if n == "build-scan":
        return True
    return any(reaches_gate(d, seen + (n,)) for d in as_list((jobs.get(n) or {}).get("needs")) if d not in seen)
ok("every job other than build-scan depends (directly or transitively) on build-scan", all(reaches_gate(n) for n in jobs if n != "build-scan"))
ok("publish permissions are exactly id-token write and contents read", pub.get("permissions") == {"id-token": "write", "contents": "read"})
ok("publish is restricted to a push on main", "refs/heads/main" in str(pub.get("if", "")) and "push" in str(pub.get("if", "")))
ok("publish outputs are exactly digest, image_id, bound_via, log_index and verified", pub.get("outputs") == {"digest": "${{ steps.digest.outputs.digest }}", "image_id": "${{ steps.bind.outputs.image_id }}", "bound_via": "${{ steps.bind.outputs.bound_via }}", "log_index": "${{ steps.sign.outputs.log_index }}", "verified": "${{ steps.verify.outputs.verified }}"})
ok("no job other than publish runs cosign or its installer", not any(re.search(r"cosign (sign|verify|attest)|cosign-installer", yaml.dump(j)) for n, j in jobs.items() if n != "publish"))
ok("evidence has contents read only and no id-token", evi.get("permissions") == {"contents": "read"})
ok("evidence mentions no cloud or signing tooling", not re.search(r"\baws\b|\becr\b|amazonaws|id-token|cosign|role-to-assume", yaml.dump(evi), re.I))
ok("evidence runs the record script and uploads the record", any(str(s.get("run", "")).strip().startswith("scripts/release-evidence.sh") for s in (evi.get("steps") or [])) and any(str(s.get("uses", "")).startswith("actions/upload-artifact@") for s in (evi.get("steps") or [])))

fails = [n for good, n in res if not good]
for good, n in res:
    print(("PASS  " if good else "FAIL  ") + n)
print("RESULT: %d PASS / %d FAIL" % (len(res) - len(fails), len(fails)))
sys.exit(1 if fails else 0)

#!/usr/bin/env python3
"""Tests for the evidence-pack tooling. Usage: scripts/test-evidence-pack.py --lib | PACK_DIR"""
import json, os, re, shutil, struct, subprocess, sys, tempfile, zlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import packlib as P

npass = nfail = 0
def result(name, cond, detail=""):
    global npass, nfail
    if cond: npass += 1; print("PASS  " + name)
    else: nfail += 1; print("FAIL  " + name + ("  [" + detail + "]" if detail else ""))

def png(extra=(), trailing=b""):
    def chunk(t, body): return struct.pack(">I", len(body)) + t + body + struct.pack(">I", zlib.crc32(t + body) & 0xFFFFFFFF)
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    return b"".join([P.PNG_SIG, chunk(b"IHDR", ihdr)] + [chunk(t, b) for t, b in extra] + [chunk(b"IDAT", zlib.compress(b"\x00\xff\x00\x00")), chunk(b"IEND", b"")]) + trailing

def part1():
    acct = "1234" + "5678" + "9012"
    host = acct + ".dkr" + ".ecr.eu-west-1.amazonaws.com"
    text = ("role arn:aws:iam::%s:role/x pushed to %s/repo by a.b@example.org from 10.1.2.3 at /home/someone/work, "
            "/home/runner/work, 127.0.0.1, git@github.com, sha %s digest sha256:%s pkg:pypi/foo@1.0.0.dev"
            % (acct, host, "1" * 40, "0123456789" * 6 + "0123"))
    new, counts = P.sanitize(text, acct)
    gone = all(x not in new for x in (acct, host, "a.b@example.org", "10.1.2.3", "/home/someone"))
    kept = all(x in new for x in ("<AWS_ACCOUNT_ID>", "<registry>", "<email>", "<ip>", "~/work", "/home/runner/work", "127.0.0.1", "git@github.com", "1" * 40, "0123456789" * 6, "pkg:pypi/foo@1.0.0.dev"))
    result("U1  sanitize replaces private identifiers and keeps commits, digests, purls, loopback and runner paths", gone and kept and counts.get("registry-host") == 1, str(counts))
    canaries = {
        "credential:aws-access-key": "AK" + "IA" + "IOSFODNN7EXAMPLE",
        "credential:github-token": "gh" + "p_" + "a" * 36,
        "credential:vault-token": "hv" + "s." + "CANARY" * 4,
        "credential:slack-token": "xox" + "b-" + "1234567890-abcdef",
        "credential:jwt": "ey" + "J" + "A" * 20 + ".ey" + "J" + "B" * 12 + ".sig",
        "credential:private-key-block": "-----BEGIN " + "RSA" + " PRIVATE KEY-----",
        "credential:dev-token-literal": "VAULT_" + "TOKEN=root",
        "registry-host": host, "account-id-shaped-number": "id " + acct + " x",
        "email": "someone@example.org", "ipv4": "host 192.168.1.20", "local-path": "see /home/someone/x",
    }
    missed = [k for k, v in canaries.items() if k not in P.find_issues(v)]
    result("U2  every credential and private-identifier category is detected", not missed, ", ".join(missed))
    clean = "digest sha256:%s commit %s purl pkg:deb/debian/libc6@2.36-9+deb12u7 run 1234567890 at 127.0.0.1" % ("ab" * 32, "cd" * 20)
    result("U3  ordinary evidence text raises no finding", P.find_issues(clean) == {}, str(P.find_issues(clean)))
    dirty = png(extra=[(b"tEXt", b"Comment\x00private"), (b"tIME", b"\x07\xea\x01\x01\x00\x00\x00")], trailing=b"junk")
    stripped = P.png_strip(dirty)
    chunks, end = P.png_chunks(stripped)
    result("U4  png_strip drops text, time and trailing data", {c[0] for c in chunks} <= P.PNG_KEEP and end == len(stripped) and b"IDAT" in {c[0] for c in chunks})
    bad = bytearray(png()); bad[-6] ^= 0xFF
    try: P.png_chunks(bytes(bad)); crc_caught = False
    except ValueError: crc_caught = True
    result("U5  a corrupted PNG chunk is rejected", crc_caught)

def part2(pack):
    def run(copy):
        p = subprocess.run([sys.executable, os.path.join(copy, "tools", "verify-pack.py"), copy], capture_output=True, text=True)
        return p.returncode, p.stdout
    def resum(copy):
        entries = [(P.sha256_file(os.path.join(dp, f)), os.path.relpath(os.path.join(dp, f), copy).replace(os.sep, "/"))
                   for dp, _, fn in os.walk(copy) for f in fn if os.path.relpath(os.path.join(dp, f), copy).replace(os.sep, "/") != "SHA256SUMS"]
        open(os.path.join(copy, "SHA256SUMS"), "w").write(P.sums_text(entries))
    def mutate(name, label, fn, fix_sums=True):
        tmp = tempfile.mkdtemp(prefix="dec-pack-test.")
        try:
            copy = os.path.join(tmp, "pack"); shutil.copytree(pack, copy); fn(copy)
            if fix_sums: resum(copy)
            rc, out = run(copy)
            result(name, rc != 0 and ("FAIL  " + label) in out, "exit %d" % rc)
        finally: shutil.rmtree(tmp, ignore_errors=True)
    def append(rel, s):
        return lambda copy: open(os.path.join(copy, rel), "a").write(s)
    acct = "1234" + "5678" + "9012"
    tmp = tempfile.mkdtemp(prefix="dec-pack-base.")
    try:
        base = os.path.join(tmp, "pack"); shutil.copytree(pack, base); rc, out = run(base)
        result("B0  the unmodified pack verifies (offline, 15 checks)", rc == 0 and "RESULT: 15 PASS / 0 FAIL / 0 SKIP" in out)
    finally: shutil.rmtree(tmp, ignore_errors=True)
    mutate("M1  account-ID-shaped number caught", "A5", append("01-pipeline-design/ci-design.md", "\nid %s\n" % acct))
    mutate("M2  tampered evidence record breaks manifest", "A1", append("06-supply-chain/headline-run/release-evidence.json", " "), fix_sums=False)
    mutate("M3  missing screenshots caught", "A8", lambda copy: [os.remove(os.path.join(copy, "screenshots", f)) for f in os.listdir(os.path.join(copy, "screenshots")) if f.endswith(".png")])
    def inject(copy):
        d = os.path.join(copy, "screenshots"); f = os.path.join(d, sorted(x for x in os.listdir(d) if x.endswith(".png"))[0])
        raw = open(f, "rb").read(); body, t = b"Comment\x00private", b"tEXt"
        extra = struct.pack(">I", len(body)) + t + body + struct.pack(">I", zlib.crc32(t + body) & 0xFFFFFFFF)
        i = raw.rindex(b"IEND") - 4; open(f, "wb").write(raw[:i] + extra + raw[i:])
    mutate("M4  metadata chunk in screenshot caught", "A8", inject)
    def pending(copy):
        p = os.path.join(copy, "README.md"); open(p, "w").write(re.sub(r"^Manual review: COMPLETED.*$", "Manual review: PENDING", open(p).read(), flags=re.M))
    mutate("M5  pending manual review caught", "A14", pending)
    mutate("M6  credential-style file name caught", "A4", lambda copy: open(os.path.join(copy, ".env"), "w").write("x=1\n"))
    def swap_digest(copy):
        ev = json.load(open(os.path.join(copy, "06-supply-chain/headline-run/release-evidence.json")))
        p = os.path.join(copy, "07-validation/regression-evidence/cross-reference.md")
        open(p, "w").write(open(p).read().replace(ev["image"]["ecr_digest"], "sha256:" + "f" * 64))
    mutate("M7  mismatched digest across docs caught", "A13", swap_digest)
    def unverify(copy):
        p = os.path.join(copy, "06-supply-chain/headline-run/release-evidence.json")
        ev = json.load(open(p)); ev["signature"]["verified_in_ci"] = False; json.dump(ev, open(p, "w"), indent=2)
    mutate("M8  unverified evidence record caught", "A10", unverify)
    mutate("M9  leftover placeholder caught", "A6", append("08-oss/oss-week-1.md", "\n<FILL: later>\n"))
    mutate("M10 dangling repository file path caught", "A7", append("04-ecr/ecr-push-evidence.md", "\nSee scripts/does-not-exist.sh for details.\n"))
    mutate("M11 unredacted registry host caught", "A5", append("04-ecr/ecr-push-evidence.md", "\nhost %s.dkr.ecr.eu-west-1.amazonaws.com\n" % acct))

if __name__ == "__main__":
    a, lib = [x for x in sys.argv[1:] if not x.startswith("--")], "--lib" in sys.argv[1:]
    if not lib and len(a) != 1: sys.exit(__doc__)
    part1()
    if not lib: part2(os.path.abspath(a[0]))
    print("RESULT: %d PASS / %d FAIL" % (npass, nfail))
    sys.exit(1 if nfail else 0)

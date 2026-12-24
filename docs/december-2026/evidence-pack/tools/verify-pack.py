#!/usr/bin/env python3
"""Verify a sanitized evidence pack. Usage: python3 verify-pack.py PACK_DIR [--online]"""
import datetime as dt, gzip, json, os, re, subprocess, sys, urllib.error, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import packlib as P

counts = {"pass": 0, "fail": 0, "skip": 0}
HEAD_EV, HEAD_DIR, HEAD_SBOM = "06-supply-chain/headline-run/release-evidence.json", "06-supply-chain/headline-run", "06-supply-chain/headline-run/sbom"

def report(label, status, detail=""):
    counts[status] += 1
    shown = " [" + detail + "]" if detail and status != "pass" else ""
    print("%s  %s%s" % ({"pass": "PASS", "fail": "FAIL", "skip": "SKIP"}[status], label, shown))

def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    online = "--online" in sys.argv[1:]
    if len(args) != 1 or not os.path.isdir(args[0]): sys.exit(__doc__)
    root = os.path.abspath(args[0])
    files, dirs = [], []
    for dp, dn, fn in os.walk(root):
        dirs += [os.path.relpath(os.path.join(dp, d), root).replace(os.sep, "/") for d in dn]
        files += [os.path.relpath(os.path.join(dp, f), root).replace(os.sep, "/") for f in fn]
    files.sort()

    def path(rel): return os.path.join(root, *rel.split("/"))
    def read(rel):
        with open(path(rel), "rb") as fh: return fh.read()
    def text(rel): return P.data_to_text(rel, read(rel))
    def jload(rel): return json.loads(read(rel))
    def ok(cond, detail=""): return ("pass", "") if cond else ("fail", detail)
    def check(label, fn):
        try: status, detail = fn()
        except Exception as exc: status, detail = "fail", "%s: %s" % (type(exc).__name__, str(exc)[:150])
        report(label, status, detail)

    def sums_problems(dirrel, only=None):
        listed = dict((n, h) for h, n in P.parse_sums(text(dirrel + "/SHA256SUMS")))
        direct = set(f[len(dirrel) + 1:] for f in files if f.startswith(dirrel + "/") and "/" not in f[len(dirrel) + 1:]) - {"SHA256SUMS"}
        want = set(only) if only else direct
        problems = []
        if set(listed) != want: problems.append("lists %s, expected %s" % (sorted(listed), sorted(want)))
        for n in sorted(set(listed) & direct):
            if P.sha256_file(path(dirrel + "/" + n)) != listed[n]: problems.append("hash differs: " + n)
        return problems

    def spdx_of(dirrel):
        for name in ("sbom.spdx.json", "sbom.spdx.json.gz"):
            if dirrel + "/" + name in files:
                raw = read(dirrel + "/" + name)
                return name, (gzip.decompress(raw) if name.endswith(".gz") else raw)
        raise ValueError("no sbom.spdx.json[.gz] in " + dirrel)

    allow = set()
    if "allow.tsv" in files:
        for line in text("allow.tsv").splitlines():
            parts = line.split("\t")
            if len(parts) >= 2 and line.strip() and not line.startswith("#") and not P.never_allowed(parts[1]):
                allow.add((parts[0], parts[1]))

    def a1():
        if "SHA256SUMS" not in files: return ("fail", "SHA256SUMS missing")
        entries = P.parse_sums(text("SHA256SUMS"))
        listed = dict((n, h) for h, n in entries)
        if len(listed) != len(entries): return ("fail", "duplicate manifest entries")
        actual = set(files) - {"SHA256SUMS"}
        missing, extra = sorted(set(listed) - actual), sorted(actual - set(listed))
        changed = sorted(n for n in set(listed) & actual if P.sha256_file(path(n)) != listed[n])
        return ok(not (missing or extra or changed), "missing=%s extra=%s changed=%s" % (missing[:3], extra[:3], changed[:3]))

    def a2():
        meta = jload("PACK.json")
        need = ("schema", "repository", "built_from_commit", "built_on", "reviewed_by", "review_date", "file_count", "headline")
        miss = [k for k in need if k not in meta]
        if miss: return ("fail", "missing keys " + ",".join(miss))
        n = len(P.parse_sums(text("SHA256SUMS")))
        return ok(meta["schema"] == "devsecops-evidence-pack/1" and meta["file_count"] == n and re.fullmatch(r"[0-9a-f]{40}", meta["built_from_commit"]) is not None, "schema, commit or file_count (%d)" % n)

    def a3():
        miss = [f for f in P.EXPECTED_FILES if f not in files] + [s for s in P.SECTIONS if s not in dirs]
        return ok(not miss, "missing: " + ", ".join(miss[:6]))

    def a4():
        bad = [f for f in files if P.FORBIDDEN_NAME.match(os.path.basename(f))] + [d for d in dirs if os.path.basename(d) in P.FORBIDDEN_DIRS]
        return ok(not bad, ", ".join(bad[:5]))

    def a5():
        probs = []
        for f in files:
            if not P.is_scannable(f): continue
            for cat, lines in P.find_issues(text(f)).items():
                if (f, cat) not in allow: probs.append("%s:%s(line %d)" % (f, cat, lines[0]))
        return ok(not probs, "; ".join(probs[:5]) + (" ..." if len(probs) > 5 else ""))

    def a6():
        bad = [f for f in files if f.endswith(".md") and ("<FILL" in text(f) or re.search(r"^Status: IN PROGRESS", text(f), re.M))]
        return ok(not bad, ", ".join(bad[:5]))

    def a7():
        tree = set(l for l in text("repo-tree.txt").splitlines() if l)
        bad = []
        for f in files:
            if not f.endswith(".md"): continue
            for n, line in enumerate(text(f).splitlines(), 1):
                for m in P.MENTION.finditer(line):
                    p = m.group(1).rstrip(".,;:)'\"`")
                    if not P.path_resolves(p, tree) and (f, "link:" + p) not in allow: bad.append("%s:%d %s" % (f, n, p))
        return ok(not bad, "; ".join(bad[:5]) + (" ..." if len(bad) > 5 else ""))

    shots = [f for f in files if f.startswith("screenshots/") and f.endswith(".png")]

    def a8():
        probs = []
        if len(shots) < 3: probs.append("need at least 3 screenshots, found %d" % len(shots))
        for f in shots:
            if not re.fullmatch(r"screenshots/[0-9]{2}-[a-z0-9-]+\.png", f): probs.append(f + ": name")
            data = read(f)
            try: chunks, end = P.png_chunks(data)
            except ValueError as exc: probs.append("%s: %s" % (f, exc)); continue
            extra = sorted(c[0].decode("latin1") for c in chunks if c[0] not in P.PNG_KEEP)
            if extra: probs.append("%s: metadata chunks %s" % (f, ",".join(extra)))
            if end != len(data): probs.append(f + ": trailing data")
            w, h = P.png_size(chunks)
            if w > 2400 or h > 4000 or len(data) > 1500000: probs.append("%s: too large (%dx%d, %d bytes)" % (f, w, h, len(data)))
        return ok(not probs, "; ".join(probs[:4]))

    def a9():
        t = text("screenshots/README.md")
        bad = []
        for f in shots:
            name = os.path.basename(f)
            rows = [l for l in t.splitlines() if name in l and l.lstrip().startswith("|")]
            if not rows: bad.append(name + ": not described")
            elif not re.search(r"\|\s*yes\s*\|\s*$", rows[0]): bad.append(name + ": not marked as checked")
        return ok(bool(shots) and not bad, "; ".join(bad[:4]) or "no screenshots")

    def a10():
        ev = jload(HEAD_EV)
        repo, img, sb, sg = ev["repository"], ev["image"], ev["sbom"], ev["signature"]
        probs = []
        def need(cond, msg):
            if not cond: probs.append(msg)
        need(ev.get("schema") == "devsecops-release-evidence/1", "schema")
        need(re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repo) is not None, "repository")
        need(re.fullmatch(r"[0-9a-f]{40}", ev["commit"]) is not None, "commit")
        need(re.fullmatch(r"[0-9]+", str(ev["run_id"])) is not None, "run_id")
        need(ev["run_url"] == "https://github.com/%s/actions/runs/%s" % (repo, ev["run_id"]), "run_url")
        need(img["ecr_tag"] == ev["commit"], "tag differs from commit")
        need(re.fullmatch(r"sha256:[0-9a-f]{64}", img["ecr_digest"]) is not None, "digest")
        need(re.fullmatch(r"sha256:[0-9a-f]{64}", img["image_id"]) is not None, "image id")
        need(img["manifest_bound_via"] in ("manifest-digest", "config-digest"), "binding method")
        need(sg["signed"] is True and sg["verified_in_ci"] is True, "signature flags")
        need(re.fullmatch(r"[0-9]+|none", str(sg["transparency_log_index"])) is not None, "log index")
        need(sg["certificate_identity"] == "https://github.com/%s/.github/workflows/devsecops-ci.yml@refs/heads/main" % repo, "identity")
        need(sg["issuer"] == "https://token.actions.githubusercontent.com", "issuer")
        need(" 0 FAIL" in sb["check_result"], "SBOM check result")
        probs += sums_problems(HEAD_DIR, only=("release-evidence.json",))
        return ok(not probs, "; ".join(probs[:4]))

    def a11():
        ev = jload(HEAD_EV)
        probs = sums_problems(HEAD_SBOM)
        _, raw = spdx_of(HEAD_SBOM)
        doc, bind = json.loads(raw), jload(HEAD_SBOM + "/sbom-binding.json")
        npk = len(doc.get("packages", []))
        if not re.fullmatch(r"SPDX-[0-9]+\.[0-9]+", str(doc.get("spdxVersion", ""))): probs.append("spdxVersion")
        if npk == 0 or not (bind["package_count"] == npk == ev["sbom"]["package_count"]): probs.append("package counts differ")
        if P.sha256_bytes(raw) != ev["sbom"]["sha256"]: probs.append("SPDX hash differs from evidence")
        if P.sha256_file(path(HEAD_SBOM + "/sbom-binding.json")) != ev["sbom"]["binding_sha256"]: probs.append("binding hash differs")
        if not (bind["recorded_image_id"] == ev["image"]["image_id"] == ev["sbom"]["recorded_image_id"]): probs.append("image IDs differ")
        return ok(not probs, "; ".join(probs[:4]))

    def a12():
        probs = sums_problems("06-supply-chain/day18-sbom")
        _, raw = spdx_of("06-supply-chain/day18-sbom")
        if not json.loads(raw).get("packages"): probs.append("day18 SBOM has no packages")
        probs += sums_problems("06-supply-chain/day22-release-evidence", only=("release-evidence.json",))
        if jload("06-supply-chain/day22-release-evidence/release-evidence.json")["signature"]["verified_in_ci"] is not True: probs.append("day22 not verified_in_ci")
        return ok(not probs, "; ".join(probs[:4]))

    def a13():
        ev = jload(HEAD_EV)
        ids = (ev["image"]["ecr_digest"], ev["commit"])
        probs = []
        for rel, needs in (("07-validation/end-to-end-regression.md", ids + (str(ev["run_id"]),)),
                           ("07-validation/regression-evidence/cross-reference.md", ids),
                           ("README.md", ids + (str(ev["run_id"]),))):
            t = text(rel)
            for n in needs:
                if n not in t: probs.append("%s lacks %s..." % (rel, n[:19]))
        return ok(not probs, "; ".join(probs[:4]))

    def a14():
        meta = jload("PACK.json")
        m = re.search(r"^Manual review: COMPLETED on (\d{4}-\d{2}-\d{2}) by (\S+)$", text("README.md"), re.M)
        if not m: return ("fail", "README says the manual review is not completed")
        return ok(meta["reviewed_by"] == m.group(2) and meta["review_date"] == m.group(1), "README and PACK.json disagree")

    def a15():
        ev = jload(HEAD_EV)
        probs = []
        for rel in ("README.md", "REPRODUCE.md"):
            t = text(rel)
            for n in (ev["image"]["ecr_digest"], ev["commit"]):
                if n not in t: probs.append("%s lacks %s..." % (rel, n[:19]))
        if "tools/verify-pack.py" not in text("REPRODUCE.md"): probs.append("REPRODUCE.md does not name verifier")
        return ok(not probs, "; ".join(probs[:4]))

    for label, fn in (
        ("A1  manifest: every file listed once, none missing, extra or changed", a1),
        ("A2  PACK.json is well formed and agrees with the manifest", a2),
        ("A3  layout: every expected file and folder exists", a3),
        ("A4  no credential, key, VCS, log or tarball file names", a4),
        ("A5  no credential shape, account ID, registry host, email, IP or local path", a5),
        ("A6  no unfinished document (no placeholders, none IN PROGRESS)", a6),
        ("A7  every repository path mentioned in the documents exists in repo-tree.txt", a7),
        ("A8  screenshots: valid PNGs, no metadata, bounded size", a8),
        ("A9  screenshots: each is described and marked as checked", a9),
        ("A10 headline evidence record: well formed, signed and verified, checksum ok", a10),
        ("A11 headline SBOM: checksums, counts, hashes and image IDs agree with the record", a11),
        ("A12 earlier SBOM and evidence folders verify", a12),
        ("A13 headline digest, commit and run id agree across the documents", a13),
        ("A14 manual review is attested (README and PACK.json agree)", a14),
        ("A15 README and REPRODUCE.md carry the headline identifiers and the verifier", a15),
    ):
        check(label, fn)

    if online:
        ev = jload(HEAD_EV)
        repo, run_id, commit, identity = ev["repository"], str(ev["run_id"]), ev["commit"], ev["signature"]["certificate_identity"]
        def get_json(url):
            req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json", "User-Agent": "evidence-pack-verifier"})
            try:
                with urllib.request.urlopen(req, timeout=25) as resp: return json.load(resp), ""
            except urllib.error.HTTPError as exc: return None, "HTTP %d" % exc.code
            except Exception as exc: return None, type(exc).__name__
        def online_check(label, fn):
            try: status, detail = fn()
            except Exception as exc: status, detail = "skip", "could not evaluate: %s" % type(exc).__name__
            report(label, status, detail)
        api = "https://api.github.com/repos/%s" % repo
        run, why = get_json("%s/actions/runs/%s" % (api, run_id))
        def b1():
            if run is None: return ("skip", "GitHub unreachable (%s)" % why)
            return ok(run.get("conclusion") == "success" and run.get("head_sha") == commit and run.get("head_branch") == "main", "conclusion=%s" % run.get("conclusion"))
        def b2():
            jobs, why2 = get_json("%s/actions/runs/%s/jobs?per_page=100" % (api, run_id))
            if jobs is None: return ("skip", why2)
            return ok(dict((j["name"], j["conclusion"]) for j in jobs["jobs"]) == dict.fromkeys(("build-scan", "sbom", "publish", "evidence"), "success"), "jobs differ")
        def b3():
            cmp_, why3 = get_json("%s/compare/main...%s" % (api, commit))
            if cmp_ is None: return ("skip", why3)
            return ok(cmp_.get("status") in ("behind", "identical"), "compare status " + str(cmp_.get("status")))
        def b4():
            idx = str(ev["signature"]["transparency_log_index"])
            if not idx.isdigit(): return ("skip", "no log index")
            entry, why4 = get_json("https://rekor.sigstore.dev/api/v1/log/entries?logIndex=" + idx)
            if entry is None: return ("skip", why4)
            e = list(entry.values())[0]
            body = json.loads(__import__("base64").b64decode(e["body"]))
            pem = __import__("base64").b64decode(body["spec"]["signature"]["publicKey"]["content"])
            proc = subprocess.run(["openssl", "x509", "-noout", "-ext", "subjectAltName"], input=pem, capture_output=True)
            if proc.returncode != 0: return ("skip", "openssl error")
            if identity not in proc.stdout.decode(errors="replace"): return ("fail", "certificate identity differs")
            if run is None: return ("skip", "run window unavailable")
            parse = lambda v: dt.datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp()
            t = int(e["integratedTime"])
            return ok(parse(run["created_at"]) - 60 <= t <= parse(run["updated_at"]) + 60, "log time outside run window")
        online_check("B1  GitHub: the headline run succeeded for the recorded commit on main", b1)
        online_check("B2  GitHub: build-scan, sbom, publish and evidence all succeeded", b2)
        online_check("B3  GitHub: the commit is on main", b3)
        online_check("B4  Rekor: the entry's certificate carries the workflow identity and was logged during the run", b4)

    print("RESULT: %d PASS / %d FAIL / %d SKIP" % (counts["pass"], counts["fail"], counts["skip"]))
    sys.exit(1 if counts["fail"] else 0)

if __name__ == "__main__":
    main()

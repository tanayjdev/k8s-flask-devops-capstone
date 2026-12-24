#!/usr/bin/env python3
"""Build or check the sanitized evidence pack from COMMITTED sources."""
import datetime as dt, json, os, re, shutil, subprocess, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import packlib as P

PACK_REL = "docs/december-2026/evidence-pack"
RUN_URL = re.compile(r"https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/actions/runs/[0-9]+")
HEAD_EV = "06-supply-chain/headline-run/release-evidence.json"

def die(msg): sys.exit("FAIL: " + msg)

def git(*args, binary=False):
    p = subprocess.run(["git"] + list(args), capture_output=True)
    if p.returncode != 0: die("git %s: %s" % (" ".join(args), p.stderr.decode(errors="replace").strip()[:200]))
    return p.stdout if binary else p.stdout.decode()

def parse_lines(text): return [l.strip() for l in text.splitlines() if l.strip() and not l.strip().startswith("#")]

def put(staged, path, data):
    if path in staged: die("duplicate pack path " + path)
    staged[path] = data.encode("utf-8") if isinstance(data, str) else data

def collect_screenshots(shots_dir, account_id, literal, allow_no_ocr):
    if not os.path.isdir(shots_dir): die("SCREENSHOT_DIR is not a directory")
    names = sorted(f for f in os.listdir(shots_dir) if f.lower().endswith(".png"))
    if len(names) < 3: die("need at least 3 PNG screenshots in SCREENSHOT_DIR, found %d" % len(names))
    out, info = {}, []
    for name in names:
        if not re.fullmatch(r"[0-9]{2}-[a-z0-9-]+\.png", name): die("bad screenshot name: " + name)
        with open(os.path.join(shots_dir, name), "rb") as fh: raw = fh.read()
        try: chunks, end = P.png_chunks(raw)
        except ValueError as exc: die("%s: %s" % (name, exc))
        dropped = sorted({c[0].decode("latin1") for c in chunks if c[0] not in P.PNG_KEEP})
        if end != len(raw): dropped.append("trailing-data")
        w, h = P.png_size(chunks)
        data = P.png_strip(raw)
        if w > 2400 or h > 4000: die("%s is %dx%d: crop it (limit 2400x4000)" % (name, w, h))
        if len(data) > 1500000: die("%s is %d bytes (limit 1500000)" % (name, len(data)))
        ocr = P.ocr_text(os.path.join(shots_dir, name))
        status = "ocr-clean"
        if ocr is None:
            if not allow_no_ocr: die("tesseract is not available: install it, or set ALLOW_NO_OCR=yes")
            status = "ocr-not-run"
        else:
            found = P.find_issues(ocr, account_id, literal)
            if found: die("%s: OCR found %s: crop or re-capture it" % (name, ", ".join(sorted(found))))
        out[name] = data
        info.append({"name": name, "width": w, "height": h, "bytes": len(data), "dropped": dropped, "ocr": status})
    return out, info

def describe_script(name, text):
    lines = text.splitlines()
    if name.endswith(".py"):
        for ln in lines[:15]:
            s = ln.strip()
            if s.startswith('"""'): return s[3:].strip(' "')
        return ""
    for ln in lines[1:15]:
        s = ln.strip()
        if s.startswith("#"): return s.lstrip("# ").strip()
    return ""

def find1(rx, text, default="not recorded"):
    m = re.search(rx, text, re.M)
    return m.group(1).strip() if m else default

def counts_str(d): return ", ".join("%s=%d" % (k, v) for k, v in sorted(d.items())) or "none"

def make_readme(f):
    L = ["# DevSecOps Evidence Pack: December 2026", "",
         "Repository: https://github.com/%s" % f["repo"],
         "Built from commit: %s" % f["commit"],
         "Built on (UTC): %s" % f["built_on"],
         ("Manual review: COMPLETED on %s by %s" % (f["review_date"], f["reviewed_by"])) if f["reviewed_by"] else "Manual review: PENDING",
         "", "A sanitized, self-verifying record of a Flask + Kubernetes (kind) + AWS ECR DevSecOps pipeline. Everything marked lab is a",
         "local, dev-mode experiment and not a production configuration. The pack is a deterministic function of committed sources",
         "(scripts/build-evidence-pack.py --check rebuilds it byte for byte from the commit above).", "",
         "## Headline release (the final end-to-end regression run)", "",
         "| Item | Value |", "|------|-------|",
         "| Workflow run | %s |" % f["run_url"],
         "| Commit and ECR tag | %s |" % f["commit_sha"],
         "| ECR image digest | %s |" % f["digest"],
         "| Scanned image ID | %s |" % f["image_id"],
         "| Transparency log index | %s |" % f["log_index"],
         "| Signer identity | https://github.com/%s/.github/workflows/devsecops-ci.yml@refs/heads/main |" % f["repo"],
         "", "## Start here", "",
         "| Topic | Folder | What it shows | Key files |", "|-------|--------|---------------|-----------|",
         "| Design and hardening | 01-pipeline-design/ | Trivy runs before AWS authentication by design; every action is pinned to a verified 40-character SHA; a hardening review | ci-architecture.md, ci-design.md, action-pins.md, tool-pins.md, ci-hardening-review.md |",
         "| OIDC trust | 02-oidc/ | The CI role trusts one repository and one ref (exact aud and sub, no wildcard); a near-miss subject was rejected, diagnosed and fixed | iam-oidc-trust.md, iam/*.json, oidc-failure-test.md |",
         "| Fail-closed scanning | 03-trivy/ | A deliberately vulnerable image failed Trivy, publish never started, and no tag or digest reached ECR | trivy-local-test.md, trivy-no-push-test.md |",
         "| Gated push | 04-ecr/ | The first push used OIDC, only the commit-SHA tag and an immutable repository, and added exactly one image | ecr-push-evidence.md |",
         "| Runtime secrets (lab) | 05-vault/ | In a local kind cluster a Flask pod logs in to Vault with its Kubernetes identity and reads a secret at runtime; unauthorized identities and failures fail closed; the value is absent from logs, environment and Git | vault-setup.md, kubernetes-auth.md, vault-runtime-validation.md, README.md, policy and manifests |",
         "| SBOM, signing, verification | 06-supply-chain/ | An SPDX SBOM bound to the scanned image, a keyless signature on the pushed digest, verification in CI and from a workstation, and one evidence record tying them together | sbom-generation.md, cosign-signing-stage.md, cosign-verification.md, ci-stretch-integration.md, headline-run/ |",
         "| Validation | 07-validation/ | Negative tests re-run, a clean end-to-end run examined step by step, a secret-exposure review, a digest cross-reference | must-validation-checklist.md, integration-test-record.md, end-to-end-regression.md |",
         "| Open source | 08-oss/ | Four dated exploration sessions and one vetted, unclaimed good-first-issue shortlist | oss-week-1..4.md, good-first-issue-shortlist.md |",
         "| Logs | 09-logs/ | Execution log and evidence index (a snapshot at the build commit) | execution-log.md, evidence-index.md |",
         "| Screenshots | screenshots/ | The workflow graphs of the healthy, vulnerable-image and OIDC-mismatch runs | README.md |",
         "", "## Verify it", "",
         "Tier A (offline, no credentials): python3 tools/verify-pack.py .   (from inside this folder)",
         "Tier B (public GitHub and the Sigstore log, no credentials): python3 tools/verify-pack.py . --online",
         "Tier C (repository owner: AWS read access, the Vault lab): see REPRODUCE.md.", "",
         "## What was removed or replaced", "",
         "See SANITIZATION.md: the policy, every redaction count by file, the screenshot handling and the residual-risk statement.", "",
         "## Workflow runs cited in the documents", "", "| Document | Runs |", "|----------|------|"]
    for doc, urls in sorted(f["runs"].items()):
        L.append("| %s | %s |" % (doc, " ".join(urls)))
    L += ["", "## Pinned versions", "",
          "| Component | Value |", "|-----------|-------|",
          "| Trivy CLI container (local scans) | %s |" % f["trivy"],
          "| Syft container (SBOM) | %s |" % f["syft"],
          "| Cosign release (signing and verification) | %s |" % f["cosign"],
          "| Action pins | 01-pipeline-design/action-pins.md |",
          "", "## Limits", "",
          "- Sanitized, not complete: raw logs, image tarballs and workflow artifacts that expire are not included; excerpts are inside the documents.",
          "- The Vault setup is dev mode in a local cluster (in-memory storage, known root token, no TLS); 05-vault/README.md is the final lab guide (rebuild the lab with scripts/lab-up.sh).",
          "- One healthy run is one sample. A signature proves which workflow signed which digest, not that the code is safe.",
          "- Screenshots were checked by metadata stripping, OCR (when recorded) and a human review, which cannot be exhaustive.",
          "- Public identifiers (repository, GitHub login, commit SHAs, run ids, digests, region, resource names) are kept on purpose; see SANITIZATION.md.", ""]
    return "\n".join(L)

def make_sanitization(rows, shot_info, allow_rows, totals, f):
    L = ["# Sanitization Record", "",
         "Generated by scripts/build-evidence-pack.py for commit %s on %s." % (f["commit"], f["built_on"]), "",
         "## Policy", "",
         "| Treatment | Applies to |", "|-----------|------------|",
         "| Replaced | 12-digit AWS account IDs (the live value and any 12-digit number standing alone) with <AWS_ACCOUNT_ID>; ECR registry hosts with <registry>; email addresses with <email>; non-loopback IPv4 addresses with <ip>; home-directory paths with ~/ |",
         "| Kept on purpose | the GitHub login and repository name, commit SHAs, workflow run IDs, image digests and IDs, the transparency log index, the AWS region, the ECR repository name and the IAM role name, kind cluster names and local ports: public or non-secret, and needed to reproduce the checks |",
         "| Refused (the build fails) | credential shapes (cloud access keys, Vault and GitHub and Slack tokens, JWTs, private-key blocks), the dev root token literal, and the live lab secret value. A credential is never redacted: fix the source and rotate it |",
         "| Verbatim only | checksummed artifacts (SBOMs, evidence records): copied byte for byte; any finding fails the build; accepted findings are listed below |",
         "| Not included | raw workflow logs, image tarballs, expired artifacts, kubeconfig files, key files, shell history, terminal captures |", "",
         "## Redaction totals", "", counts_str(totals), "",
         "## Per file", "", "| Pack path | Source | Mode | Replacements |", "|-----------|--------|------|--------------|"]
    for r in rows:
        L.append("| %s | %s | %s | %s |" % (r["pack"], r["src"], r["mode"], counts_str(r["redactions"]) if isinstance(r["redactions"], dict) and r["mode"] != "png-stripped" else (", ".join(r["redactions"]) or "none")))
    L += ["", "## Screenshots", "",
          "Captured as element screenshots of the page content (no browser chrome), stored outside the repository, rewritten by the builder to keep rendering chunks only (text, EXIF, time and profile chunks and trailing bytes are dropped), size-limited, and OCR-checked for the same patterns.", "",
          "| File | Size | Chunks dropped | OCR |", "|------|------|----------------|-----|"]
    for s in shot_info:
        L.append("| %s | %dx%d, %d bytes | %s | %s |" % (s["name"], s["width"], s["height"], s["bytes"], ", ".join(s["dropped"]) or "none", s["ocr"]))
    L += ["", "## Accepted findings (allow list)", ""]
    if allow_rows:
        L += ["| Pack path | Category | Reason |", "|-----------|----------|--------|"] + ["| %s | %s | %s |" % tuple(a) for a in allow_rows]
    else:
        L.append("none")
    L += ["", "## Residual risk", "",
          "- Pattern scans find known shapes. A password with no recognizable pattern, or a private detail in free text, needs the human review recorded in README.md and PACK.json.",
          "- The kept identifiers reveal naming and the region, not credentials. Remove them from the source documents and rebuild if that is unwanted.",
          "- OCR cannot read every screenshot. Each screenshot was also viewed at full size during the review.", ""]
    return "\n".join(L)

def make_reproduce(f):
    return "\n".join([
        "# Reproducing the checks", "",
        "Headline release: commit %s, digest %s, run %s." % (f["commit_sha"], f["digest"], f["run_url"]), "",
        "## Tier A: the pack alone (offline)", "",
        "    python3 tools/verify-pack.py .", "",
        "Checks 15 properties: the manifest, layout, sanitization, link and screenshot structure, the evidence record, the SBOM bound to it, cross-document identifiers and the review attestation. Findings name files and categories, never matched text.", "",
        "## Tier B: public sources (no credentials)", "",
        "    python3 tools/verify-pack.py . --online", "",
        "Reads the workflow run and commit from the GitHub API and the transparency-log entry from Rekor (needs the repository to be public and the openssl command). A check that cannot reach its service is reported as SKIP, not as a pass.", "",
        "## Tier C: the repository owner (needs AWS read access and the Vault lab)", "",
        "From a clone of https://github.com/%s at the commit above (or later; the scripts are listed with their blob hashes in tools.tsv):" % f["repo"], "",
        "    ROLE_NAME=... ECR_REPO=... GH_REPO=... scripts/verify-oidc-trust.sh       # live IAM trust: exact aud and sub",
        "    COMMIT_SHA=%s scripts/verify-cosign-digest.sh   # cosign verify of the exact digest, with negatives" % f["commit_sha"],
        "    ECR_REPO=... GH_REPO=... scripts/review-ecr.py                                  # every image explained by a successful run",
        "    GH_REPO=... scripts/ci-order-proof.sh %s                       # gate order from platform timestamps" % f["run_id"],
        "    APP_PORT=... VMOD=... VAULT_ADMIN_TOKEN=... scripts/must-validation.sh         # the full gate script",
        "    ACCOUNT_ID=... SCAN_LITERAL=... scripts/build-evidence-pack.py --check          # rebuild this pack from its commit and compare", "",
        "## Independent manual checks anyone can do for a public repository", "",
        "1. Open the run URL above and confirm the commit, the four green jobs and the step order.",
        "2. Compare the commit with the ECR tag recorded in headline-run/release-evidence.json.",
        "3. Look up the transparency log entry by index and confirm the certificate identity matches the workflow identity in this pack.", "",
        "## What the checks do not cover", "",
        "The image itself is in a private registry, so a reader without access cannot pull or re-verify the digest; Tier C covers that for the owner. Nothing here proves the code is safe or that a rebuild would be bit-identical.", ""])

def compare(staged, pack_dir):
    existing = {}
    for dp, dn, fn in os.walk(pack_dir):
        for f in fn:
            full = os.path.join(dp, f)
            existing[os.path.relpath(full, pack_dir).replace(os.sep, "/")] = full
    problems = []
    for p in sorted(set(staged) | set(existing)):
        if p not in existing: problems.append("missing from the committed pack: " + p)
        elif p not in staged: problems.append("extra in the committed pack: " + p)
        else:
            with open(existing[p], "rb") as fh:
                if fh.read() != staged[p]: problems.append("differs: " + p)
    return problems

def main():
    argv = sys.argv[1:]
    unknown = [a for a in argv if a not in ("--check", "--screenshots-only")]
    if unknown: die("unknown argument " + " ".join(unknown))
    check, shots_only = "--check" in argv, "--screenshots-only" in argv
    os.chdir(git("rev-parse", "--show-toplevel").strip())
    account_id, literal = os.environ.get("ACCOUNT_ID", ""), os.environ.get("SCAN_LITERAL", "")
    if not re.fullmatch(r"[0-9]{12}", account_id): die("set ACCOUNT_ID to the 12-digit account ID")
    if not literal: die("set SCAN_LITERAL to the live lab secret value")
    shots_dir, allow_no_ocr = os.environ.get("SCREENSHOT_DIR", ""), os.environ.get("ALLOW_NO_OCR") == "yes"
    shots, shot_info = collect_screenshots(shots_dir, account_id, literal, allow_no_ocr) if shots_dir else ({}, [])
    if shots_only:
        if not shots_dir: die("set SCREENSHOT_DIR")
        for s in shot_info:
            print("%-34s %dx%d  %d bytes  dropped: %-24s %s" % (s["name"], s["width"], s["height"], s["bytes"], ",".join(s["dropped"]) or "none", s["ocr"]))
        print("screenshots OK (%d)" % len(shot_info))
        return

    pack_dir = os.path.abspath(PACK_REL)
    if check:
        with open(os.path.join(pack_dir, "PACK.json")) as fh: meta = json.load(fh)
        commit, built_on = meta["built_from_commit"], meta["built_on"]
        reviewed_by, review_date = meta.get("reviewed_by") or "", meta.get("review_date") or ""
        git("cat-file", "-e", commit + "^{commit}")
    else:
        dirty = [l for l in git("status", "--porcelain", "--", ".", ":!" + PACK_REL).splitlines() if l.strip()]
        if dirty: die("working tree has changes outside the pack directory: " + dirty[0])
        git("fetch", "-q", "origin", "main")
        commit = git("rev-parse", "HEAD").strip()
        if commit != git("rev-parse", "origin/main").strip(): die("HEAD is not origin/main: merge and pull first")
        built_on = os.environ.get("PACK_DATE") or dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
        reviewed_by = os.environ.get("PACK_REVIEWED_BY", "")
        review_date = built_on if reviewed_by else ""

    def blob(path): return git("show", "%s:%s" % (commit, path), binary=True)
    files = set(git("ls-tree", "-r", "--name-only", commit).splitlines())
    map_rows = [r.split("|") for r in parse_lines(blob("scripts/evidence-pack.map").decode())]
    if any(len(r) != 3 for r in map_rows): die("every line of scripts/evidence-pack.map is dest|source|mode")
    allow_rows = [r.split("|", 2) for r in parse_lines(blob("scripts/evidence-pack.allow").decode())] if "scripts/evidence-pack.allow" in files else []
    for a in allow_rows:
        if len(a) != 3 or P.never_allowed(a[1]): die("bad or forbidden allow entry: %s" % "|".join(a[:2]))
    allow = {(a[0], a[1]) for a in allow_rows}

    staged, rows, totals = {}, [], {}
    for dest, src, mode in map_rows:
        if mode == "verbatim-dir":
            prefix = src.rstrip("/") + "/"
            subs = sorted(x for x in files if x.startswith(prefix))
            if not subs: die("no tracked files under " + src)
            items = [(dest.rstrip("/") + "/" + s[len(prefix):], s) for s in subs]
        elif mode in ("sanitize", "verbatim"):
            if src not in files: die("source is not tracked at the build commit: " + src)
            items = [(dest, src)]
        else: die("unknown mode %r for %s" % (mode, dest))
        for d, s in items:
            data, counts = blob(s), {}
            if mode == "sanitize":
                try: text = data.decode("utf-8")
                except UnicodeDecodeError: die("not UTF-8 text: " + s)
                hard = {k: v for k, v in P.find_issues(text, literal=literal).items() if k.startswith("credential:") or k == "lab-secret-literal"}
                if hard: die("SOURCE %s holds %s (line %s)" % (s, ", ".join(sorted(hard)), sorted({n for v in hard.values() for n in v})[0]))
                text, counts = P.sanitize(text, account_id)
                if d.endswith(".json"): json.loads(text)
                data = text.encode("utf-8")
                for k, v in counts.items(): totals[k] = totals.get(k, 0) + v
            put(staged, d, data)
            rows.append({"pack": d, "src": s, "mode": mode, "blob": git("rev-parse", "%s:%s" % (commit, s)).strip(), "redactions": counts})
    for name in ("verify-pack.py", "packlib.py"):
        if "scripts/" + name not in files: die("scripts/%s is not tracked at the build commit" % name)
        put(staged, "tools/" + name, blob("scripts/" + name))
        rows.append({"pack": "tools/" + name, "src": "scripts/" + name, "mode": "verbatim", "blob": git("rev-parse", "%s:scripts/%s" % (commit, name)).strip(), "redactions": {}})
    if shots:
        for name, data in shots.items():
            put(staged, "screenshots/" + name, data)
            rows.append({"pack": "screenshots/" + name, "src": "outside-repo", "mode": "png-stripped", "blob": "-", "redactions": [i["dropped"] for i in shot_info if i["name"] == name][0]})
    elif check:
        sd = os.path.join(pack_dir, "screenshots")
        shot_info = []
        for name in sorted(os.listdir(sd)) if os.path.isdir(sd) else []:
            if name.endswith(".png"):
                with open(os.path.join(sd, name), "rb") as fh: data = fh.read()
                put(staged, "screenshots/" + name, data)
                chunks, _ = P.png_chunks(data)
                w, h = P.png_size(chunks)
                shot_info.append({"name": name, "width": w, "height": h, "bytes": len(data), "dropped": [], "ocr": "recorded at build time"})
                rows.append({"pack": "screenshots/" + name, "src": "outside-repo", "mode": "png-stripped", "blob": "-", "redactions": []})
    else: die("set SCREENSHOT_DIR (at least 3 PNG screenshots, outside the repository)")
    for need in (HEAD_EV, "screenshots/README.md", "01-pipeline-design/tool-pins.md", "03-trivy/trivy-local-test.md"):
        if need not in staged: die("the map does not produce " + need)
    shot_doc = staged["screenshots/README.md"].decode()
    for name in sorted(n for n in staged if n.startswith("screenshots/") and n.endswith(".png")):
        if os.path.basename(name) not in shot_doc: die("screenshots/README.md does not mention " + name)

    ev = json.loads(staged[HEAD_EV])
    runs = {p: sorted(set(RUN_URL.findall(data.decode("utf-8")))) for p, data in staged.items() if p.endswith(".md") and not p.startswith("screenshots/") and RUN_URL.findall(data.decode("utf-8"))}
    facts = {"repo": ev["repository"], "commit": commit, "built_on": built_on, "reviewed_by": reviewed_by, "review_date": review_date,
             "run_url": ev["run_url"], "run_id": str(ev["run_id"]), "commit_sha": ev["commit"], "digest": ev["image"]["ecr_digest"],
             "image_id": ev["image"]["image_id"], "log_index": ev["signature"]["transparency_log_index"], "runs": runs,
             "trivy": find1(r"Trivy CLI container tag: (\S+)", staged["03-trivy/trivy-local-test.md"].decode()),
             "syft": find1(r"^Pinned reference: (anchore/syft@sha256:[0-9a-f]{64})", staged["01-pipeline-design/tool-pins.md"].decode()),
             "cosign": find1(r"^Cosign release: (v[0-9]+\.[0-9]+\.[0-9]+)", staged["01-pipeline-design/tool-pins.md"].decode())}

    tree = sorted(x for x in files if not x.startswith(PACK_REL + "/"))
    tools_lines = ["path\tgit_blob\tdescription"] + ["%s\t%s\t%s" % (s, git("rev-parse", "%s:%s" % (commit, s)).strip(), P.sanitize(describe_script(s, blob(s).decode("utf-8", errors="replace")), account_id)[0].replace("\t", " ")) for s in sorted(x for x in files if re.fullmatch(r"scripts/[A-Za-z0-9_.-]+\.(?:sh|py)", x))]
    smap = ["pack_path\tsource\tmode\tsource_git_blob\tpack_sha256\treplacements"]
    for r in sorted(rows, key=lambda r: r["pack"]):
        rep = counts_str(r["redactions"]) if isinstance(r["redactions"], dict) else (",".join(r["redactions"]) or "none")
        smap.append("%s\t%s\t%s\t%s\t%s\t%s" % (r["pack"], r["src"], r["mode"], r["blob"], P.sha256_bytes(staged[r["pack"]]), rep))
    put(staged, "repo-tree.txt", "\n".join(tree) + "\n")
    put(staged, "tools.tsv", "\n".join(tools_lines) + "\n")
    put(staged, "source-map.tsv", "\n".join(smap) + "\n")
    put(staged, "allow.tsv", "# pack_path\tcategory\treason\n" + "".join("%s\t%s\t%s\n" % tuple(a) for a in allow_rows))
    put(staged, "SANITIZATION.md", make_sanitization(rows, shot_info, allow_rows, totals, facts))
    put(staged, "README.md", make_readme(facts))
    put(staged, "REPRODUCE.md", make_reproduce(facts))

    problems = []
    for p, data in sorted(staged.items()):
        if not P.is_scannable(p): continue
        for cat, lines in P.find_issues(P.data_to_text(p, data), account_id, literal).items():
            if (p, cat) not in allow: problems.append("%s: %s (line %d)" % (p, cat, lines[0]))
    if problems: die("staged pack contains private/sensitive material:\n  " + "\n  ".join(problems[:15]))

    meta_out = {"schema": "devsecops-evidence-pack/1", "repository": facts["repo"], "built_from_commit": commit, "built_on": built_on,
                "reviewed_by": reviewed_by, "review_date": review_date, "file_count": len(staged) + 1,
                "sections": list(P.SECTIONS), "redaction_totals": totals,
                "headline": {"commit": facts["commit_sha"], "digest": facts["digest"], "run_id": facts["run_id"], "log_index": facts["log_index"]},
                "versions": {"trivy": facts["trivy"], "syft": facts["syft"], "cosign": facts["cosign"]}}
    put(staged, "PACK.json", json.dumps(meta_out, indent=2, sort_keys=True) + "\n")
    put(staged, "SHA256SUMS", P.sums_text([(P.sha256_bytes(d), p) for p, d in staged.items()]))

    print("build: commit %s, date %s, %s" % (commit[:12], built_on, "review " + (reviewed_by or "PENDING")))
    print("files: %d (%d mapped rows, %d screenshots)" % (len(staged), len(map_rows), len(shot_info)))
    print("replacements: " + counts_str(totals))
    if check:
        diffs = compare(staged, pack_dir)
        for d in diffs[:20]: print("  " + d)
        srcs = sorted({r["src"] for r in rows if r["src"] not in ("outside-repo",)} | {"scripts/evidence-pack.map"})
        moved = sorted(set(git("diff", "--name-only", commit, "HEAD", "--", *srcs).split()))
        print("INFO sources changed since the build commit: %s" % (", ".join(moved[:12]) if moved else "none"))
        print("CHECK: %s" % ("IDENTICAL: the committed pack is exactly what the build commit produces" if not diffs else "DIFFERENT (%d files)" % len(diffs)))
        sys.exit(1 if diffs else 0)
    shutil.rmtree(pack_dir, ignore_errors=True)
    for p, data in staged.items():
        full = os.path.join(pack_dir, *p.split("/"))
        os.makedirs(os.path.dirname(full), exist_ok=True)
        with open(full, "wb") as fh: fh.write(data)
    print("pack written: %s" % PACK_REL)

if __name__ == "__main__":
    main()

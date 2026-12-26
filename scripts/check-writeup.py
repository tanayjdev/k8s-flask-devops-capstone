#!/usr/bin/env python3
"""Check the public write-up (Dev.to article and LinkedIn post) against the claim ledger and the sanitized pack."""
import functools, json, os, re, subprocess, sys, urllib.error, urllib.request
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import packlib as P

W = "docs/december-2026/writeup"
PACK = "docs/december-2026/evidence-pack"
FILES = {"claims": W + "/claims.tsv", "forbidden": W + "/forbidden.txt", "art_src": W + "/devto-article.src.md",
         "post_src": W + "/linkedin-post.src.md", "art": W + "/devto-article.md", "post": W + "/linkedin-post.md"}
FENCE = re.compile(r"^\s*(?:\x60{3}|~~~)")
HEAD = re.compile(r"^#{1,6}\s")
LIST = re.compile(r"^\s*(?:[-*]|\d+\.)\s")
ID_RX = r"(?:[CL]\d{2}|R)(?:\s+[CL]\d{2})*"
MARK_ONLY = re.compile(r"^\s*<!--\s*(" + ID_RX + r")\s*-->\s*$")
MARK_END = re.compile(r"\s*<!--\s*(" + ID_RX + r")\s*-->\s*$")
URL = re.compile(r"https?://[^\s)>\]\"'\x60]+")
CODE = re.compile(r"\x60[^\x60\n]*\x60")
NUM = re.compile(r"(?<![A-Za-z0-9._/-])\d{2,}(?![A-Za-z0-9_])")
R_WORDS = re.compile(r"\b(verified|proves?|proven|guarantee[sd]?|secure[dly]*|every|never|always|all|none|nothing|exactly)\b", re.I)

@functools.lru_cache(maxsize=None)
def blob(commit, path):
    p = subprocess.run(["git", "show", "%s:%s" % (commit, path)], capture_output=True)
    return p.stdout.decode("utf-8", "replace") if p.returncode == 0 else None

def load_claims(text):
    claims = {}
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"): continue
        parts = [x.strip() for x in line.split("|")]
        if len(parts) != 5 or not re.fullmatch(r"[CL]\d{2}", parts[0]):
            raise ValueError("claims.tsv line %d: expected id|meaning|pack file|string|figures" % n)
        if parts[0] in claims: raise ValueError("duplicate claim " + parts[0])
        figs = set() if parts[4] in ("", "-") else {x.strip() for x in parts[4].split(",")}
        claims[parts[0]] = {"meaning": parts[1], "file": parts[2], "string": parts[3], "figures": figs}
    return claims

def load_forbidden(text):
    return [l.strip() for l in text.splitlines() if l.strip() and not l.lstrip().startswith("#")]

def split_front(src):
    m = re.match(r"^---\n(.*?)\n---\n", src, re.S)
    if not m: return {}, src
    meta = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1); meta[k.strip()] = v.strip()
    return meta, src[m.end():]

def split_blocks(body):
    out, cur, in_fence = [], None, False
    def close():
        nonlocal cur
        if cur is None: return
        if cur["marker"] is None and cur["kind"] != "code":
            m = MARK_END.search(cur["lines"][-1])
            if m:
                cur["marker"] = m.group(1).split()
                cur["lines"][-1] = cur["lines"][-1][:m.start()]
        out.append(cur); cur = None
    for n, raw in enumerate(body.split("\n"), 1):
        if in_fence:
            cur["lines"].append(raw)
            if FENCE.match(raw): in_fence = False
            continue
        mo = MARK_ONLY.match(raw)
        if mo and cur is not None and cur["marker"] is None:
            cur["marker"] = mo.group(1).split(); close(); continue
        if not raw.strip() or HEAD.match(raw): close(); continue
        if cur is not None and cur["kind"] == "code": close()
        if FENCE.match(raw):
            close(); cur = {"kind": "code", "lines": [raw], "first": n, "marker": None}; in_fence = True
        elif raw.lstrip().startswith("|"):
            if cur is None or cur["kind"] != "table": close(); cur = {"kind": "table", "lines": [], "first": n, "marker": None}
            cur["lines"].append(raw)
        elif LIST.match(raw):
            close(); cur = {"kind": "list", "lines": [raw], "first": n, "marker": None}
        elif cur is None or cur["kind"] == "table" or (cur["kind"] == "list" and not raw.startswith((" ", "\t"))):
            close(); cur = {"kind": "para", "lines": [raw], "first": n, "marker": None}
        else:
            cur["lines"].append(raw)
    close(); return out

def render(src, ctx):
    out = [MARK_END.sub("", line).rstrip() for line in src.split("\n") if not MARK_ONLY.match(line)]
    text = re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip() + "\n"
    repo_url = "https://github.com/" + ctx["repo"]
    pack_url = "%s/tree/%s/%s" % (repo_url, ctx["commit"], PACK)
    raw_pack = "https://raw.githubusercontent.com/%s/%s/%s" % (ctx["repo"], ctx["commit"], PACK)
    for k, v in (("{{PACK_URL}}", pack_url), ("{{RAW_PACK}}", raw_pack), ("{{REPO_URL}}", repo_url)):
        text = text.replace(k, v)
    if ctx.get("article_url"): text = text.replace("{{ARTICLE_URL}}", ctx["article_url"])
    return text

def strip_for_numbers(t):
    t = CODE.sub(" ", URL.sub(" ", t))
    return re.sub(r"\b[0-9a-f]{7,}\b", " ", t)

def evidence_problems(claims, ids, commit):
    bad = []
    for i in sorted(ids):
        c = claims.get(i)
        if not c: continue
        t = blob(commit, "%s/%s" % (PACK, c["file"]))
        if t is None: bad.append("%s: %s is missing at the pack commit" % (i, c["file"]))
        elif c["string"] not in t: bad.append("%s: the required string is not in %s" % (i, c["file"]))
    return bad

def link_problems(text, ctx):
    repo, sha, user = ctx["repo"], ctx["commit"], ctx["user"]
    prefixes = ["https://github.com/%s" % repo, "https://raw.githubusercontent.com/%s/%s" % (repo, sha), "https://dev.to/%s" % user,
                "https://docs.sigstore.dev", "https://docs.github.com", "https://kubernetes.io", "https://developer.hashicorp.com"]
    bad = []
    for u in sorted({x.rstrip(".,;:") for x in URL.findall(text)}):
        ok = u == "https://github.com/" + repo.split("/")[0] or any(u == p or u.startswith(p + "/") or u.startswith(p + "#") for p in prefixes)
        if not ok: bad.append("not allowed: " + u[:90]); continue
        m = re.match(r"https://github\.com/%s/(?:tree|blob|commit)/([^/#]+)" % re.escape(repo), u)
        if m and m.group(1) != sha: bad.append("movable link (use the pack commit): " + u[:90])
        if u.startswith("https://raw.githubusercontent.com/%s/%s/" % (repo, sha)):
            path = u.split("/%s/" % sha, 1)[1]
            if subprocess.run(["git", "cat-file", "-e", "%s:%s" % (sha, path)], capture_output=True).returncode != 0:
                bad.append("missing at the pack commit: " + path[:80])
    return bad

def check_text(kind, src, rendered, claims, forb, ctx, article_ids=None, final=False):
    res = []
    def add(label, ok, detail=""): res.append(("%s(%s)" % (label, kind), bool(ok), detail))
    meta, body = split_front(src) if kind == "article" else ({}, src)
    blocks = split_blocks(body)
    add("K01 every block carries a marker", all(b["marker"] for b in blocks), "unmarked at body lines %s" % [b["first"] for b in blocks if not b["marker"]][:5])
    bad = []
    for b in blocks:
        m = b["marker"] or []
        if "R" in m and len(m) > 1: bad.append("R mixed with claims at line %d" % b["first"])
        bad += [i for i in m if i != "R" and i not in claims]
    add("K02 markers are valid and every claim id is in claims.tsv", not bad, ", ".join(bad[:5]))
    bad = []
    for b in blocks:
        if b["marker"] == ["R"]:
            t = "\n".join(b["lines"])
            nums = [n for n in NUM.findall(strip_for_numbers(t)) if n != "2026"]
            words = sorted({w.lower() for w in R_WORDS.findall(t)})
            if nums or words: bad.append("line %d: %s" % (b["first"], ",".join(nums + words)))
    add("K03 narrative (R) blocks hold no figures and no assertive words", not bad, "; ".join(bad[:4]))
    bad = []
    for b in blocks:
        ids = [i for i in (b["marker"] or []) if i in claims]
        if ids and b["kind"] != "code":
            allowed = {"2026"}.union(*[claims[i]["figures"] for i in ids])
            t = "\n".join(b["lines"])
            nums = [n for n in NUM.findall(strip_for_numbers(t)) if n not in allowed]
            if nums or re.search(r"\d\s?%", t): bad.append("line %d: %s" % (b["first"], ",".join(nums) or "%"))
    add("K04 every figure in a claim block is listed for one of its claims", not bad, "; ".join(bad[:4]))
    used = {i for b in blocks for i in (b["marker"] or []) if i in claims}
    if kind == "article":
        lids = {i for i in used if i.startswith("L")}
        head = re.search(r"^##\s.*(does not|not show|limits)", body, re.M | re.I)
        add("K05 a limits section cites at least six limit claims", len(lids) >= 6 and head, "%d limit claims, heading %s" % (len(lids), "found" if head else "missing"))
    hits = [p for p in forb if re.search(p, rendered, re.I)]
    add("K06 no forbidden claim phrase", not hits, "matched: " + " | ".join(hits[:3]))
    found = P.find_issues(rendered)
    add("K07 no private identifier (account ID, registry host, email, IP, credential shape, local path)", not found, ", ".join(sorted(found)))
    add("K08 links: only allowed hosts, permalinks to the pack commit, images exist there", not link_problems(rendered, ctx), "; ".join(link_problems(rendered, ctx)[:3]))
    pend = re.findall(r"<FILL|\bTODO\b", src)
    if final: pend += re.findall(r"\{\{[A-Z_]+\}\}", rendered)
    add("K09 no placeholder or unfinished marker", not pend, "%d found" % len(pend))
    if kind == "article":
        miss = [k for k in ("title", "published", "description", "tags") if not meta.get(k)]
        tags = [t.strip() for t in meta.get("tags", "").split(",") if t.strip()]
        needs = [p for p in ("{{REPO_URL}}", "{{PACK_URL}}") if p not in src]
        add("K10 front matter complete (1 to 4 alphanumeric tags) and the repository and pack links are present",
            not miss and 1 <= len(tags) <= 4 and all(re.fullmatch(r"[A-Za-z0-9]+", t) for t in tags) and not needs,
            "missing keys %s, tags %s, links %s" % (miss, tags, needs))
    else:
        extra = sorted({i for b in blocks for i in (b["marker"] or []) if i != "R"} - set(article_ids or []))
        needs = [p for p in ("{{REPO_URL}}", "{{ARTICLE_URL}}") if p not in src]
        nt = len(re.findall(r"(?<!\w)#[A-Za-z]\w*", rendered))
        add("K10 post: at most 3000 characters, at most 5 hashtags, links present, claims only from the article",
            len(rendered) <= 3000 and nt <= 5 and not needs and not extra,
            "length %d, hashtags %d, missing %s, claims not in the article %s" % (len(rendered), nt, needs, extra))
    bad = evidence_problems(claims, used, ctx["commit"])
    add("K11 each cited claim's evidence string is in its pack file at the pack commit", not bad, "; ".join(bad[:4]))
    return res

def full_check(ctx, f, final=False):
    claims, forb = load_claims(f["claims"]), load_forbidden(f["forbidden"])
    art = check_text("article", f["art_src"], render(f["art_src"], ctx), claims, forb, ctx, final=final)
    _, body = split_front(f["art_src"])
    art_ids = {i for b in split_blocks(body) for i in (b["marker"] or []) if i != "R"}
    post = check_text("post", f["post_src"], render(f["post_src"], ctx), claims, forb, ctx, article_ids=art_ids, final=final)
    same = f["art"] == render(f["art_src"], ctx) and f["post"] == render(f["post_src"], ctx)
    return art + post + [("K12 rendered files equal the rendering of their sources", same, "re-run --render; never edit rendered files by hand")]

def show(res):
    bad = 0
    for label, ok, detail in res:
        print(("PASS  " if ok else "FAIL  ") + label + ("" if ok or not detail else "  [" + detail + "]"))
        bad += not ok
    print("RESULT: %d PASS / %d FAIL" % (len(res) - bad, bad))
    return bad == 0

def norm(t):
    t = re.sub(r"^---\n.*?\n---\n", "", t.replace("\r\n", "\n"), flags=re.S)
    return "\n".join(l.rstrip() for l in re.sub(r"\n{3,}", "\n\n", t).strip().split("\n"))

def fetch(url, want_json=False):
    req = urllib.request.Request(url, headers={"User-Agent": "writeup-checker", "Accept": "application/json" if want_json else "*/*"})
    try:
        with urllib.request.urlopen(req, timeout=25) as r: return r.status, (r.read() if want_json else b"")
    except urllib.error.HTTPError as e: return e.code, b""
    except Exception as e: return type(e).__name__, b""

def online(ctx, f, published_url):
    ok = skip = bad = 0
    urls = sorted({u.rstrip(".,;:") for t in (f["art"], f["post"]) for u in URL.findall(t)})
    for u in urls:
        code, _ = fetch(u)
        if isinstance(code, int) and code < 400: print("PASS  reachable: " + u[:100]); ok += 1
        elif isinstance(code, int) and code in (403, 429): print("SKIP  rate-limited or refused (%s): %s" % (code, u[:100])); skip += 1
        else: print("FAIL  not reachable (%s): %s" % (code, u[:100])); bad += 1
    if published_url:
        m = re.match(r"https://dev\.to/([^/]+)/([^/?#]+)", published_url)
        code, data = fetch("https://dev.to/api/articles/%s/%s" % m.groups(), True) if m else ("bad-url", b"")
        body = json.loads(data).get("body_markdown") if isinstance(code, int) and code == 200 and data else None
        if body is None:
            print("SKIP  could not read the published body from the Dev.to API (%s); compare it by eye" % code); skip += 1
        else:
            a, b = norm(body).split("\n"), norm(f["art"]).split("\n")
            if a == b: print("PASS  the published article text equals the checked, rendered file"); ok += 1
            else:
                first = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
                print("FAIL  the published text differs from the checked file at line %d" % (first + 1)); bad += 1
    print("RESULT: %d PASS / %d FAIL / %d SKIP" % (ok, bad, skip))
    return bad == 0

def self_test(ctx):
    f = {k: open(p, encoding="utf-8").read() for k, p in FILES.items()}
    repo, big = ctx["repo"], "1234" + "5678" + "9012"
    npass = nfail = 0
    def trial(name, want, art=None, post=None, claims=None, rendered=None):
        nonlocal npass, nfail
        g = dict(f)
        if art: g["art_src"] = art(f["art_src"]); g["art"] = render(g["art_src"], ctx)
        if post: g["post_src"] = post(f["post_src"]); g["post"] = render(g["post_src"], ctx)
        if claims: g["claims"] = claims(f["claims"])
        if rendered: g["art"] = rendered(g["art"])
        failing = [l for l, ok, _ in full_check(ctx, g) if not ok]
        good = (not failing) if want is None else any(want in l for l in failing)
        print(("PASS  " if good else "FAIL  ") + name + ("" if good else "  [failing: %s]" % [x.split()[0] for x in failing]))
        npass, nfail = npass + good, nfail + (not good)
    add = lambda extra: (lambda s: s.rstrip("\n") + "\n\n" + extra + "\n")
    trial("S0  the unmodified write-up passes every check", None)
    trial("S1  an unknown claim id is caught", "K02", art=lambda s: s.replace("<!-- C04 -->", "<!-- C97 -->", 1))
    trial("S2  an untagged block is caught", "K01", art=lambda s: re.sub(r"\s*<!--\s*C04\s*-->", "", s, count=1))
    trial("S3  a figure in a narrative block is caught", "K03", art=add("I wrote 42 notes.\n<!-- R -->"))
    trial("S4  an unlisted figure in a claim block is caught", "K04", art=add("It took 77 runs.\n<!-- C04 -->"))
    trial("S5  a forbidden phrase is caught", "K06", art=add("This makes it secure.\n<!-- C04 -->"))
    trial("S6  a missing limits section is caught", "K05", art=lambda s: "\n".join(l for l in s.split("\n") if not re.search(r"<!--\s*L0\d\s*-->", l)))
    trial("S7  a private identifier is caught", "K07", art=add("reference " + big + "\n<!-- C04 -->"))
    trial("S8  a link to an unlisted site is caught", "K08", art=add("See https://example.org/page\n<!-- C04 -->"))
    trial("S9  a movable link to main is caught", "K08", art=add("https://github.com/%s/tree/main/docs\n<!-- C04 -->" % repo))
    trial("S10 a claim whose evidence string is missing is caught", "K11", claims=lambda s: s.replace("|ephemeral|", "|zz-not-in-the-file|", 1))
    trial("S11 a leftover placeholder is caught", "K09", art=add("<FILL: x>\n<!-- C04 -->"))
    trial("S12 a hand-edited rendered file is caught", "K12", rendered=lambda t: t + "\nextra line\n")
    trial("S13 a post claim that the article does not make is caught", "K10", claims=lambda s: s + "\nC98|test|README.md|rebuilds it byte for byte|-\n", post=add("- extra <!-- C98 -->"))
    trial("S14 an over-long post is caught", "K10", post=add(("x " * 1600) + "\n<!-- R -->"))
    trial("S15 an assertive word in a narrative block is caught", "K03", art=add("It is verified.\n<!-- R -->"))
    print("RESULT: %d PASS / %d FAIL" % (npass, nfail))
    return nfail == 0

def main():
    a = sys.argv[1:]
    mode = next((m for m in ("--map", "--render", "--check", "--online", "--self-test") if m in a), None)
    if not mode: sys.exit(__doc__)
    ctx = {"repo": os.environ.get("GH_REPO") or sys.exit("set GH_REPO"), "commit": os.environ.get("PACK_COMMIT") or sys.exit("set PACK_COMMIT"),
           "user": os.environ.get("DEVTO_USER") or sys.exit("set DEVTO_USER"), "article_url": os.environ.get("ARTICLE_URL") or None}
    if not re.fullmatch(r"[0-9a-f]{40}", ctx["commit"]): sys.exit("PACK_COMMIT must be 40 hex characters")
    if mode == "--map":
        claims = load_claims(open(FILES["claims"], encoding="utf-8").read())
        res = [("M %s %s" % (i, claims[i]["file"]), not evidence_problems(claims, [i], ctx["commit"]), "; ".join(evidence_problems(claims, [i], ctx["commit"]))) for i in sorted(claims)]
        sys.exit(0 if show(res) else 1)
    if mode == "--render":
        for src, out in (("art_src", "art"), ("post_src", "post")):
            open(FILES[out], "w", encoding="utf-8").write(render(open(FILES[src], encoding="utf-8").read(), ctx))
        print("rendered: %s and %s%s" % (FILES["art"], FILES["post"], "" if ctx["article_url"] else "  (post still has the article-URL placeholder)"))
        return
    f = {k: open(p, encoding="utf-8").read() for k, p in FILES.items() if os.path.exists(p)}
    if mode == "--self-test": sys.exit(0 if self_test(ctx) else 1)
    if mode == "--online":
        url = a[a.index("--published-url") + 1] if "--published-url" in a else None
        sys.exit(0 if online(ctx, f, url) else 1)
    claims = load_claims(f["claims"])
    _, body = split_front(f["art_src"])
    cited = {i for b in split_blocks(body) for i in (b["marker"] or []) if i in claims}
    print("INFO  article words: %d; claims cited: %d of %d; unused: %s" % (len(f["art"].split()), len(cited), len(claims), ", ".join(sorted(set(claims) - cited)) or "none"))
    print("INFO  post characters: %d" % len(f["post"]))
    sys.exit(0 if show(full_check(ctx, f, final="--final" in a)) else 1)

if __name__ == "__main__": main()

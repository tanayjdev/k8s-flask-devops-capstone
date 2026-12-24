#!/usr/bin/env python3
"""Documentation consistency checks (repository root). Usage: scripts/check-docs.py [--self-test]"""
import os, re, shutil, subprocess, sys, tempfile, yaml
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import packlib as P

README, ARCH, DESIGN = "secrets/README.md", "docs/december-2026/ci-architecture.md", "docs/december-2026/ci-design.md"
README_H = ("What this is", "Quick start", "Architecture", "Deployment", "Kubernetes Auth flow", "ServiceAccount, role and policy",
            "Runtime retrieval", "Configuration", "Error categories", "Logging and handling rules", "Testing", "Cleanup",
            "Troubleshooting", "Limits", "Files")
ARCH_H = ("Pipeline order", "Jobs and trust boundaries", "Verified action pins", "IAM trust restrictions", "Image digest workflow",
          "Failure semantics", "Evidence map", "Limits", "Reproduce")

def tracked():
    p = subprocess.run(["git", "ls-files", "--cached", "--others", "--exclude-standard"], capture_output=True, text=True)
    return set(p.stdout.split())

def section(text, title):
    m = re.search(r"^## %s\s*$(.*?)(?=^## |\Z)" % re.escape(title), text, re.M | re.S)
    return m.group(1) if m else ""

def checks(root, files):
    out = []
    def add(label, cond, detail=""): out.append((label, bool(cond), detail))
    def rd(rel):
        with open(os.path.join(root, rel), encoding="utf-8") as fh: return fh.read()
    env = {}
    for line in rd("secrets/lab.env").splitlines():
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1); env[k] = v.strip()
    docs = {README: rd(README), ARCH: rd(ARCH), DESIGN: rd(DESIGN)}
    readme, arch, design = docs[README], docs[ARCH], docs[DESIGN]
    code, app = rd(env["APP_DIR"] + "/vault_secrets.py"), rd(env["APP_FILE"])

    miss = [h for h in README_H if not re.search(r"^## %s\s*$" % re.escape(h), readme, re.M)]
    add("D1  README has every required section", not miss, ", ".join(miss))
    cfg = section(readme, "Configuration")
    doc_vars = set(re.findall(r"^\| (VAULT_[A-Z_]+) \|", cfg, re.M))
    code_vars = set(re.findall(r"""["'](VAULT_[A-Z_]+)["']""", code + "\n" + app))
    add("D2  the Configuration table lists exactly the VAULT_* variables the code reads", doc_vars == code_vars,
        "undocumented=%s unused=%s" % (sorted(code_vars - doc_vars), sorted(doc_vars - code_vars)))
    cl = re.search(r"def _classify.*?(?=^class |\Z)", code, re.M | re.S)
    cats = set(re.findall(r'VaultError\(\s*"([a-z_]+)"', code)) | set(re.findall(r'return "([a-z_]+)"', cl.group(0) if cl else ""))
    cats = {c for c in cats if not c.endswith("_")}
    undoc = sorted(c for c in cats if c not in readme)
    add("D3  every error category in the client is documented", len(cats) >= 14 and not undoc, "undocumented: %s (found %d)" % (undoc, len(cats)))
    bad = []
    for name, text in docs.items():
        for n, line in enumerate(text.splitlines(), 1):
            for m in P.MENTION.finditer(line):
                if not P.path_resolves(m.group(1), files):
                    bad.append("%s:%d %s" % (os.path.basename(name), n, m.group(1)))
    add("D4  every repository path the three documents cite exists", not bad, "; ".join(bad[:4]))
    qp = sorted({m.group(1).rstrip(".,;:)") for m in re.finditer(r"((?:scripts|secrets)/[A-Za-z0-9_./-]+)", section(readme, "Quick start"))})
    nok = [p for p in qp if p not in files or (p.endswith((".sh", ".py")) and not os.access(p, os.X_OK))]
    add("D5  Quick start cites only existing, executable files", "scripts/lab-up.sh" in qp and not nok, "problems: %s" % nok)
    g = subprocess.run([sys.executable, os.path.join(root, "scripts/gen-ci-architecture.py"), "--check", ARCH], cwd=root, capture_output=True, text=True)
    add("D6  the generated CI tables are current", g.returncode == 0, (g.stdout + g.stderr).strip()[-120:])
    add("D7  CI architecture has every required section and the generated block",
        all(re.search(r"^## %s\s*$" % re.escape(h), arch, re.M) for h in ARCH_H) and "BEGIN GENERATED" in arch and "END GENERATED" in arch)
    unf = [os.path.basename(n) for n, t in docs.items() if re.search(r"<FILL|@@[A-Z]+@@|IN PROGRESS|\bDRAFT\b|^Status: DESIGN", t, re.M)]
    add("D8  no placeholder, draft or unfinished marker", not unf, ", ".join(unf))
    setup, values, dep = rd("secrets/vault-setup.md"), rd("secrets/vault-values-dev.yaml"), rd("secrets/k8s/flask-deployment.yaml")
    pr = []
    if "hashicorp/vault " + env["CHART_VER"] not in setup: pr.append("chart version")
    if not re.search(r'tag: "%s"' % re.escape(env["VAULT_TAG"]), values): pr.append("vault image tag")
    if not re.search(r"containerPort: %s\b" % re.escape(env["APP_PORT"]), dep): pr.append("app port")
    if not re.search(r"image: %s\s*$" % re.escape(env["LAB_IMAGE"]), dep, re.M): pr.append("lab image")
    add("D9  secrets/lab.env agrees with the setup document, values file and Deployment", not pr, ", ".join(pr))
    leaks = [os.path.basename(n) + ":" + c for n, t in docs.items() for c in P.find_issues(t)
             if c.startswith("credential:") or c in ("account-id", "account-id-shaped-number", "registry-host")]
    add("D10 no credential shape, account ID or registry host in the documents", not leaks, ", ".join(leaks))
    need = sorted(f for f in files if re.fullmatch(r"scripts/(?:vault-|verify-vault|lab-)[A-Za-z0-9_.-]+\.(?:sh|py)", f))
    nm = [f for f in need if f not in readme]
    add("D11 every Vault and lab script is listed in the README", len(need) >= 7 and not nm, "unlisted: %s" % nm)
    rows = [r for r in section(readme, "Troubleshooting").splitlines() if r.startswith("|") and not re.match(r"^\|[-| ]+\|$", r)][1:]
    cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
    add("D12 troubleshooting table: at least 14 rows with four filled columns", len(cells) >= 14 and all(len(c) == 4 and all(c) for c in cells), "rows=%d" % len(cells))
    add("D13 the README states dev mode and not-production", bool(re.search(r"dev mode", readme, re.I) and re.search(r"not (a )?production", readme, re.I)))
    add("D14 plain HTTP is documented as lab only", any("VAULT_ALLOW_INSECURE_HTTP" in l and "lab" in l.lower() for l in cfg.splitlines()))
    jobs = yaml.safe_load(rd(".github/workflows/devsecops-ci.yml"))["jobs"]
    add("D15 the CI architecture document names every workflow job", all(("| %s |" % n) in arch for n in jobs))
    add("D16 the design document is final and records what changed", bool(re.search(r"^Status: FINAL", design, re.M)) and "## 11. Stretch extension as built" in design and "## 12. Differences between this design and the as-built pipeline" in design)
    add("D17 the README embeds the committed policy verbatim", rd("secrets/vault/flask-app-read.hcl").strip() in readme)
    return out

def self_test():
    files, base = tracked(), tempfile.mkdtemp(prefix="dec-docs-test.")
    env = {}
    for l in open("secrets/lab.env"):
        if "=" in l and not l.startswith("#"):
            k, v = l.split("=", 1); env[k] = v.strip()
    need = [README, ARCH, DESIGN, "secrets/lab.env", "secrets/vault-setup.md", "secrets/vault-values-dev.yaml", "secrets/k8s/flask-deployment.yaml",
            "secrets/vault/flask-app-read.hcl", ".github/workflows/devsecops-ci.yml", "docs/december-2026/action-pins.md",
            "docs/december-2026/tool-pins.md", "docs/december-2026/iam/oidc-trust-policy.sanitized.json",
            "docs/december-2026/iam/ecr-push-policy.sanitized.json", "scripts/gen-ci-architecture.py", "scripts/packlib.py",
            env["APP_FILE"], env["APP_DIR"] + "/vault_secrets.py"]
    try:
        for rel in need:
            dst = os.path.join(base, "orig", rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copy2(rel, dst)
        npass = nfail = 0
        def trial(name, want, rel=None, fn=None):
            nonlocal npass, nfail
            run = os.path.join(base, "run")
            shutil.rmtree(run, ignore_errors=True)
            shutil.copytree(os.path.join(base, "orig"), run)
            if rel:
                p = os.path.join(run, rel); s = open(p).read(); n = fn(s)
                assert n != s, "mutation changed nothing: " + name
                open(p, "w").write(n)
            failing = [l.split()[0] for l, ok, _ in checks(run, files) if not ok]
            good = (not failing) if want is None else (want in failing)
            print(("PASS  " if good else "FAIL  ") + name + ("" if good else "  [failing: %s]" % failing))
            npass, nfail = npass + good, nfail + (not good)
        trial("S0 the unmodified copy passes every check", None)
        trial("S1 an undocumented variable is caught", "D2", README, lambda s: re.sub(r"^\| VAULT_CACHE_TTL_SECONDS \|.*\n", "", s, flags=re.M))
        trial("S2 an undocumented error category is caught", "D3", README, lambda s: s.replace("secret_invalid", "secret_xx"))
        trial("S3 a dangling repository path is caught", "D4", README, lambda s: s + "\nSee scripts/does-not-exist.sh.\n")
        trial("S4 a stale generated block is caught", "D6", ARCH, lambda s: s.replace("## Jobs and trust boundaries", "## Jobs and trust boundaries (edited)", 1))
        trial("S5 an unfinished marker is caught", "D8", README, lambda s: s + "\n<FILL: x>\n")
        trial("S6 version drift is caught", "D9", "secrets/lab.env", lambda s: re.sub(r"^CHART_VER=.*$", "CHART_VER=0.0.0", s, flags=re.M))
        trial("S7 a dev-token literal is caught", "D10", README, lambda s: s + "\nVAULT_" + "TOKEN=root\n")
        print("RESULT: %d PASS / %d FAIL" % (npass, nfail))
        return nfail == 0
    finally:
        shutil.rmtree(base, ignore_errors=True)

if __name__ == "__main__":
    if "--self-test" in sys.argv[1:]:
        sys.exit(0 if self_test() else 1)
    res = checks(".", tracked())
    for label, ok, detail in res:
        print(("PASS  " if ok else "FAIL  ") + label + ("" if ok or not detail else "  [" + detail + "]"))
    bad = sum(1 for _, ok, _ in res if not ok)
    print("RESULT: %d PASS / %d FAIL" % (len(res) - bad, bad))
    sys.exit(1 if bad else 0)

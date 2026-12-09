#!/usr/bin/env python3
"""Workflow hardening audit.
Usage: scripts/audit-workflows.py [-v] [workflow.yml ...]
Prints FAIL lines (and PASS lines with -v). Exit code 1 if any check fails."""
import glob, os, re, sys

try:
    import yaml
except ImportError:
    sys.exit("PyYAML missing: pip install --user pyyaml")

verbose = "-v" in sys.argv[1:]
args = [a for a in sys.argv[1:] if a != "-v"]
files = args or sorted(glob.glob(".github/workflows/*.yml") + glob.glob(".github/workflows/*.yaml"))
pins_path = "docs/december-2026/action-pins.md"
pins_doc = open(pins_path).read() if os.path.exists(pins_path) else ""

SHA_USES = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+@([0-9a-f]{40})$")
STATIC = re.compile(r"aws-access-key-id|aws-secret-access-key|AWS_ACCESS_KEY_ID|AWS_SECRET_ACCESS_KEY|AWS_SESSION_TOKEN|AKIA[0-9A-Z]{16}", re.I)

def write_perms(p):
    if isinstance(p, str):
        return ["write-all"] if p == "write-all" else []
    return [k for k, v in (p or {}).items() if v == "write"]

def as_list(x):
    if x is None:
        return []
    return x if isinstance(x, list) else [x]

def audit(path):
    results = []
    def ok(name, cond, detail=""):
        results.append((bool(cond), name, detail))

    raw = open(path).read()
    code = "\n".join(l for l in raw.splitlines() if not l.lstrip().startswith("#"))
    try:
        doc = yaml.safe_load(raw)
    except Exception as e:
        return [(False, "YAML parses", str(e))]
    if not isinstance(doc, dict):
        return [(False, "YAML is a mapping", "")]

    jobs = doc.get("jobs") or {}
    top = doc.get("permissions")
    trig = doc.get(True, doc.get("on"))      # PyYAML parses the key "on" as boolean True
    trig_names = set(trig) if isinstance(trig, dict) else set(as_list(trig))

    ok("top-level permissions declared", top is not None)
    ok("top-level permissions grant no write", not write_perms(top), str(write_perms(top)))
    ok("defaults.run.shell is bash (-eo pipefail)", ((doc.get("defaults") or {}).get("run") or {}).get("shell") == "bash")
    ok("no static AWS credential names", not STATIC.search(code))
    ok("no :latest image tags", not re.search(r":latest\b", code))
    ok("no pull_request_target trigger", "pull_request_target" not in trig_names)
    ok("no continue-on-error overrides", not re.search(r"continue-on-error:\s*(?!false\b)", code))
    ok("no always()/failure() overrides", not re.search(r"\b(always|failure)\(\)", code))

    uses_all = []
    for jid, job in jobs.items():
        job = job or {}
        jp = job.get("permissions", top)
        bad = [x for x in write_perms(jp) if x != "id-token"]
        steps = job.get("steps") or []
        uses_aws = any(str(s.get("uses", "")).startswith("aws-actions/configure-aws-credentials@") for s in steps)
        ok(f"job {jid}: no write permissions (except id-token)", not bad, str(bad))
        ok(f"job {jid}: id-token write only where AWS OIDC is used",
           not (isinstance(jp, dict) and jp.get("id-token") == "write") or uses_aws)
        ok(f"job {jid}: timeout-minutes set", "timeout-minutes" in job)
        ok(f"job {jid}: runner is not a *-latest label", "-latest" not in str(job.get("runs-on", "")))
        if job.get("uses"):
            uses_all.append(str(job["uses"]))
        for s in steps:
            u = s.get("uses")
            nm = s.get("name") or u or "unnamed"
            if u:
                uses_all.append(str(u))
                if str(u).startswith("actions/checkout@"):
                    pc = str((s.get("with") or {}).get("persist-credentials")).lower()
                    ok(f"job {jid}: checkout sets persist-credentials false", pc == "false")
            r = s.get("run")
            if r:
                ok(f"job {jid} / {nm}: no expression inside run (script injection)", "${{" not in r)
                lines = [l.strip() for l in r.strip().splitlines() if l.strip() and not l.strip().startswith("#")]
                if len(lines) > 1:
                    ok(f"job {jid} / {nm}: multi-line run starts with set -e", lines[0].startswith("set -e"))

    for u in uses_all:
        if u.startswith("./"):
            continue
        if u.startswith("docker://"):
            ok(f"docker ref pinned by digest: {u}", "@sha256:" in u)
            continue
        m = SHA_USES.match(u)
        ok(f"pinned to 40-char SHA: {u}", m)
        if m:
            ok(f"SHA recorded in action-pins.md: {u.split('@')[0]}", m.group(1) in pins_doc)

    if os.path.basename(path) == "devsecops-ci.yml":
        idj = [j for j, jb in jobs.items()
               if isinstance((jb or {}).get("permissions"), dict) and jb["permissions"].get("id-token") == "write"]
        ok("design: exactly one job has id-token write", len(idj) == 1)
        if idj:
            pub = jobs[idj[0]]
            ok("design: id-token job needs build-scan", "build-scan" in as_list(pub.get("needs")))
            ok("design: id-token job restricted to push on main", "refs/heads/main" in str(pub.get("if", "")))
        bs = jobs.get("build-scan") or {}
        ok("design: build-scan has no AWS/ECR/OIDC", not re.search(r"\b(aws|ecr)\b|id-token|amazonaws", yaml.dump(bs), re.I))
        bsteps = bs.get("steps") or []
        ti = next((i for i, s in enumerate(bsteps) if str(s.get("uses", "")).startswith("aquasecurity/trivy-action@")), None)
        ui = next((i for i, s in enumerate(bsteps) if str(s.get("uses", "")).startswith("actions/upload-artifact@")), None)
        ok("design: Trivy step precedes artifact upload", ti is not None and ui is not None and ti < ui)
        tw = (bsteps[ti].get("with") or {}) if ti is not None else {}
        ok("design: Trivy exit-code 1 and severity CRITICAL,HIGH",
           str(tw.get("exit-code")) == "1" and tw.get("severity") == "CRITICAL,HIGH")
    return results

total_fail = 0
for f in files:
    res = audit(f)
    nf = sum(1 for good, _, _ in res if not good)
    total_fail += nf
    print(f"== {f}: {len(res) - nf} PASS / {nf} FAIL")
    for good, name, detail in res:
        if verbose or not good:
            print(f"{'PASS' if good else 'FAIL'}  {name}" + (f"  [{detail}]" if detail and not good else ""))
print(f"RESULT: {total_fail} failing check(s) across {len(files)} workflow file(s)")
sys.exit(1 if total_fail else 0)

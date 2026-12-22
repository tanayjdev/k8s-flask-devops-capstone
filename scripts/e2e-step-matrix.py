#!/usr/bin/env python3
"""Compare the CI workflow's declared steps with what one run actually executed.
Usage: GH_REPO=owner/repo scripts/e2e-step-matrix.py RUN_ID [--md FILE]"""
import datetime as dt
import json
import os
import subprocess
import sys
import yaml

os.environ.pop("GITHUB_TOKEN", None)

def sh(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        sys.exit("command failed: %s\n%s" % (" ".join(cmd), p.stderr.strip()[:300]))
    return p.stdout

repo = os.environ.get("GH_REPO") or sys.exit("set GH_REPO")
args = sys.argv[1:]
md_path = None
if "--md" in args:
    i = args.index("--md")
    md_path = args[i + 1]
    del args[i:i + 2]
if len(args) != 1 or not args[0].isdigit():
    sys.exit(__doc__)
run_id = args[0]
run = json.loads(sh(["gh", "api", "repos/%s/actions/runs/%s" % (repo, run_id)]))
sha = run["head_sha"]
wf = yaml.safe_load(sh(["git", "show", "%s:.github/workflows/devsecops-ci.yml" % sha]))
jobs = {j["name"]: j for j in json.loads(sh(["gh", "api", "repos/%s/actions/runs/%s/jobs?per_page=100" % (repo, run_id)]))["jobs"]}
ts = lambda v: dt.datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp()
auto = lambda n: n in ("Set up job", "Complete job") or n.startswith("Post ")
passed = failed = 0
md = ["| Job | Step | Result | Seconds |", "|-----|------|--------|---------|"]

def check(name, cond, detail=""):
    global passed, failed
    if cond:
        passed += 1
        print("PASS  " + name)
    else:
        failed += 1
        print("FAIL  " + name + ("  [" + detail + "]" if detail else ""))

for jid, job in wf["jobs"].items():
    j = jobs.get(jid)
    check("job %s exists and concluded success" % jid, j is not None and j.get("conclusion") == "success",
          (j or {}).get("conclusion", "missing"))
    if j is None:
        continue
    actual = {s["name"]: s for s in j["steps"]}
    declared = [s["name"] for s in job["steps"]]
    for n in declared:
        s = actual.get(n)
        secs = ""
        if s and s.get("started_at") and s.get("completed_at"):
            secs = "%.0f" % (ts(s["completed_at"]) - ts(s["started_at"]))
        check("%s / %s" % (jid, n), s is not None and s.get("conclusion") == "success", (s or {}).get("conclusion", "missing"))
        md.append("| %s | %s | %s | %s |" % (jid, n, (s or {}).get("conclusion", "missing"), secs))
    extra = [n for n in actual if n not in declared and not auto(n)]
    check("job %s ran no undeclared step" % jid, not extra, ", ".join(extra))
print("INFO  run wall-clock (created to updated): %.0f seconds; commit %s" % (ts(run["updated_at"]) - ts(run["created_at"]), sha[:12]))
print("RESULT: %d PASS / %d FAIL" % (passed, failed))
if md_path:
    open(md_path, "w").write("\n".join(md) + "\n")
sys.exit(1 if failed else 0)

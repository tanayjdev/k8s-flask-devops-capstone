#!/usr/bin/env bash
set -uo pipefail
unset GITHUB_TOKEN
: "${GH_REPO:?set GH_REPO}"; run=${1:?usage: $0 RUN_ID}
tmp=$(mktemp); trap 'rm -f "$tmp"' EXIT
gh api "repos/${GH_REPO}/actions/runs/${run}/jobs?per_page=100" > "$tmp" || { echo "cannot read the run's jobs"; exit 2; }
python3 - "$tmp" <<'PY'
import datetime as d, json, sys
jobs = {j["name"]: j for j in json.load(open(sys.argv[1]))["jobs"]}
P = lambda v: d.datetime.fromisoformat(v.replace("Z", "+00:00")).timestamp()
def step(job, prefix):
    for s in (jobs.get(job) or {}).get("steps", []):
        if s["name"].startswith(prefix):
            return s
    return None
bad = total = 0
def check(name, cond, detail=""):
    global bad, total
    total += 1
    if cond:
        print("PASS  " + name)
    else:
        bad += 1
        print("FAIL  " + name + ("  [" + detail + "]" if detail else ""))
def ts(obj, field):
    v = (obj or {}).get(field)
    return P(v) if v else None
def ordered(name, a, fa, b, fb):
    x, y = ts(a, fa), ts(b, fb)
    check(name, x is not None and y is not None and x <= y,
          "missing timestamp" if x is None or y is None else "%s is %.0fs after %s" % (fa, x - y, fb))
need = ("build-scan", "sbom", "publish", "evidence")
check("all four jobs succeeded", all((jobs.get(n) or {}).get("conclusion") == "success" for n in need),
      ", ".join("%s=%s" % (n, (jobs.get(n) or {}).get("conclusion")) for n in need))
bs, sb, pb, ev = (jobs.get(n) for n in need)
trivy = step("build-scan", "S3 Trivy")
s4, s6, s6b, s6c = (step("publish", p) for p in ("S4 OIDC", "S6 tag and push", "S6b", "S6c"))
s8, s9, s9b = (step("publish", p) for p in ("S8 sign", "S9 verify", "S9b"))
check("the Trivy step succeeded (the Must gate)", (trivy or {}).get("conclusion") == "success")
ordered("build-scan completed before sbom started", bs, "completed_at", sb, "started_at")
ordered("build-scan completed before publish started", bs, "completed_at", pb, "started_at")
ordered("the Trivy step completed before AWS authentication started", trivy, "completed_at", s4, "started_at")
ordered("the push completed before signing started", s6, "completed_at", s8, "started_at")
ordered("the registry digest cross-check completed before signing started", s6b, "completed_at", s8, "started_at")
ordered("binding to the scanned image completed before signing started", s6c, "completed_at", s8, "started_at")
check("signing and verification both succeeded", (s8 or {}).get("conclusion") == "success" and (s9 or {}).get("conclusion") == "success")
ordered("signing completed before verification started", s8, "completed_at", s9, "started_at")
ordered("verification completed before the negative control started", s9, "completed_at", s9b, "started_at")
ordered("publish completed before evidence started", pb, "completed_at", ev, "started_at")
ordered("sbom completed before evidence started", sb, "completed_at", ev, "started_at")
a, b = ts(s4, "started_at"), ts(s9b, "completed_at")
check("AWS session budget: OIDC start to last publish step end is under 900 seconds",
      a is not None and b is not None and b - a < 900, "n/a" if a is None or b is None else "%.0fs" % (b - a))
if a and b:
    print("INFO  AWS-credential window used by publish: %.0f of 900 seconds" % (b - a))
print("RESULT: %d PASS / %d FAIL" % (total - bad, bad))
sys.exit(1 if bad else 0)
PY

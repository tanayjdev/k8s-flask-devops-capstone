#!/usr/bin/env python3
"""Run ONE step's run: body from the CI workflow locally, for rehearsal."""
import os, subprocess, sys, tempfile, yaml

W = ".github/workflows/devsecops-ci.yml"
args = sys.argv[1:]
if not args:
    sys.exit(__doc__)
prefix = args.pop(0)
cwd = None
if args[:1] == ["--cwd"]:
    cwd, args = args[1], args[2:]
env = {k: os.environ[k] for k in ("PATH", "HOME", "DOCKER_CONFIG", "TMPDIR") if k in os.environ}
for a in args:
    k, sep, v = a.partition("=")
    if not sep:
        sys.exit("bad argument (expected KEY=VALUE): " + k)
    env[k] = v
doc = yaml.safe_load(open(W))
found = [s for j in doc["jobs"].values() for s in (j.get("steps") or [])
         if str(s.get("name", "")).startswith(prefix) and "run" in s]
if len(found) != 1:
    sys.exit("step prefix %r matched %d run steps" % (prefix, len(found)))
work = cwd or tempfile.mkdtemp(prefix="dec-d22-step.")
out = tempfile.NamedTemporaryFile("w+", delete=False)
summ = tempfile.NamedTemporaryFile("w+", delete=False)
env["GITHUB_OUTPUT"], env["GITHUB_STEP_SUMMARY"] = out.name, summ.name
p = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", found[0]["run"]], cwd=work, env=env)
print("--- step outputs ---")
print(open(out.name).read().rstrip() or "(none)")
os.unlink(out.name); os.unlink(summ.name)
sys.exit(p.returncode)

#!/usr/bin/env python3
"""Review the ECR repository against the pipeline's push history (read-only)."""
import datetime as dt
import json
import os
import re
import subprocess
import sys

ECR = os.environ.get("ECR_REPO")
GH = os.environ.get("GH_REPO")
if not ECR or not GH:
    sys.exit("set ECR_REPO and GH_REPO")
ABSENT = os.environ.get("ABSENT_SHAS", "").split()
BASELINE = os.environ.get("BASELINE_DIGESTS")
EXPECT_NEW = os.environ.get("EXPECT_NEW_TAG")
counts = {"pass": 0, "fail": 0}


def check(name, cond, detail=""):
    if cond:
        counts["pass"] += 1
        print("PASS  " + name)
    else:
        counts["fail"] += 1
        print("FAIL  " + name + ("  [" + detail + "]" if detail else ""))


def sh(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, p.stdout.strip()


def parse_ts(value):
    if isinstance(value, (int, float)):
        return dt.datetime.fromtimestamp(value, dt.timezone.utc)
    return dt.datetime.fromisoformat(re.sub(r"\.\d+", "", str(value)).replace("Z", "+00:00"))


rc, out = sh(["aws", "ecr", "describe-images", "--repository-name", ECR, "--output", "json"])
if rc != 0 or not out:
    sys.exit("FAIL  cannot read ECR images (aws ecr describe-images)")
images = [{"digest": d["imageDigest"], "tags": d.get("imageTags", []), "pushed": parse_ts(d["imagePushedAt"])}
          for d in json.loads(out)["imageDetails"]]
by_tag = {t: i for i in images for t in i["tags"]}

rc, out = sh(["aws", "ecr", "describe-repositories", "--repository-names", ECR,
              "--query", "repositories[0].imageTagMutability", "--output", "text"])
check("repository tag mutability is IMMUTABLE", out == "IMMUTABLE", out)

rc, out = sh(["gh", "run", "list", "--repo", GH, "--branch", "main", "--workflow", "devsecops-ci.yml",
              "--event", "push", "--status", "success", "--limit", "100", "--json", "databaseId,headSha"])
runs = json.loads(out) if rc == 0 and out else []
pushed, unread = {}, 0
for r in runs:
    rc, jo = sh(["gh", "api", "repos/%s/actions/runs/%s/jobs" % (GH, r["databaseId"])])
    if rc != 0 or not jo:
        unread += 1
        continue
    for job in json.loads(jo).get("jobs", []):
        if job.get("name") == "publish":
            for st in job.get("steps", []):
                if st.get("name", "").startswith("S6 tag and push") and st.get("conclusion") == "success":
                    pushed[r["headSha"]] = r["databaseId"]
check("job records readable for every successful run on main", unread == 0, "%d unreadable" % unread)

first = min((by_tag[s]["pushed"] for s in pushed if s in by_tag), default=None)
check("at least one pipeline push is recorded and present in ECR", first is not None)
era = [i for i in images if first is not None and i["pushed"] >= first]
older = [i for i in images if i not in era]
print("INFO  images in ECR: %d total, %d before the first pipeline push, %d in the pipeline era"
      % (len(images), len(older), len(era)))
if older:
    print("INFO  pre-pipeline tags (listed, not judged): "
          + ", ".join(sorted({t[:12] for i in older for t in i["tags"]}) or ["<untagged only>"]))

not_one = [i["digest"][7:19] for i in era if len(i["tags"]) != 1]
check("every pipeline-era image has exactly one tag", not not_one, "digests: " + ", ".join(not_one))
era_tags = sorted({t for i in era for t in i["tags"]})
not_sha = [t for t in era_tags if not re.fullmatch(r"[0-9a-f]{40}", t)]
check("every pipeline-era tag is a 40-character lowercase hex commit SHA", not not_sha, ", ".join(not_sha))
unexplained = [t[:12] for t in era_tags if t not in pushed]
check("every pipeline-era tag is explained by a successful publish run on main", not unexplained,
      "unexplained: " + ", ".join(unexplained))
no_image = [s[:12] for s in pushed if s not in by_tag]
check("every successful publish run has its image in ECR", not no_image, "missing: " + ", ".join(no_image))

subprocess.run(["git", "fetch", "-q", "origin", "main"], capture_output=True)


def on_main(sha):
    if subprocess.run(["git", "cat-file", "-e", sha + "^{commit}"], capture_output=True).returncode != 0:
        return False
    return subprocess.run(["git", "merge-base", "--is-ancestor", sha, "origin/main"],
                          capture_output=True).returncode == 0


off_main = [t[:12] for t in era_tags if not on_main(t)]
check("every pipeline-era tag is a commit on origin/main", not off_main, ", ".join(off_main))

if ABSENT:
    present = [s[:12] for s in ABSENT if s in by_tag]
    check("%d commit(s) that must have no image have none" % len(ABSENT), not present, "present: " + ", ".join(present))
else:
    print("INFO  no never-pushed commits were listed")

if BASELINE:
    base = set(open(BASELINE).read().split())
    cur = {i["digest"] for i in images}
    added, removed = cur - base, base - cur
    if EXPECT_NEW:
        added_tags = [t for i in images if i["digest"] in added for t in i["tags"]]
        check("digest set is the baseline plus exactly one new image tagged with the expected commit",
              not removed and len(added) == 1 and added_tags == [EXPECT_NEW],
              "added=%d removed=%d" % (len(added), len(removed)))
    else:
        check("digest set is identical to the baseline (nothing added or removed)", not added and not removed,
              "added=%d removed=%d" % (len(added), len(removed)))

print("RESULT: %d PASS / %d FAIL" % (counts["pass"], counts["fail"]))
sys.exit(1 if counts["fail"] else 0)

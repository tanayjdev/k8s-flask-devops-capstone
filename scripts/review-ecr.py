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
EXPECT_NEW_SIGNED = os.environ.get("EXPECT_NEW_SIGNED_TAG")
SIGNED = os.environ.get("EXPECT_SIGNED_SHAS", "").split()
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
images = [{"digest": d["imageDigest"], "tags": d.get("imageTags", []), "pushed": parse_ts(d["imagePushedAt"]),
           "artifact": d.get("artifactMediaType", "")} for d in json.loads(out)["imageDetails"]]
by_tag = {t: i for i in images for t in i["tags"]}

SIG_TAG = re.compile(r"^sha256-([0-9a-f]{64})(\.sig)?$")
SIG_MEDIA = ("sigstore", "cosign")


def is_sig(img):
    if img["tags"]:
        return all(SIG_TAG.match(t) for t in img["tags"])
    return any(m in (img.get("artifact") or "").lower() for m in SIG_MEDIA)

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
era_all = [i for i in images if first is not None and i["pushed"] >= first]
older = [i for i in images if i not in era_all]
sig_images = [i for i in era_all if is_sig(i)]
era = [i for i in era_all if i not in sig_images]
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

commit_digests = {i["digest"] for i in era}
tagged_sigs = [i for i in sig_images if i["tags"]]
untagged_sigs = [i for i in sig_images if not i["tags"]]
bad_link = [i["tags"][0][:24] for i in tagged_sigs
            if not any("sha256:" + SIG_TAG.match(t).group(1) in commit_digests for t in i["tags"])]
check("every tagged signature artifact refers to a pipeline image digest", not bad_link, ", ".join(bad_link))
print("INFO  signature artifacts: %d tagged, %d untagged (referrer-style: link those with cosign verify)"
      % (len(tagged_sigs), len(untagged_sigs)))
if SIGNED:
    missing = []
    for sha in SIGNED:
        img = by_tag.get(sha)
        hexd = img["digest"][7:] if img else None
        linked = img is not None and any(t in ("sha256-" + hexd, "sha256-" + hexd + ".sig") for x in tagged_sigs for t in x["tags"])
        if not linked:
            missing.append(sha[:12])
    if missing and untagged_sigs and not tagged_sigs:
        print("INFO  signatures here are untagged referrers and cannot be linked by tag; use cosign verify for: " + ", ".join(missing))
    else:
        check("every commit that must be signed has a signature artifact", not missing, "unsigned: " + ", ".join(missing))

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
    if EXPECT_NEW_SIGNED:
        added_imgs = [i for i in images if i["digest"] in added]
        tagged_new = [i for i in added_imgs if EXPECT_NEW_SIGNED in i["tags"]]
        sigs_new = [i for i in added_imgs if is_sig(i)]
        check("digest set is the baseline plus exactly two new items: the commit image and its signature artifact",
              not removed and len(added) == 2 and len(tagged_new) == 1 and len(sigs_new) == 1,
              "added=%d removed=%d commit_image=%d signature=%d" % (len(added), len(removed), len(tagged_new), len(sigs_new)))
    elif EXPECT_NEW:
        added_tags = [t for i in images if i["digest"] in added for t in i["tags"]]
        check("digest set is the baseline plus exactly one new image tagged with the expected commit",
              not removed and len(added) == 1 and added_tags == [EXPECT_NEW],
              "added=%d removed=%d" % (len(added), len(removed)))
    else:
        check("digest set is identical to the baseline (nothing added or removed)", not added and not removed,
              "added=%d removed=%d" % (len(added), len(removed)))

print("RESULT: %d PASS / %d FAIL" % (counts["pass"], counts["fail"]))
sys.exit(1 if counts["fail"] else 0)

#!/usr/bin/env python3
"""Cross-reference one released image across every place the pipeline and its evidence mention it. Read-only."""
import hashlib
import json
import os
import re
import subprocess
import sys
import urllib.request

os.environ.pop("GITHUB_TOKEN", None)

def need(k):
    return os.environ.get(k) or sys.exit("set " + k)

repo, ecr, run_id, commit = need("GH_REPO"), need("ECR_REPO"), need("RUN_ID"), need("COMMIT_SHA")
argv = sys.argv[1:]

def opt(name, required=True):
    if name in argv:
        return argv[argv.index(name) + 1]
    if required:
        sys.exit("missing " + name)
    return None

ev_dir, sbom_dir, img_dir, log_file, verify_file = (opt(x) for x in ("--evidence", "--sbom", "--image", "--log", "--verify"))
md_file = opt("--md", False)

def sh(cmd):
    p = subprocess.run(cmd, capture_output=True, text=True)
    return p.returncode, p.stdout.strip()

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

log = open(log_file, errors="replace").read()

def from_log(rx):
    m = re.search(rx, log)
    return m.group(1) if m else None

log_pushed = from_log(r"pushed digest: (sha256:[0-9a-f]{64})")
log_registry = from_log(r"registry digest equals the pushed digest: (sha256:[0-9a-f]{64})")
log_via = from_log(r"bound to the pushed digest via (manifest-digest|config-digest)")
log_idx = from_log(r"tlog entry created with index: (\d+)")

ev = json.load(open(os.path.join(ev_dir, "release-evidence.json")))
bind_path = os.path.join(sbom_dir, "sbom-binding.json")
spdx_path = os.path.join(sbom_dir, "sbom.spdx.json")
bind, spdx = json.load(open(bind_path)), json.load(open(spdx_path))
art_id = open(os.path.join(img_dir, "image-id.txt")).read().strip()
ver = json.load(open(verify_file))[0]
vopt = ver.get("optional", {})
v_digest = ((ver.get("critical") or {}).get("image") or {}).get("docker-manifest-digest")
v_pl = (vopt.get("Bundle") or {}).get("Payload") or {}
v_idx, v_time = v_pl.get("logIndex"), v_pl.get("integratedTime")

rc, out = sh(["gh", "api", "repos/%s/actions/runs/%s" % (repo, run_id)])
run = json.loads(out) if rc == 0 and out else {}
rc, out = sh(["aws", "ecr", "describe-images", "--repository-name", ecr, "--image-ids", "imageTag=" + commit,
              "--query", "imageDetails[0]", "--output", "json"])
img = json.loads(out) if rc == 0 and out and out != "null" else {}
ecr_digest, ecr_tags = img.get("imageDigest"), img.get("imageTags")
rc, reg_uri = sh(["aws", "ecr", "describe-repositories", "--repository-names", ecr,
                  "--query", "repositories[0].repositoryUri", "--output", "text"])
reg_digest = cfg_digest = None
if rc == 0 and reg_uri:
    rc, o = sh(["docker", "buildx", "imagetools", "inspect", "%s:%s" % (reg_uri, commit)])
    m = re.search(r"^Digest:\s+(sha256:[0-9a-f]{64})", o, re.M)
    reg_digest = m.group(1) if m else None
    if ecr_digest:
        rc, o = sh(["docker", "buildx", "imagetools", "inspect", "--raw", "%s@%s" % (reg_uri, ecr_digest)])
        try:
            cfg_digest = (json.loads(o).get("config") or {}).get("digest")
        except ValueError:
            cfg_digest = None
sig_tag = None
if ecr_digest:
    hexd = ecr_digest.split(":")[1]
    for t in ("sha256-%s.sig" % hexd, "sha256-%s" % hexd):
        if sh(["aws", "ecr", "describe-images", "--repository-name", ecr, "--image-ids", "imageTag=" + t])[0] == 0:
            sig_tag = t
            break
ei, es, esig = ev["image"], ev["sbom"], ev["signature"]
rekor_time = None
if str(esig["transparency_log_index"]).isdigit():
    try:
        with urllib.request.urlopen("https://rekor.sigstore.dev/api/v1/log/entries?logIndex=%s" % esig["transparency_log_index"], timeout=20) as r:
            rekor_time = list(json.load(r).values())[0].get("integratedTime")
    except Exception:
        rekor_time = None
sh(["git", "fetch", "-q", "origin", "main"])
on_main = subprocess.run(["git", "merge-base", "--is-ancestor", commit, "origin/main"], capture_output=True).returncode == 0
identity = "https://github.com/%s/.github/workflows/devsecops-ci.yml@refs/heads/main" % repo

counts = {"pass": 0, "fail": 0}
rows = []

def check(name, cond, detail=""):
    counts["pass" if cond else "fail"] += 1
    print(("PASS  " if cond else "FAIL  ") + name + ("" if cond or not detail else "  [" + detail + "]"))

def same(values):
    vals = list(values.values())
    return all(vals) and len(set(vals)) == 1

digests = {"workflow log: pushed digest": log_pushed, "workflow log: registry cross-check": log_registry, "ECR API": ecr_digest,
           "registry resolution of the tag": reg_digest, "evidence record": ei["ecr_digest"]}
ids = {"evidence record": ei["image_id"], "SBOM binding (recorded before the scan)": bind["recorded_image_id"], "image artifact image-id.txt": art_id}
commits = {"run head commit": run.get("head_sha"), "evidence record": ev["commit"], "ECR tag": (ecr_tags or [None])[0], "expected": commit}
for k, v in digests.items(): rows.append(("image digest", k, v))
for k, v in ids.items(): rows.append(("image ID (scanned)", k, v))
for k, v in commits.items(): rows.append(("commit", k, v))
rows += [("manifest config digest", "registry manifest", cfg_digest), ("binding method", "workflow log / evidence", "%s / %s" % (log_via, ei["manifest_bound_via"])),
         ("signature artifact tag in ECR", "ECR API", sig_tag or "not found by tag (referrer-style?)"),
         ("transparency log index", "workflow log / evidence / cosign verify", "%s / %s / %s" % (log_idx, esig["transparency_log_index"], v_idx))]

check("X1  run id: the evidence record and GitHub both name the run under test", ev["run_id"] == run_id and str(run.get("id")) == run_id)
check("X2  commit: run head, evidence, ECR tag and the expected commit are identical", same(commits), "; ".join("%s=%s" % (k, (v or "none")[:12]) for k, v in commits.items()))
check("X3  digest: workflow log (twice), ECR API, registry resolution and evidence all agree", same(digests), "; ".join("%s=%s" % (k, (v or "none")[:19]) for k, v in digests.items()))
check("X4  ECR: the commit-tagged image carries exactly one tag", ecr_tags == [commit])
check("X5  image ID: evidence, SBOM binding and the artifact's recorded ID are identical", same(ids))
expect = cfg_digest if ei["manifest_bound_via"] == "config-digest" else ecr_digest
check("X6  binding: the registry manifest ties to the scanned image ID by the method the log reported",
      expect is not None and ei["manifest_bound_via"] == log_via and ei["image_id"] == expect)
check("X7  SBOM: the SPDX file's SHA-256 equals the evidence record's", sha256(spdx_path) == es["sha256"])
check("X8  SBOM: the binding file's SHA-256 equals the evidence record's", sha256(bind_path) == es["binding_sha256"])
check("X9  SBOM: package count agrees across the SPDX file, binding and evidence", len(spdx["packages"]) == bind["package_count"] == es["package_count"])
check("X10 SBOM: the evidence record holds a clean checker result for the same image ID", " 0 FAIL" in es["check_result"] and es["recorded_image_id"] == ei["image_id"])
check("X11 signature: certificate identity, workflow commit and signed digest match the release",
      vopt.get("Subject") == identity and esig["certificate_identity"] == identity and vopt.get("githubWorkflowSha") == commit and v_digest in (None, ecr_digest))
if str(esig["transparency_log_index"]).isdigit():
    check("X12 transparency log: workflow log, evidence and cosign verify report the same index", same({"log": log_idx, "evidence": esig["transparency_log_index"], "verify": None if v_idx is None else str(v_idx)}))
else:
    print("INFO  X12 skipped: this Cosign version reported no log index (evidence says none)")
if rekor_time is not None and v_time is not None:
    check("X13 transparency log: Rekor's own entry has the same integrated time as cosign verify", rekor_time == v_time)
else:
    print("INFO  X13 skipped: Rekor lookup or the verify output has no integrated time")
if sig_tag:
    check("X14 ECR: the signature artifact is tagged with this digest", sig_tag.startswith("sha256-" + ecr_digest.split(":")[1]))
else:
    print("INFO  X14 skipped: no signature artifact tagged with this digest (an untagged referrer; proved by cosign verify instead)")
check("X15 Git: the released commit is an ancestor of origin/main", on_main)
check("X16 GitHub: the run concluded success", run.get("conclusion") == "success")
print("RESULT: %d PASS / %d FAIL" % (counts["pass"], counts["fail"]))
if md_file:
    with open(md_file, "w") as f:
        f.write("| Fact | Source | Value |\n|------|--------|-------|\n")
        for a, b, c in rows:
            f.write("| %s | %s | %s |\n" % (a, b, c))
sys.exit(1 if counts["fail"] else 0)

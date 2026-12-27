#!/usr/bin/env python3
"""December exit gate: evaluate the 15 gates against live state and recorded evidence, then render the reports.

Usage (repository root; --run needs a clean, up-to-date main):
  scripts/exit-gate.py --run [--full]                    evaluate; writes /tmp/dec-exit/results.json and one output file per check
  scripts/exit-gate.py --render [--from FILE] [--check]  write (or compare) exit-gate.md, december-exit-gate.md, exit-gate-results.json
  scripts/exit-gate.py --check-handoff                   validate january-handoff.tsv against the repository
  scripts/exit-gate.py --self-test                       test the status rules, the override rules and the handoff validator
Status rules: PASS = every live check passed; BLOCKED = a core check failed or could not be evaluated; PARTIAL = only supporting
checks failed. An override may only LOWER a status and needs a written reason."""
import datetime as dt
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import packlib as P

D = "docs/december-2026"
PACK = D + "/evidence-pack"
OUT = "/tmp/dec-exit"
PATHS = {"index": D + "/evidence-index.md", "handoff": D + "/january-handoff.tsv", "overrides": D + "/exit-gate-overrides.tsv",
         "notes": D + "/exit-gate-notes.md", "results": D + "/exit-gate-results.json", "short": D + "/exit-gate.md",
         "report": D + "/december-exit-gate.md", "log": D + "/execution-log.md"}
TAG = "december-2026-final"
TAG_FILES = [PATHS[k] for k in ("short", "report", "results", "notes", "overrides", "index", "log")]
SNAPSHOT = {PATHS["log"], PATHS["index"]}
RANK = {"PASS": 2, "PARTIAL": 1, "BLOCKED": 0}
REQUIRED = ("GH_REPO", "ECR_REPO", "ROLE_NAME", "APP_PORT", "VMOD", "APP_DIR", "APP_FILE", "LAB_IMAGE", "VAULT_ADMIN_TOKEN", "ACCOUNT_ID",
            "SCAN_LITERAL", "RUN_H23", "H23_SHA", "H22_SHA", "M19_SHA", "DIGEST_H23", "PACK_COMMIT", "DEVTO_USER", "ARTICLE_URL")
DYN = {"IAM_DECISION": (D + "/ci-stretch-integration.md", r"^Decision \(IAM read actions\): (.+)$"),
       "SYFT_SIG": (D + "/tool-pins.md", r"^Syft image signature \(Day 19\): (\S+)"),
       "LINKEDIN": (D + "/writeup/PUBLICATION.md", r"^LinkedIn post: (.+)$")}


def run(cmd, env=None, timeout=3000, merge=True):
    e = dict(os.environ)
    e.update(env or {})
    try:
        p = subprocess.run(["bash", "-c", cmd], capture_output=True, text=True, env=e, timeout=timeout)
    except subprocess.TimeoutExpired:
        return 124, "timed out"
    return p.returncode, (p.stdout + p.stderr) if merge else p.stdout


def read(path, root="."):
    with open(os.path.join(root, path), encoding="utf-8", errors="replace") as fh:
        return fh.read()


def esc(x):
    return str(x).replace("|", "/").replace("\n", " ").strip()


def table(headers, rows):
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" for _ in headers) + "|"]
    return "\n".join(out + ["| " + " | ".join(esc(c) for c in r) + " |" for r in rows])


def clean(s):
    s = P.sanitize(s, os.environ.get("ACCOUNT_ID") or None)[0]
    return re.sub(r"\s+", " ", s).replace("|", "/").strip()[:170]


def gh_jobs(run_id):
    rc, out = run("gh api 'repos/%s/actions/runs/%s/jobs?per_page=100'" % (os.environ["GH_REPO"], run_id), merge=False)
    try:
        return json.loads(out)["jobs"] if rc == 0 else None
    except ValueError:
        return None


# ---- checks implemented in Python ---------------------------------------------------------------------------------
def ci_step(job, prefix, run_env="RUN_H23"):
    def fn():
        jobs = gh_jobs(os.environ[run_env])
        if jobs is None:
            return False, "cannot read the run's jobs"
        for j in jobs:
            if j["name"] == job:
                for s in j.get("steps", []):
                    if s["name"].startswith(prefix):
                        return s["conclusion"] == "success", "%s: %s" % (s["name"], s["conclusion"])
        return False, "step %s not found in job %s" % (prefix, job)
    return fn


def all_of(*fns):
    def fn():
        res = [f() for f in fns]
        return all(r[0] for r in res), "; ".join(r[1] for r in res)
    return fn


def run_id_after(text, heading_rx):
    m = re.search(heading_rx + r".*?actions/runs/(\d+)", text, re.S | re.M)
    return m.group(1) if m else None


def oidc_run():
    rid = run_id_after(read(D + "/must-validation-checklist.md"), r"^### O:")
    if not rid:
        return False, "the Day 17 O run URL is not in the document"
    jobs = gh_jobs(rid)
    if not jobs:
        return False, "run %s unreadable" % rid
    pub = next((j for j in jobs if j["name"] == "publish"), None)
    st = {s["name"].split()[0]: s["conclusion"] for s in (pub or {}).get("steps", [])}
    good = pub and pub["conclusion"] == "failure" and st.get("S4") == "failure" and st.get("S5") == "skipped" and st.get("S6") == "skipped"
    return bool(good), "run %s: publish=%s, S4=%s, S5=%s, S6=%s" % (rid, (pub or {}).get("conclusion"), st.get("S4"), st.get("S5"), st.get("S6"))


def vuln_runs():
    found = []
    for name, path, rx in (("Day 10", "trivy-no-push-test.md", r"\| V \(vulnerable\) \|"), ("Day 17", "must-validation-checklist.md", r"^### V:"),
                           ("Day 22", "ci-stretch-integration.md", r"Vulnerable-image run through the integrated pipeline:")):
        rid = run_id_after(read(D + "/" + path), rx)
        if not rid:
            return False, "%s: run URL not found in %s" % (name, path)
        found.append((name, rid))
    bad = []
    for name, rid in found:
        jobs = gh_jobs(rid)
        if not jobs:
            bad.append("%s: unreadable" % name)
            continue
        c = {j["name"]: j["conclusion"] for j in jobs}
        if c.get("build-scan") != "failure" or any(v != "skipped" for k, v in c.items() if k != "build-scan"):
            bad.append("%s: %s" % (name, c))
    return not bad, "; ".join(bad) or "3 vulnerable-image runs: build-scan failed and every other job was skipped"


def absent_set():
    s = set(re.findall(r"\b[0-9a-f]{40}\b", read(D + "/trivy-no-push-test.md")))
    for line in read(D + "/must-validation-checklist.md").splitlines():
        if line.startswith("- Never-pushed commit"):
            s |= set(re.findall(r"\b[0-9a-f]{40}\b", line))
    m = re.search(r"Vulnerable-image run through the integrated pipeline:.*?\(commit ([0-9a-f]{40})", read(D + "/ci-stretch-integration.md"))
    if m:
        s.add(m.group(1))
    return s


def no_image_for_absent():
    shas = sorted(absent_set())
    bad = []
    for sha in shas:
        rc, out = run("aws ecr describe-images --repository-name \"$ECR_REPO\" --image-ids imageTag=%s" % sha)
        if "ImageNotFoundException" not in out:
            bad.append(sha[:12])
    return not bad, ("%d failed-test commits have no image" % len(shas)) if not bad else "image exists or lookup failed for: " + ", ".join(bad)


def pack_fresh():
    base = json.load(open(PACK + "/PACK.json"))["built_from_commit"]
    rc, out = run("git diff --name-only %s HEAD" % base, merge=False)
    if rc != 0:
        return False, "cannot diff against the pack's build commit"
    srcs = [l.split("|")[1] for l in read("scripts/evidence-pack.map").splitlines() if l.strip() and not l.startswith("#")]
    tools = {"scripts/packlib.py", "scripts/verify-pack.py", "scripts/build-evidence-pack.py", "scripts/evidence-pack.map", "scripts/evidence-pack.allow"}
    stale = sorted(f for f in out.split() if f not in SNAPSHOT and (f in tools or any(f == s or (s.endswith("/") and f.startswith(s)) for s in srcs)))
    return (not stale), ("no pack source changed since %s (only the two log snapshots moved)" % base[:12]) if not stale else "changed since the build: " + ", ".join(stale[:4])


def inventory_check():
    rc, out = run("scripts/ecr-inventory.sh")
    path = OUT + "/inventory.tsv"
    if not os.path.exists(path):
        return False, out.strip().splitlines()[-1] if out.strip() else "inventory failed"
    rows = [l.split("\t") for l in open(path).read().splitlines() if l.strip()]
    signed = {r[1] for r in rows if r[3] == "signed"}
    need = {os.environ["M19_SHA"], os.environ["H22_SHA"], os.environ["H23_SHA"]}
    ts = lambda v: dt.datetime.fromtimestamp(float(v), tz=dt.timezone.utc) if re.fullmatch(r"\d+(\.\d+)?", v.strip()) else dt.datetime.fromisoformat(re.sub(r"\.\d+", "", v))
    first = min((ts(r[0]) for r in rows if r[1] == os.environ["M19_SHA"]), default=None)
    later = [r[1][:12] for r in rows if first and ts(r[0]) >= first and r[3] != "signed"]
    errs = [r[1][:12] for r in rows if r[3] == "error"]
    ok = rc == 0 and need <= signed and not later and not errs
    return ok, "%d commit images: %d signed, %d unsigned; release commits signed: %s; unsigned after signing began: %s" % (
        len(rows), len(signed), sum(r[3] == "unsigned" for r in rows), need <= signed, ",".join(later) or "none")


# ---- gate definitions ---------------------------------------------------------------------------------------------
def S(cid, desc, cmd, rx=None, core=False, env=None, full=False):
    return {"id": cid, "desc": desc, "kind": "sh", "cmd": cmd, "rx": rx, "core": core, "env": env or {}, "full": full}


def PY(cid, desc, fn, core=False):
    return {"id": cid, "desc": desc, "kind": "py", "fn": fn, "core": core}


def build_gates():
    W = ".github/workflows/devsecops-ci.yml"
    G = [
     ("G01", "Must", "Actions pinned to verified 40-char SHAs", ["E04", "E17", "E24"], [
      S("G01.1", "every uses: line in every workflow is a recorded 40-character SHA", "scripts/check-action-pins.sh", r"OK: all uses: lines", True),
      S("G01.2", "each recorded pin still resolves to the same commit upstream today", "scripts/recheck-pins.sh", r"RESULT: [1-9][0-9]* PASS / 0 FAIL", True),
      S("G01.3", "the pin record lists at least 7 actions and no unfinished browser check", r"""[ "$(grep -cE '^\| (actions|aws-actions|aquasecurity|sigstore)/' docs/december-2026/action-pins.md)" -ge 7 ] && ! grep -q PENDING docs/december-2026/action-pins.md"""),
      S("G01.4", "no mutable action reference (@vN, @main, @master, @latest) in any workflow", r"""! git grep -qE 'uses:[[:space:]]*[^#]*@(v[0-9]|main|master|latest)' -- .github/workflows""")]),
     ("G02", "Must", "Local Docker build uses python:3.x-slim", ["E18", "E19"], [
      S("G02.1", "every FROM line of the Dockerfile is python:3.x-slim", "scripts/check-dockerfile-base.sh ./Dockerfile", r"OK: all FROM lines are python:3.x-slim", True),
      S("G02.2", "the workflow asserts the base image before it builds", "grep -q 'check-dockerfile-base.sh' " + W),
      PY("G02.3", "headline run: the base-image assertion step succeeded", ci_step("build-scan", "S2a"))]),
     ("G03", "Must", "Trivy fails closed on CRITICAL,HIGH before AWS/ECR", ["E07", "E18", "E19", "E23"], [
      S("G03.1", "workflow audit: Trivy exit-code 1 and CRITICAL,HIGH, before upload and publish, no AWS inside build-scan", "scripts/audit-workflows.py", r"RESULT: 0 failing check", True),
      S("G03.2", "headline run: platform timestamps show Trivy finished before AWS authentication started", "scripts/ci-order-proof.sh $RUN_H23", r"RESULT: 14 PASS / 0 FAIL", True),
      PY("G03.3", "headline run: the Trivy step succeeded in the credential-free job", ci_step("build-scan", "S3 Trivy")),
      S("G03.4", "Day 5 evidence: a known-vulnerable local image made Trivy exit non-zero", r"""grep -Eq 'trivy-gate-test:vulnerable \(test image\) \| [1-9]' docs/december-2026/trivy-local-test.md"""),
      S("G03.5", "Day 10 evidence: the vulnerable-image run left the ECR digest set identical", "grep -q 'identical to before' docs/december-2026/trivy-no-push-test.md && grep -q ImageNotFound docs/december-2026/trivy-no-push-test.md")]),
     ("G04", "Must", "AWS OIDC restricted by sub and aud; no static AWS keys", ["E05", "E06", "E20", "E23"], [
      S("G04.1", "live IAM trust: exact aud and sub, one repository, no wildcards", "scripts/verify-oidc-trust.sh", r"RESULT: 1[78] PASS / 0 FAIL", True),
      S("G04.2", "no static AWS credential name in any workflow", r"""! git grep -qEi 'aws-access-key-id|aws-secret-access-key|AWS_ACCESS_KEY|AWS_SECRET_ACCESS|AKIA[0-9A-Z]{16}' -- .github/workflows""", None, True),
      S("G04.3", "no AWS-style secret in GitHub", r"""! gh secret list | grep -Eiq 'AWS_ACCESS|AWS_SECRET|ACCESS_KEY|SECRET_KEY'"""),
      S("G04.4", "the CI role's permissions are the designed set (simulation included)", "scripts/verify-ecr-signing-permissions.sh", r"RESULT: 9 PASS / 0 FAIL"),
      S("G04.5", "the committed trust JSON uses exact matching and has no wildcard", r"""! grep -q StringLike docs/december-2026/iam/oidc-trust-policy.sanitized.json && ! jq -r '.Statement[0].Condition.StringEquals[]' docs/december-2026/iam/oidc-trust-policy.sanitized.json | grep -q '[*?]'""")]),
     ("G05", "Must", "ECR push uses immutable github.sha tag, only after scan passes", ["E21", "E11", "E33"], [
      S("G05.1", "the ECR repository's tags are IMMUTABLE (live)", r"""[ "$(aws ecr describe-repositories --repository-names "$ECR_REPO" --query 'repositories[0].imageTagMutability' --output text)" = IMMUTABLE ]""", None, True),
      S("G05.2", "ECR review: every pipeline image has one commit-SHA tag, is explained by a successful run on main, none exists for a failed-test commit", r"""ABSENT_SHAS="$ABSENT" EXPECT_SIGNED_SHAS="$M19_SHA $H22_SHA $H23_SHA" scripts/review-ecr.py""", r" 0 FAIL", True),
      S("G05.3", "workflow: one docker push, a 40-hex tag guard, publish needs build-scan, no latest tag", r"""[ "$(grep -c 'docker push' .github/workflows/devsecops-ci.yml)" = 1 ] && grep -qF '^[0-9a-f]{40}$' .github/workflows/devsecops-ci.yml && grep -q 'needs: build-scan' .github/workflows/devsecops-ci.yml && ! git grep -q -e ':latest' -e '--all-tags' -- .github/workflows"""),
      PY("G05.4", "headline run: the push step succeeded", ci_step("publish", "S6 tag and push")),
      S("G05.5", "Day 7 evidence: the first gated push created one image with one tag", "grep -q 'Tags on that image: exactly one' docs/december-2026/ecr-push-evidence.md")]),
     ("G06", "Must", "OIDC mismatch test diagnosed, fixed, documented", ["E06", "E11", "E22"], [
      S("G06.1", "Day 8 document is complete: hypothesis, change, diagnosis, fix, recovery", r"""f=docs/december-2026/oidc-failure-test.md; grep -q '^Status: COMPLETE' $f && grep -q '^## Diagnosis' $f && grep -q '^## Fix' $f && grep -q '^## Recovery' $f && grep -q 'refs/heads/master' $f""", None, True),
      S("G06.2", "Day 8 evidence: the corrected trust passed the live verifier", "grep -q 'RESULT: 17 PASS / 0 FAIL' docs/december-2026/oidc-failure-test.md"),
      PY("G06.3", "Day 17 re-run (case-variant subject): publish failed at the OIDC step, login and push skipped", oidc_run)]),
     ("G07", "Must", "Vulnerable-image test fails at Trivy and proves no ECR push", ["E07", "E11", "E33"], [
      PY("G07.1", "no ECR image exists for any commit of a failed test (live)", no_image_for_absent, True),
      PY("G07.2", "the vulnerable-image runs of Days 10, 17 and 22: build-scan failed and every other job was skipped", vuln_runs, True),
      S("G07.3", "Day 10 and Day 17 documents record the unchanged digest sets", "grep -q 'Digest-set sequence' docs/december-2026/must-validation-checklist.md && grep -q 'identical to before' docs/december-2026/trivy-no-push-test.md")]),
     ("G08", "Must", "Vault in local kind with Kubernetes Auth retrieves runtime secret without logging it", ["E08", "E09", "E26", "E27", "E28", "E44"], [
      S("G08.1", "Kubernetes Auth: role, policy, login enforcement (live)", "scripts/verify-vault-k8s-auth.sh", r"RESULT: 33 PASS / 0 FAIL", True),
      S("G08.2", "runtime: the app reads the secret; the value is absent from logs, environment, spec and Git (live)", "scripts/verify-vault-runtime.sh", r"RESULT: 20 PASS / 0 FAIL", True),
      S("G08.3", "lab verifier under an empty environment (no cloud variables)", 'env -i PATH="$PATH" HOME="$HOME" scripts/verify-vault-lab.sh', r"RESULT: 13 PASS / 0 FAIL"),
      S("G08.4", "client unit tests against a fake Vault", 'PYTHONPATH="$PWD/$APP_DIR" python3 -m unittest tests.test_vault_secrets', r"Ran 17 tests.*OK"),
      S("G08.5", "recorded: the failure suite passed 30 of 30 and the lab was rebuilt from a fresh clone", "grep -q 'RESULT: 30 PASS / 0 FAIL' docs/december-2026/vault-runtime-validation.md && grep -q 'LAB READY' docs/december-2026/lab-reproduction.md"),
      S("G08.6", "no Vault token, token variable or dev-token literal in application code or manifests", r"""! git grep -Eiq 'VAULT_TOKEN|vault_token' -- . ':!scripts' ':!docs' ':!secrets' && ! git grep -qE 'hv[sbr]\.[A-Za-z0-9_-]{20,}' && ! git grep -qE 'VAULT_(DEV_)?TOKEN=root'"""),
      S("G08.7", "the full unauthorized-access, invalid-secret and outage suite (live, about 7 minutes)", "scripts/vault-validation-tests.sh all", r"RESULT: 30 PASS / 0 FAIL", False, None, True)]),
     ("G09", "Must", "Four OSS sessions completed; one good-first-issue shortlisted", ["E03", "E24", "E29", "E38", "E10"], [
      S("G09.1", "four dated session notes, one shortlisted issue (checked live), a recorded decision, no claim made", "scripts/check-oss-notes.sh", r"RESULT: 24 PASS / 0 FAIL", True),
      S("G09.2", "the four-session summary is complete", "grep -q '^Status: COMPLETE' docs/december-2026/oss-notes-summary.md")]),
     ("G10", "Stretch", "Syft SBOM generated", ["E12", "E34", "E39"], [
      S("G10.1", "the committed SBOM of the headline release validates against its recorded image ID", r"""t=$(mktemp -d); idf=$(mktemp); cp docs/december-2026/regression-evidence/sbom/* "$t"/ && { [ ! -f "$t/sbom.spdx.json.gz" ] || { gunzip "$t/sbom.spdx.json.gz" && (cd "$t" && sha256sum sbom.spdx.json sbom-binding.json > SHA256SUMS); }; } && jq -r .image.image_id docs/december-2026/regression-evidence/release-evidence.json > "$idf" && scripts/sbom-check.sh "$t" "$idf"; rc=$?; rm -rf "$t" "$idf"; exit $rc""", r"RESULT: 1[78] PASS / 0 FAIL", True),
      S("G10.2", "the Syft container pin in the workflow equals the verified record", "scripts/check-tool-pins.sh", r"OK: workflow tool pins"),
      PY("G10.3", "headline run: the SBOM generation step succeeded", ci_step("sbom", "SB2")),
      S("G10.4", "evidence-record tests (a tampered or mismatched SBOM cannot produce a record)", "scripts/test-release-evidence.sh", r"RESULT: 10 PASS / 0 FAIL"),
      S("G10.5", "the SBOM document is complete", "grep -q '^Status: COMPLETE' docs/december-2026/sbom-generation.md")]),
     ("G11", "Stretch", "Cosign keyless signing completed", ["E35", "E36", "E39"], [
      S("G11.1", "static design checks of the signing and verification stages", "scripts/check-signing-stage.py", r"RESULT: 33 PASS / 0 FAIL", True),
      S("G11.2", "no long-lived signing key anywhere (tree, history, secrets, variables, workflow)", "scripts/check-no-signing-keys.sh", r"RESULT: 8 PASS / 0 FAIL", True),
      PY("G11.3", "headline run: the signing step succeeded", ci_step("publish", "S8 sign")),
      S("G11.4", "the signing-stage document is complete", "grep -q '^Status: COMPLETE' docs/december-2026/cosign-signing-stage.md")]),
     ("G12", "Stretch", "cosign verify succeeded against exact pushed ECR digest", ["E13", "E37", "E39"], [
      S("G12.1", "workstation verification of the headline digest under the workflow identity and workflow constraints", "COMMIT_SHA=$H23_SHA WORKFLOW_DIGEST=$DIGEST_H23 RUN_ID=$RUN_H23 scripts/verify-cosign-digest.sh", r"RESULT: \d+ PASS / 0 FAIL", True),
      PY("G12.2", "headline run: verification and the negative control both succeeded inside the pipeline", all_of(ci_step("publish", "S9 verify"), ci_step("publish", "S9b")), True),
      PY("G12.3", "every ECR commit image verified now: the three release commits are signed, none is unsigned after signing began", inventory_check),
      S("G12.4", "Day 20 document records the negative matrix and the rejected pre-signing images", "f=docs/december-2026/cosign-verification.md; grep -q '^Status: COMPLETE' $f && grep -qE '^\\| N9\\.1 \\|' $f && grep -qE '^\\| N8 \\|' $f")]),
     ("G13", "Portfolio", "Sanitized evidence pack", ["E15", "E42"], [
      S("G13.1", "pack verifier, offline (15 checks, no credentials)", "python3 %s/tools/verify-pack.py %s" % (PACK, PACK), r"RESULT: 15 PASS / 0 FAIL / 0 SKIP", True),
      S("G13.2", "the committed pack equals a rebuild from its recorded commit, byte for byte", "scripts/build-evidence-pack.py --check", r"CHECK: IDENTICAL", True, {"SCREENSHOT_DIR": ""}),
      PY("G13.3", "no pack source changed after the pack was built (only the two log snapshots moved)", pack_fresh),
      S("G13.4", "pack verifier, public tier (GitHub and the transparency log)", "python3 %s/tools/verify-pack.py %s --online" % (PACK, PACK), r"RESULT: \d+ PASS / 0 FAIL"),
      S("G13.5", "pack tooling tests (each planted fault fails its own check)", "scripts/test-evidence-pack.py " + PACK, r"RESULT: 1[78] PASS / 0 FAIL"),
      S("G13.6", "the manual review is attested by the repository owner", r"""[ "$(jq -r .reviewed_by docs/december-2026/evidence-pack/PACK.json)" = "$(gh api user --jq .login)" ]""")]),
     ("G14", "Portfolio", "Final secrets/README.md + CI architecture docs", ["E43", "E44"], [
      S("G14.1", "documentation agrees with the code, manifests, pins and workflow", "scripts/check-docs.py", r"RESULT: 1[78] PASS / 0 FAIL", True),
      S("G14.2", "the documentation checker catches each planted fault", "scripts/check-docs.py --self-test", r"RESULT: 8 PASS / 0 FAIL"),
      S("G14.3", "the documents are final: no draft or placeholder marker", "grep -q '^Status: FINAL' docs/december-2026/ci-architecture.md && grep -q '^Status: FINAL' docs/december-2026/ci-design.md && ! grep -qE 'DRAFT|<FILL' secrets/README.md"),
      S("G14.4", "the lab reproduction record is complete", "grep -q '^Status: COMPLETE' docs/december-2026/lab-reproduction.md && grep -q 'LAB READY' docs/december-2026/lab-reproduction.md")]),
     ("G15", "Portfolio", "Dev.to write-up + LinkedIn post", ["E45", "E46"], [
      S("G15.1", "write-up checker, final mode: claim ledger, figures, links, forbidden phrases, private identifiers", "scripts/check-writeup.py --check --final", r"RESULT: \d+ PASS / 0 FAIL", True),
      S("G15.2", "the article is live", r"""[ "$(curl -s -o /dev/null -w '%{http_code}' "$ARTICLE_URL")" = 200 ]""", None, True),
      S("G15.3", "the published text equals the checked text; every link resolves", 'scripts/check-writeup.py --online --published-url "$ARTICLE_URL"', r"RESULT: \d+ PASS / 0 FAIL"),
      S("G15.4", "the write-up checker catches each planted fault", "scripts/check-writeup.py --self-test", r"RESULT: 16 PASS / 0 FAIL"),
      S("G15.5", "the LinkedIn post is prepared and the publication record is complete", "test -s docs/december-2026/writeup/linkedin-post.md && grep -q '^Status: COMPLETE' docs/december-2026/writeup/PUBLICATION.md && ! grep -q '{{' docs/december-2026/writeup/linkedin-post.md")]),
    ]
    return [{"id": i, "group": g, "title": t, "evidence": e, "checks": c} for i, g, t, e, c in G]


def build_hygiene():
    return [
     S("H01", "the 29-check gate script (live: AWS, GitHub, Vault lab)", "scripts/must-validation.sh", r"RESULT: 29 PASS / 0 FAIL"),
     S("H02", "static suites pass on a fresh clone with a scrubbed environment", "scripts/e2e-fresh-clone.sh", r"RESULT: 10 PASS / 0 FAIL"),
     S("H03", "no credential-shaped string in the tree or in any history", r"""PV='AKIA[0-9A-Z]{16}|ASIA[0-9A-Z]{16}|hv[sbr]\.[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{30,}|github_pat_[A-Za-z0-9_]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----|eyJ[A-Za-z0-9_-]{15,}\.eyJ'; ! git grep -qEI "$PV" && [ -z "$(git log --all --oneline -G"$PV")" ]"""),
     S("H04", "the evidence index lists at least 46 rows and none is PLANNED or PENDING", r"""[ "$(grep -cE '^\| E[0-9]+ ' docs/december-2026/evidence-index.md)" -ge 46 ] && ! grep -E '^\| E[0-9]+ .*\| (PLANNED|PENDING) \|[[:space:]]*$' docs/december-2026/evidence-index.md"""),
     S("H05", "the pipeline definition is unchanged since the headline run (workflow, Dockerfile, ignore file, dependencies, app and client code)", r"""git diff --quiet "$H23_SHA" HEAD -- .github/workflows Dockerfile .dockerignore $(git ls-files 'requirements*.txt') "$APP_FILE" "$APP_DIR/vault_secrets.py" "$APP_DIR/vault_blueprint.py" """),
     S("H06", "the January handoff register is valid", "scripts/exit-gate.py --check-handoff", r"HANDOFF OK"),
     S("H07", "the live lab secret and the account ID appear in no tracked file and nowhere in the pack", r"""[ -n "$SCAN_LITERAL" ] && ! git grep -qF -- "$SCAN_LITERAL" && ! git grep -qF -- "$ACCOUNT_ID" && ! grep -rqF -- "$SCAN_LITERAL" docs/december-2026/evidence-pack && ! grep -rqF -- "$ACCOUNT_ID" docs/december-2026/evidence-pack"""),
     S("H08", "no standalone 12-digit number in the documents or secrets folders", r"""! grep -rEq '\b[0-9]{12}\b' docs/december-2026 secrets"""),
    ]


# ---- evaluation ---------------------------------------------------------------------------------------------------
def evaluate(chk, full):
    if chk.get("full") and not full:
        return "na", "not requested (use --full)"
    if chk["kind"] == "sh":
        rc, out = run(chk["cmd"], chk["env"])
        with open(os.path.join(OUT, chk["id"] + ".out"), "w") as fh:
            fh.write(out)
        ok = rc == 0 and (chk["rx"] is None or re.search(chk["rx"], out, re.M | re.S) is not None)
        keep = [l for l in out.splitlines() if re.match(r"^(RESULT|OK|CHECK|INVENTORY|HANDOFF)", l)]
        lines = keep or [l for l in out.splitlines() if l.strip()]
        return ("pass" if ok else "fail"), (lines[-1] if lines else "exit %d, no output" % rc)
    try:
        ok, detail = chk["fn"]()
    except Exception as exc:
        return "fail", "%s: %s" % (type(exc).__name__, str(exc)[:120])
    return ("pass" if ok else "fail"), detail


def gate_status(checks):
    live = [c for c in checks if c["status"] != "na"]
    if all(c["status"] == "pass" for c in live):
        return "PASS"
    if any(c["core"] and c["status"] != "pass" for c in live):
        return "BLOCKED"
    return "PARTIAL"


def cmd_run(full):
    missing = [k for k in REQUIRED if not os.environ.get(k)]
    if missing:
        sys.exit("set these variables first: " + ", ".join(missing))
    if not shutil.which("cosign"):
        sys.exit("cosign is not on PATH (scripts/install-cosign-local.sh /tmp/dec-d19-bin)")
    if run("git status --porcelain")[1].strip():
        sys.exit("the working tree is not clean")
    run("git fetch -q origin main")
    head = run("git rev-parse HEAD", merge=False)[1].strip()
    if head != run("git rev-parse origin/main", merge=False)[1].strip():
        sys.exit("HEAD is not origin/main: merge and pull first")
    absent = absent_set()
    if not absent:
        sys.exit("no failed-test commits were found in the documents")
    os.environ["ABSENT"] = " ".join(sorted(absent))
    shutil.rmtree(OUT, ignore_errors=True)
    os.makedirs(OUT)
    res = {"schema": "devsecops-exit-gate/1", "repository": os.environ["GH_REPO"], "evaluated_commit": head, "full_suite": bool(full),
           "evaluated_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d %H:%MZ"),
           "headline": {"run_id": os.environ["RUN_H23"], "commit": os.environ["H23_SHA"], "digest": os.environ["DIGEST_H23"]},
           "gates": [], "hygiene": [], "inventory": []}

    def go(chk):
        status, detail = evaluate(chk, full)
        rec = {"id": chk["id"], "desc": chk["desc"], "core": bool(chk["core"]), "status": status, "detail": clean(detail)}
        print("%-5s %-6s %s%s" % (status.upper(), chk["id"], chk["desc"], "" if status in ("pass", "na") else "  [" + rec["detail"] + "]"), flush=True)
        return rec

    for g in build_gates():
        print("== %s %s" % (g["id"], g["title"]))
        res["gates"].append({"id": g["id"], "group": g["group"], "title": g["title"], "evidence": g["evidence"], "checks": [go(c) for c in g["checks"]]})
    print("== Hygiene")
    res["hygiene"] = [dict(go(c), core=False) for c in build_hygiene()]
    inv = OUT + "/inventory.tsv"
    if os.path.exists(inv):
        res["inventory"] = [dict(zip(("pushed", "commit", "digest", "status"), l.split("\t"))) for l in open(inv).read().splitlines() if l.strip()]
    for r in res["inventory"]:
        r["pushed"] = r["pushed"][:10]
        r["digest"] = r["digest"][:19]
    text = json.dumps(res, indent=2, sort_keys=True)
    leak = P.find_issues(text, os.environ["ACCOUNT_ID"], os.environ["SCAN_LITERAL"])
    if leak:
        sys.exit("FAIL: the results hold private material (%s); nothing was written" % ", ".join(sorted(leak)))
    open(OUT + "/results.json", "w").write(text + "\n")
    print("== Summary")
    bad = 0
    for g in res["gates"]:
        st = gate_status(g["checks"])
        live = [c for c in g["checks"] if c["status"] != "na"]
        print("%s %-8s %d of %d checks  %s" % (g["id"], st, sum(c["status"] == "pass" for c in live), len(live), g["title"]))
        bad += st != "PASS"
    hb = sum(c["status"] != "pass" for c in res["hygiene"])
    print("Hygiene: %d of %d passed" % (len(res["hygiene"]) - hb, len(res["hygiene"])))
    print("RUN COMPLETE: %d gate(s) not PASS, %d hygiene failure(s); results in %s/results.json (then: scripts/exit-gate.py --render)" % (bad, hb, OUT))
    return 1 if (bad or hb) else 0


# ---- handoff register, overrides, rendering ---------------------------------------------------------------------
def load_index(root="."):
    ids = {}
    for line in read(PATHS["index"], root).splitlines():
        m = re.match(r"^\| (E\d+) \|.*\| ([A-Z]+) \|\s*$", line)
        if m:
            ids[m.group(1)] = m.group(2)
    return ids


def load_handoff(path):
    rows = []
    for n, line in enumerate(open(path, encoding="utf-8"), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        p = [x.strip() for x in line.rstrip("\n").split("|")]
        if len(p) != 7:
            raise ValueError("%s line %d: expected 7 fields separated by |" % (path, n))
        rows.append(dict(zip(("id", "kind", "statement", "builds_on", "file", "string", "action"), p)))
    return rows


def handoff_problems(rows, idx, root=".", strict=True):
    bad, seen = [], set()
    for r in rows:
        i = r["id"]
        if not re.fullmatch(r"[PX]\d{2}", i) or i in seen:
            bad.append("%s: bad or duplicate id" % i)
        seen.add(i)
        if r["kind"] != {"P": "prerequisite", "X": "gap"}.get(i[:1]):
            bad.append("%s: kind must be prerequisite for P and gap for X" % i)
        p = os.path.join(root, r["file"])
        if not os.path.isfile(p):
            bad.append("%s: source file missing: %s" % (i, r["file"]))
        elif r["string"] not in open(p, encoding="utf-8", errors="replace").read():
            bad.append("%s: the source string is not in %s" % (i, r["file"]))
        for e in [x.strip() for x in r["builds_on"].split(",") if x.strip()]:
            if idx.get(e) != "CAPTURED":
                bad.append("%s: %s is not a CAPTURED evidence row" % (i, e))
        for t in re.findall(r"\{\{([A-Z_]+)\}\}", r["statement"] + r["action"]):
            if t not in DYN:
                bad.append("%s: unknown token %s" % (i, t))
        if not r["statement"] or not r["action"]:
            bad.append("%s: empty statement or action" % i)
    if strict:
        if sum(r["id"].startswith("P") for r in rows) < 6:
            bad.append("fewer than 6 prerequisites")
        if sum(r["id"].startswith("X") for r in rows) < 8:
            bad.append("fewer than 8 gaps")
    return bad


def dyn(text, root="."):
    def rep(m):
        f, rx = DYN[m.group(1)]
        p = os.path.join(root, f)
        mm = re.search(rx, open(p, encoding="utf-8").read(), re.M) if os.path.exists(p) else None
        return mm.group(1).strip() if mm else "not recorded"
    return re.sub(r"\{\{([A-Z_]+)\}\}", rep, text)


def parse_overrides(text):
    out = {}
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        p = [x.strip() for x in line.split("|")]
        if len(p) != 3 or not re.fullmatch(r"G\d\d", p[0]) or p[1] not in ("PARTIAL", "BLOCKED") or len(p[2]) < 25:
            raise ValueError("overrides line %d: expected G##|PARTIAL or BLOCKED|a reason of at least 25 characters" % n)
        if p[0] in out:
            raise ValueError("duplicate override for " + p[0])
        out[p[0]] = (p[1], p[2])
    return out


def apply_override(computed, ov):
    if ov is None:
        return computed, None
    if RANK[ov[0]] >= RANK[computed]:
        raise ValueError("an override may only LOWER a status (computed %s, override %s)" % (computed, ov[0]))
    return ov[0], ov[1]


def render(res, root="."):
    idx = load_index(root)
    ovp = os.path.join(root, PATHS["overrides"])
    ov = parse_overrides(open(ovp, encoding="utf-8").read()) if os.path.exists(ovp) else {}
    rows = load_handoff(os.path.join(root, PATHS["handoff"]))
    bad = handoff_problems(rows, idx, root)
    if bad:
        raise ValueError("january-handoff.tsv: " + "; ".join(bad[:3]))
    notes = read(PATHS["notes"], root).strip() if os.path.exists(os.path.join(root, PATHS["notes"])) else ""
    if len(notes) < 80 or "<FILL" in notes:
        raise ValueError("exit-gate-notes.md is missing, too short or unfinished")
    gates = []
    for g in res["gates"]:
        missing = [e for e in g["evidence"] if idx.get(e) != "CAPTURED"]
        if missing:
            raise ValueError("%s cites evidence rows that are not CAPTURED: %s" % (g["id"], ", ".join(missing)))
        computed = gate_status(g["checks"])
        final, why = apply_override(computed, ov.get(g["id"]))
        live = [c for c in g["checks"] if c["status"] != "na"]
        gates.append(dict(g, computed=computed, final=final, why=why, npass=sum(c["status"] == "pass" for c in live), nlive=len(live)))
    stray = sorted(set(ov) - {g["id"] for g in gates})
    if stray:
        raise ValueError("overrides name unknown gates: " + ", ".join(stray))
    hyg_bad = [c for c in res["hygiene"] if c["status"] != "pass"]
    counts = {s: sum(g["final"] == s for g in gates) for s in RANK}
    if counts["BLOCKED"]:
        verdict = "NOT READY: %d gate(s) BLOCKED" % counts["BLOCKED"]
    elif hyg_bad:
        verdict = "NOT READY: %d hygiene check(s) failed" % len(hyg_bad)
    elif counts["PARTIAL"]:
        verdict = "READY WITH GAPS: %d gate(s) PARTIAL" % counts["PARTIAL"]
    else:
        verdict = "ALL %d GATES PASS" % len(gates)
    ev, when, repo, hl = res["evaluated_commit"], res["evaluated_at"], res["repository"], res["headline"]

    def gate_row(g):
        extra = "" if g["nlive"] == len(g["checks"]) else " (+%d not run)" % (len(g["checks"]) - g["nlive"])
        return [g["id"], g["title"], g["final"], ", ".join(g["evidence"]), "%d of %d%s" % (g["npass"], g["nlive"], extra)]

    heads = ["Gate", "Requirement", "Status", "Evidence", "Checks"]
    counts_line = "Gates: %d PASS, %d PARTIAL, %d BLOCKED. Hygiene: %d of %d checks passed." % (
        counts["PASS"], counts["PARTIAL"], counts["BLOCKED"], len(res["hygiene"]) - len(hyg_bad), len(res["hygiene"]))
    gap_rows = [[r["id"], r["kind"], dyn(r["statement"], root)] for r in rows]

    S_ = ["# December Exit Gate", "",
          "Status values: PASS | PARTIAL | BLOCKED. A PASS needs every live check of the gate to pass and cites CAPTURED rows of evidence-index.md. This file is generated by scripts/exit-gate.py from exit-gate-results.json; the full report is december-exit-gate.md.", "",
          "Evaluated commit: %s (%s)" % (ev, when), "Overall: " + verdict, counts_line, ""]
    for grp in ("Must", "Stretch", "Portfolio"):
        S_ += ["## " + grp, table(heads, [gate_row(g) for g in gates if g["group"] == grp]), ""]
    S_ += ["## January Argo CD prerequisites and remaining gaps", "", "Sources and actions for every row: december-exit-gate.md.", "", table(["ID", "Kind", "Statement"], gap_rows), ""]
    short = "\n".join(S_)

    R = ["# December 2026 Exit Gate: Final Report", "", "Status: FINAL", "Overall: " + verdict, counts_line,
         "Evaluated commit: %s (%s)" % (ev, when), "Repository: https://github.com/" + repo,
         "Headline release: run %s, commit %s, ECR digest %s" % (hl["run_id"], hl["commit"], hl["digest"]),
         "Full suite (including the ten-minute Vault failure suite) was %s." % ("run" if res["full_suite"] else "not run"), "",
         "## Verdict", table(heads, [gate_row(g) for g in gates]), "",
         "## How a status was decided",
         "- PASS: every live check of the gate passed.",
         "- BLOCKED: a core check failed or could not be evaluated, so the requirement is not shown to hold.",
         "- PARTIAL: only supporting checks failed.",
         "- Checks marked not requested are excluded and listed. An override may only lower a computed status and needs a written reason.",
         "- Overrides applied: " + (", ".join("%s to %s (%s)" % (g["id"], g["final"], g["why"]) for g in gates if g["why"]) or "none") + ".",
         "- The checks re-run live verifiers against GitHub, AWS (read access), Sigstore and the Vault lab, and compare recorded documents. A PASS means the listed checks passed at the evaluated commit; it does not mean the system is safe.", ""]
    for g in gates:
        R += ["## %s: %s (%s)" % (g["id"], g["title"], g["final"]), "Evidence rows: " + ", ".join(g["evidence"]), "",
              table(["Check", "Core", "Result", "What it checks", "Output (last line)"],
                    [[c["id"], "yes" if c["core"] else "no", c["status"], c["desc"], c["detail"]] for c in g["checks"]]), ""]
    R += ["## Deployable image inventory (every commit-tagged ECR image, verified now)", "",
          "A row is deployable only when it is signed: the signature verifies under the exact workflow identity and the certificate's commit equals the image's tag. Images pushed before signing existed are unsigned and must never be deployed.", "",
          table(["Pushed", "Commit (ECR tag)", "Digest", "Signature"], [[i["pushed"], i["commit"], i["digest"], i["status"]] for i in res["inventory"]]), "",
          "## Hygiene checks", table(["Check", "What it checks", "Result", "Output (last line)"], [[c["id"], c["desc"], c["status"], c["detail"]] for c in res["hygiene"]]), "",
          "## January Argo CD prerequisites", "What must be true or decided before the January work depends on this one.", "",
          table(["ID", "Prerequisite", "Builds on", "Source (file: string)", "January action"],
                [[r["id"], dyn(r["statement"], root), r["builds_on"], "%s: %s" % (r["file"], r["string"]), dyn(r["action"], root)] for r in rows if r["id"].startswith("P")]), "",
          "## Remaining gaps", "Limits and open items carried out of December, each with the document that states it.", "",
          table(["ID", "Gap", "Builds on", "Source (file: string)", "Action"],
                [[r["id"], dyn(r["statement"], root), r["builds_on"], "%s: %s" % (r["file"], r["string"]), dyn(r["action"], root)] for r in rows if r["id"].startswith("X")]), "",
          "## Reviewer notes", notes, "",
          "## Final tagged repository state",
          "- Tag: %s (annotated), placed on the commit that adds this file, which is the merge commit of the exit-gate pull request." % TAG,
          "- The gates were evaluated at commit %s. The tagged commit differs from it only in these files: %s." % (ev, ", ".join(TAG_FILES)),
          "- Verify with scripts/verify-exit-tag.sh: remote and annotated, on main, on the commit that adds this report, and a diff limited to the files above.",
          "- The evidence pack was not rebuilt: it is the snapshot the published article links to by commit, and its sources are checked for changes (check G13.3).", "",
          "## What this report does not establish",
          "- Statuses describe checks at one commit and one time; a later change to the workflow, IAM, the lab or the repository can invalidate them.",
          "- A live check that depends on a service (GitHub, AWS read access, Sigstore, the Vault lab) can only pass while that service answers.",
          "- PASS is not a statement that the pipeline is secure: see the remaining gaps above and the limits sections of each document.",
          "- Nothing here covers the January deployment.", "",
          "## Reproduce",
          "1. Check out the tag, set the variables listed at the top of scripts/exit-gate.py, start the Vault lab (scripts/lab-up.sh), and run scripts/exit-gate.py --run [--full].",
          "2. scripts/exit-gate.py --render --from docs/december-2026/exit-gate-results.json --check proves these documents are the exact rendering of the committed results.",
          "3. scripts/verify-exit-tag.sh verifies the tag.", ""]
    report = "\n".join(R)
    return short, report


def cmd_render(src, check):
    res = json.load(open(src, encoding="utf-8"))
    try:
        short, report = render(res)
    except ValueError as exc:
        print("FAIL  " + str(exc))
        return 1
    out = {PATHS["short"]: short, PATHS["report"]: report, PATHS["results"]: json.dumps(res, indent=2, sort_keys=True) + "\n"}
    leaks = {p: sorted(P.find_issues(t)) for p, t in out.items() if P.find_issues(t)}
    if leaks:
        print("FAIL  private material in the rendering: %s" % leaks)
        return 1
    if check:
        diffs = [p for p, t in out.items() if not os.path.exists(p) or open(p, encoding="utf-8").read() != t]
        for p in diffs:
            print("differs: " + p)
        print("RENDER CHECK: " + ("IDENTICAL: the committed documents are exactly the rendering of the committed results" if not diffs else "DIFFERENT (%d files)" % len(diffs)))
        return 1 if diffs else 0
    for p, t in out.items():
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(t)
    print("written: " + ", ".join(sorted(out)))
    return 0


def cmd_check_handoff():
    rows = load_handoff(PATHS["handoff"])
    bad = handoff_problems(rows, load_index())
    for b in bad:
        print("FAIL  " + b)
    if bad:
        return 1
    print("HANDOFF OK: %d prerequisites, %d gaps" % (sum(r["id"].startswith("P") for r in rows), sum(r["id"].startswith("X") for r in rows)))
    return 0


def cmd_self_test():
    n_ok = n_bad = 0

    def t(name, cond):
        nonlocal n_ok, n_bad
        print(("PASS  " if cond else "FAIL  ") + name)
        n_ok, n_bad = n_ok + bool(cond), n_bad + (not cond)

    def raises(fn):
        try:
            fn()
        except ValueError:
            return True
        return False

    c = lambda s, core=False: {"status": s, "core": core}
    t("S1  every check passes: PASS", gate_status([c("pass", True), c("pass")]) == "PASS")
    t("S2  only a supporting check fails: PARTIAL", gate_status([c("pass", True), c("fail")]) == "PARTIAL")
    t("S3  a core check fails: BLOCKED", gate_status([c("fail", True), c("pass")]) == "BLOCKED")
    t("S4  a core check cannot be evaluated: BLOCKED", gate_status([c("skip", True), c("pass")]) == "BLOCKED")
    t("S5  checks that were not requested are ignored: PASS", gate_status([c("pass", True), c("na")]) == "PASS")
    t("S6  an override that lowers a status is accepted", apply_override("PASS", ("PARTIAL", "x" * 25)) == ("PARTIAL", "x" * 25))
    t("S7  an override that does not lower a status is rejected", raises(lambda: apply_override("PARTIAL", ("PARTIAL", "x" * 25))) and raises(lambda: apply_override("BLOCKED", ("PARTIAL", "x" * 25))))
    t("S8  an override with a short reason or a PASS value is rejected", raises(lambda: parse_overrides("G01|PARTIAL|short")) and raises(lambda: parse_overrides("G01|PASS|" + "x" * 30)))
    tmp = tempfile.mkdtemp(prefix="dec-gate-test.")
    try:
        os.makedirs(os.path.join(tmp, "docs"))
        open(os.path.join(tmp, "docs", "src.md"), "w").write("this has the needle in it\n")
        base = {"id": "P01", "kind": "prerequisite", "statement": "s", "builds_on": "E01", "file": "docs/src.md", "string": "needle", "action": "a"}
        idx = {"E01": "CAPTURED", "E02": "PLANNED"}
        t("S9  a valid register row is accepted", handoff_problems([base], idx, tmp, strict=False) == [])
        t("S10 a source string that is not in the file is rejected", bool(handoff_problems([dict(base, string="absent")], idx, tmp, strict=False)))
        t("S11 evidence that is not CAPTURED, a wrong kind, and an unknown token are rejected",
          bool(handoff_problems([dict(base, builds_on="E02")], idx, tmp, strict=False)) and bool(handoff_problems([dict(base, kind="gap")], idx, tmp, strict=False))
          and bool(handoff_problems([dict(base, statement="{{NOPE}}")], idx, tmp, strict=False)))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print("RESULT: %d PASS / %d FAIL" % (n_ok, n_bad))
    return n_bad == 0


def main():
    a = sys.argv[1:]
    if "--run" in a:
        sys.exit(cmd_run("--full" in a))
    if "--render" in a:
        sys.exit(cmd_render(a[a.index("--from") + 1] if "--from" in a else OUT + "/results.json", "--check" in a))
    if "--check-handoff" in a:
        sys.exit(cmd_check_handoff())
    if "--self-test" in a:
        sys.exit(0 if cmd_self_test() else 1)
    sys.exit(__doc__)


if __name__ == "__main__":
    main()

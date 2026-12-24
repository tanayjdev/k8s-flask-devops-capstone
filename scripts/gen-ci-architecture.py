#!/usr/bin/env python3
"""Generate the as-built tables of docs/december-2026/ci-architecture.md from the workflow and the pin records.
Usage (repository root): scripts/gen-ci-architecture.py --print | --write DOC | --check DOC"""
import json, re, sys, yaml

BEGIN, END = "<!-- BEGIN GENERATED: ci-architecture -->", "<!-- END GENERATED: ci-architecture -->"
W = ".github/workflows/devsecops-ci.yml"


def perms(p):
    return "none" if not p else (", ".join("%s: %s" % kv for kv in p.items()) if isinstance(p, dict) else str(p))


def short(u):
    m = re.fullmatch(r"([^@]+)@([0-9a-f]{40})", str(u))
    return "%s@%s" % (m.group(1), m.group(2)[:12]) if m else str(u)


def build():
    jobs = yaml.safe_load(open(W))["jobs"]
    pins = open("docs/december-2026/action-pins.md").read()
    tools = open("docs/december-2026/tool-pins.md").read()
    trust = json.load(open("docs/december-2026/iam/oidc-trust-policy.sanitized.json"))["Statement"][0]
    perm = json.load(open("docs/december-2026/iam/ecr-push-policy.sanitized.json"))["Statement"]
    L = ["## Jobs and trust boundaries", "", "| Job | Needs | Runs when | Permissions | Cloud credentials | Steps |",
         "|-----|-------|-----------|-------------|-------------------|-------|"]
    for n, j in jobs.items():
        needs = j.get("needs")
        needs = ", ".join(needs) if isinstance(needs, list) else (needs or "none")
        creds = "yes: GitHub OIDC, 900-second session" if (j.get("permissions") or {}).get("id-token") == "write" else "none"
        L.append("| %s | %s | %s | %s | %s | %d |" % (n, needs, j.get("if") or "every run", perms(j.get("permissions")), creds, len(j["steps"])))
    outs = (jobs["publish"].get("outputs") or {}).keys()
    L += ["", "Outputs of the publish job (read by the evidence job): " + ", ".join(sorted(outs)), "",
          "## Steps", "", "| Job | # | Step | Pinned action |", "|-----|---|------|---------------|"]
    used = {}
    for n, j in jobs.items():
        for i, s in enumerate(j["steps"], 1):
            L.append("| %s | %d | %s | %s |" % (n, i, s["name"], short(s["uses"]) if "uses" in s else "shell"))
            if "uses" in s:
                used.setdefault(str(s["uses"]).split("@")[0], set()).add("%s/%s" % (n, s["name"].split()[0]))
    L += ["", "## Verified action pins", "",
          "| Action | Pinned commit (40 characters) | Release | Published | Browser check | Used by |", "|---|---|---|---|---|---|"]
    rx = re.compile(r"^\| ([A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+) \| `([0-9a-f]{40})` \| ([^|]+?) \| ([^|]+?) \| [^|]+? \| [^|]+? \| ([^|]+?) \|\s*$", re.M)
    listed = set()
    for m in rx.finditer(pins):
        a, sha, rel, pub, br = m.groups()
        listed.add(a)
        L.append("| %s | `%s` | %s | %s | %s | %s |" % (a, sha, rel, pub, br, ", ".join(sorted(used.get(a, {"not used in the workflow"})))))
    stray = sorted(set(used) - listed)
    if stray:
        sys.exit("workflow uses actions that are not in action-pins.md: " + ", ".join(stray))
    syft = re.search(r"^Pinned reference: (\S+)$", tools, re.M)
    cos = re.search(r"^Cosign release: (\S+)$", tools, re.M)
    sig = re.search(r"^Syft image signature \(Day 19\): (\S+)", tools, re.M)
    L += ["", "### Tool pins", "", "| Tool | Pin | Enforced by |", "|---|---|---|",
          "| Syft container | %s | SYFT_IMAGE in the sbom job; scripts/check-tool-pins.sh |" % (syft.group(1) if syft else "missing"),
          "| Cosign release | %s | COSIGN_VERSION in the publish job, asserted after install; scripts/check-tool-pins.sh |" % (cos.group(1) if cos else "missing"),
          "| Syft image signature | %s | docs/december-2026/tool-pins.md |" % (sig.group(1) if sig else "not recorded"),
          "", "## IAM trust restrictions", "", "Trust policy (who may assume the role):", "", "| Element | Value |", "|---|---|",
          "| Principal | %s |" % trust["Principal"]["Federated"], "| Action | %s |" % trust["Action"],
          "| Condition operators | %s (exact match; no wildcard operator) |" % ", ".join(sorted(trust["Condition"]))]
    for k, v in sorted(trust["Condition"]["StringEquals"].items()):
        L.append("| %s | %s |" % (k, v))
    L += ["", "Permissions (what the role can do once assumed):", "", "| Statement | Actions | Resource |", "|---|---|---|"]
    for s in perm:
        a = s["Action"] if isinstance(s["Action"], list) else [s["Action"]]
        L.append("| %s | %s | %s |" % (s["Sid"], ", ".join(a), s["Resource"]))
    return "\n".join(L) + "\n"


def wrap(body):
    return BEGIN + "\n\n" + body + "\n" + END


def main():
    a = sys.argv[1:]
    if not a or a[0] not in ("--print", "--write", "--check") or (a[0] != "--print" and len(a) != 2):
        sys.exit(__doc__)
    block = wrap(build())
    if a[0] == "--print":
        print(block)
        return
    text = open(a[1]).read()
    rx = re.compile(re.escape(BEGIN) + r".*?" + re.escape(END), re.S)
    if not rx.search(text):
        sys.exit("markers not found in " + a[1])
    if a[0] == "--write":
        open(a[1], "w").write(rx.sub(lambda m: block, text, count=1))
        print("generated block written")
    else:
        same = rx.search(text).group(0) == block
        print("generated block is current" if same else "generated block is STALE: run --write")
        sys.exit(0 if same else 1)


if __name__ == "__main__":
    main()

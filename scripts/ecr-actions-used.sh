#!/usr/bin/env bash
set -uo pipefail
unset GITHUB_TOKEN
: "${ROLE_NAME:?set ROLE_NAME}" "${GH_REPO:?set GH_REPO}"
[ "$#" -ge 1 ] || { echo "give at least one run id"; exit 2; }
REGION=${AWS_REGION:-${AWS_DEFAULT_REGION:-$(aws configure get region)}}
tmp=$(mktemp -d); trap 'rm -rf "$tmp"' EXIT
aws iam get-role-policy --role-name "$ROLE_NAME" --policy-name ecr-push-flask-capstone --query PolicyDocument --output json \
  | jq -r '[.Statement[].Action]|flatten|map(sub("^ecr:";""))|sort|unique|.[]' > "$tmp/allowed.txt" || { echo "cannot read the live policy"; exit 2; }
for run in "$@"; do
  created=$(gh run view "$run" -R "$GH_REPO" --json createdAt --jq .createdAt) || { echo "cannot read run $run"; exit 2; }
  read -r start end < <(python3 - "$created" <<'PY'
import sys, datetime as d
t = d.datetime.fromisoformat(sys.argv[1].replace("Z", "+00:00")); f = lambda x: x.strftime("%Y-%m-%dT%H:%M:%SZ")
print(f(t - d.timedelta(minutes=5)), f(t + d.timedelta(minutes=90)))
PY
)
  aws cloudtrail lookup-events --region "$REGION" --lookup-attributes AttributeKey=EventSource,AttributeValue=ecr.amazonaws.com \
      --start-time "$start" --end-time "$end" --query 'Events[].CloudTrailEvent' --output json \
    | jq -r --arg s ":gha-${run}" '.[]|fromjson|select((.userIdentity.principalId // "")|endswith($s))|.eventName' \
    | sort | uniq -c | awk '{print $2" "$1}' > "$tmp/run-$run.txt"
done
python3 - "$tmp" "$@" <<'PY'
import os, sys
tmp, runs = sys.argv[1], sys.argv[2:]
allowed = [l.strip() for l in open(os.path.join(tmp, "allowed.txt")) if l.strip()]
counts = {}
for r in runs:
    c = {}
    for line in open(os.path.join(tmp, "run-%s.txt" % r)):
        k, _, n = line.strip().partition(" ")
        if k:
            c[k] = int(n)
    counts[r] = c
w = max(len(a) for a in allowed)
print("%-*s  %s" % (w, "allowed action", "  ".join("%12s" % ("run " + r[-6:]) for r in runs)))
for a in allowed:
    print("%-*s  %s" % (w, a, "  ".join("%12d" % counts[r].get(a, 0) for r in runs)))
others = sorted({k for r in runs for k in counts[r]} - set(allowed))
print("OTHER events observed (not in the policy; expected none): " + (", ".join(others) or "none"))
sane = all(all(counts[r].get(k, 0) > 0 for k in ("GetAuthorizationToken", "BatchCheckLayerAvailability", "PutImage")) for r in runs)
print("SANITY push-path events observed in every run: " + ("yes" if sane else "NO"))
reads = [a for a in ("BatchGetImage", "GetDownloadUrlForLayer") if a in allowed]
print("READ actions observed: " + ", ".join("%s=%d" % (a, sum(counts[r].get(a, 0) for r in runs)) for a in reads))
if not sane:
    print("RESULT: measurement unreliable (events missing or delayed); no pruning decision can be made")
    sys.exit(3)
cands = [a for a in reads if sum(counts[r].get(a, 0) for r in runs) == 0]
print("PRUNE-CANDIDATES: " + (", ".join(cands) or "none"))
print("RESULT: measurement reliable")
PY

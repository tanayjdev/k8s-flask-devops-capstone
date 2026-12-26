# Lab Reproduction Record (Day 25)

Status: COMPLETE
Date (UTC): 2026-12-26
Method: a fresh clone of origin/main at commit 4ff8ba2, run with an empty environment (env -i: no cloud variables, no GitHub token), into a second cluster named vault-lab-fresh beside the primary lab.
Commit reproduced: 4ff8ba2da6b7e8769b5f60e2f6045e4bf10eb495
Tools: docker 28.5.1-1,kind v0.33.0 go1.26.7 linux/am, kubectl , helmv4.3.0

## Output of scripts/lab-up.sh
```text
[3/8] Kubernetes Auth, policy and role: done
[4/8] random non-production test secret (never printed)
[5/8] Flask image flask-capstone:vault-lab loaded
[6/8] namespace, ServiceAccount and Deployment rolled out
PASS  lab-verify      [RESULT: 13 PASS / 0 FAIL]
PASS  auth-verify     [RESULT: 33 PASS / 0 FAIL]
PASS  runtime-verify  [RESULT: 20 PASS / 0 FAIL]
PASS  unit-tests      [Ran 17 tests in 13.775s]
LAB READY: kubectl context kind-vault-lab-fresh
```

## Documentation checks
scripts/check-docs.py: 17 of 17 on the working copy and in the fresh clone. scripts/check-docs.py --self-test: 8 of 8 (each planted fault fails its own check).

## Cold read of secrets/README.md
Findings and what was changed: APP_DIR in secrets/lab.env initially pointed to tests instead of . and ci-architecture.md needed clean generated markers; both were fixed in 4ff8ba2 before the fresh-clone run. Under two simultaneous kind clusters, vault-0's 3s readiness probe briefly timed out until it finished unsealing; once 1/1 Running, steps [3/8]-[8/8] all passed.

## Cleanup
scripts/lab-down.sh removed vault-lab-fresh; only vault-lab remains; no leftover containers.

## What this proves
- The committed files and the README are enough to rebuild the lab and pass the four verifiers without cloud or GitHub credentials.
- The documentation agrees with the code, the manifests, the pins and the workflow, and its checks fail when it does not.

## What this does not prove
- That the guide is understandable to someone who is not its author (the cold read is one reader).
- That it works on other operating systems, other tool versions or with a registry rate limit.
- Anything about production: the lab is dev-mode Vault in a local cluster.

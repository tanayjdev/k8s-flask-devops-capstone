# October 2 — Namespace Reachability and Configuration Recovery

## Scope
Validate dev/prod namespace deployments, service reachability, database
connectivity, and recovery from an intentionally incorrect dev DB_HOST.

## Environment
- Kubernetes context: kind-october-k8s
- Cluster: october-k8s
- Namespaces: dev, prod
- Evidence execution date: 2026-10-18 (UTC timestamps are preserved in the test log)

## Namespace reachability evidence
Source log: debugging-log/2026-10-02-namespace-tests.log

| Test | Recorded result |
|---|---|
| Dev client -> dev Flask service | PASS; exit code 0; healthy response; database connected |
| Dev client -> prod Flask service | PASS; exit code 0; healthy response; database connected |
| Prod client -> dev Flask service | PASS; exit code 0; healthy response; database connected |

## DB_HOST failure and recovery
- The dev ConfigMap was intentionally changed from `postgres-svc` to
  `postgres-svc.prod.svc.cluster.local`.
- During inspection, the local and live dev ConfigMap both contained the
  incorrect value. The dev Flask ReplicaSet had an unready pod with repeated
  restarts alongside a ready pod.
- The local ConfigMap was restored to `DB_HOST: "postgres-svc"`.
- The ConfigMap was applied and the dev Flask Deployment was restarted.
- Recovery verification confirmed runtime `DB_HOST=postgres-svc`.
- Dev and prod Flask Deployment rollouts both succeeded after recovery.
- Dev and prod health checks both returned
  `{"database":"connected","status":"healthy"}`.

Note: The exact HTTP response during the intentionally misconfigured interval
was not preserved as a separate captured response, so no specific failure
payload is claimed here.

## Outcome
The recorded namespace reachability tests passed. Post-restoration rollout,
runtime configuration, and health checks passed. Evidence was executed on
2026-10-18 while completing the October 2 learning task.

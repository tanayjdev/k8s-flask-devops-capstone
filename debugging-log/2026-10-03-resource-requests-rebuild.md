# October 3 — Resource Requests and Namespace Verification

## Evidence date

2026-10-18. This records verification performed while completing the
October 3 learning checklist; it does not claim the checks were run
on October 3 itself.

## 1. Metrics Server

- Image: registry.k8s.io/metrics-server/metrics-server:v0.9.0
- APIService: v1beta1.metrics.k8s.io
- Observed APIService availability: True
- `kubectl top nodes`: successful
- `kubectl top pods -n dev`: successful
- `kubectl top pods -n prod`: successful

## 2. Missing-resource-requests experiment

Temporarily removed the Flask container's resources block from the
prod Deployment manifest and applied the change.

Observed:
- The Deployment rollout completed.
- The live container resources object was empty during the experiment.
- `kubectl top pods -n prod` continued to report live CPU and memory.
- No HPA resources were found in dev or prod; HPA behavior was not tested.

## 3. Restoration

Restored the prod Deployment manifest from
`debugging-log/2026-10-03-prod-manifest-original.yaml`.

The restored manifest and backup had matching SHA-256 checksums:
`c0bb3188765afdc86b48b3dbaa41f0cbc00ecd11180f47c00a93c615ce1951b1`

Observed live Flask resources:

- dev requests: CPU 25m, memory 32Mi
- dev limits: CPU 75m, memory 64Mi
- prod requests: CPU 50m, memory 64Mi
- prod limits: CPU 150m, memory 128Mi

## 4. Workload status

At final verification:
- dev Flask Deployment: 1/1 available
- dev PostgreSQL Deployment: 1/1 available
- prod Flask Deployment: 3/3 available
- prod PostgreSQL Deployment: 1/1 available
- All four rollout-status commands succeeded.

Observed pod restarts in the final snapshot:
- dev Flask: 2
- dev PostgreSQL: 1
- prod PostgreSQL: 1
- prod Flask pods: 0 each

These workloads were Ready at the time of verification. The restarts
are recorded rather than treated as proof that no transient issues occurred.

## 5. HTTP health checks

All four requests returned:
`{"database":"connected","status":"healthy"}`

- dev client -> dev Flask: exit 0
- dev client -> prod Flask: exit 0
- prod client -> prod Flask: exit 0
- prod client -> dev Flask: exit 0

This verifies successful DNS resolution, HTTP access, and database-backed
health responses for these tests at the time they were run.

## 6. Storage safety and rebuild decision

The dev and prod namespaces each contain a bound 500Mi PostgreSQL PVC.
The StorageClass and PV reclaim policy are `Delete`.

A destructive namespace rebuild was not performed because deleting
namespaces could remove PVCs and associated storage. The PostgreSQL
data was preserved. The separate `default` namespace PVC and the old
`sept-k8s` cluster were not intentionally modified.

## 7. Completion limitations

- No HPA exists in dev or prod; HPA behavior remains untested.
- A destructive namespace rebuild was deliberately skipped.
- Historical DB_HOST misconfiguration response evidence and the
  Recreate-vs-RollingUpdate comparison still require review against
  their original evidence.
- This report records the checks actually observed; it does not claim
  those outstanding items passed.

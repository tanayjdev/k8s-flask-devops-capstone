# November 2026 — Technical Closeout Index

## Acceptance records

- `monitoring/evidence/stage1-acceptance.md`
  - Prometheus / kube-prometheus-stack
  - Flask `/metrics`
  - ServiceMonitor and Prometheus target UP
  - Application-specific PromQL
  - Grafana dashboard export
  - Metrics Server / kubectl top
  - Resource usage and documented disk-budget exception
  - Security review

- `monitoring/evidence/stage2-acceptance.md`
  - Loki Monolithic and filesystem-backed local lab storage
  - Alloy restricted to dev Flask logs
  - Real LogQL query results
  - Slack FIRING / RESOLVED delivery
  - Controlled dev Service break/recovery
  - AWS read-only inventory and cost visibility limitation

- `monitoring/evidence/flask-dev-observability-dashboard.json`
  - Exported Grafana dashboard JSON

## Explicit limitations / exceptions

- Root disk had 4.4 GiB free, below the preferred 8 GiB headroom threshold.
- Loki lab storage is local ephemeral `emptyDir`, not durable PVC storage.
- The Flask Deployment uses an image tag; runtime digest was captured, but the Deployment spec is not digest-pinned.
- Historical exit code 255 / reason Unknown restarts were observed; their cause was not confirmed.
- Cost Explorer access was denied, so a cost estimate was not obtained.
- An unassociated Elastic IP and EBS volumes attached to stopped instances were inventory findings only; no AWS changes were made.

## Scope

Terraform certification preparation/quiz and certification decision are excluded from this November closeout at the repository owner's request and will be handled independently.

## Safety statement

No production resources, PVCs, Kubernetes secrets, `/tmp/flask-secret-local.yaml`, AWS resources, or Slack webhooks were modified during the documented closeout.
# November 2026 — Stage 2 Acceptance Evidence

## Loki, Alloy, LogQL, Alertmanager, Dev Recovery Drill, and AWS Inventory

**Acceptance status:** PASS
**Environment:** Local Kubernetes development environment; AWS inventory in ap-south-1
**Production impact:** None
**AWS changes made:** None — inventory was read-only

### 1. Loki Monolithic

- Loki StatefulSet pod: `loki-0`.
- Pod status: Running; 1/1 ready.
- Replica count: one.
- `common.replication_factor`: 1.
- Storage backend: filesystem.
- Chunk directory: `/var/loki/chunks`.
- Rules directory: `/var/loki/rules`.
- Retention configuration: 24h.
- Image: `grafana/loki:3.7.11`.
- Storage uses local ephemeral `emptyDir` rather than a PVC.

**Storage qualification:** The local filesystem-backed lab storage was verified. It is ephemeral and is not represented as durable persistent storage.

### 2. Alloy log collection

- Alloy pod: Running; 1/1 ready.
- Alloy configuration restricted to the `dev` namespace.
- Discovery/relabeling filters the Flask application using `app=flask-app`.
- Stream labels include namespace, pod, app, and container.
- Static labels include `environment=dev` and `job=flask-dev`.
- Loki push endpoint: `http://loki.monitoring-logs.svc.cluster.local:3100/loki/api/v1/push`.

### 3. Real LogQL evidence

Query:

```logql
{environment="dev",job="flask-dev"}
```

Observed recent logs included Flask requests for `/health`, `/`, and `/metrics`, with HTTP 200 responses.

Second query:

```logql
{namespace="dev",app="flask-app"}
```

Observed result: one stream.

Loki labels API exposed labels including app, environment, instance, job, namespace, pod, and service_name.

### 4. Alertmanager Slack notification evidence

- Controlled synthetic alert delivered to `#alerts-lab`.
- FIRING notification received.
- RESOLVED notification received.
- Alert expression used: `vector(0)>1`.
- `sendResolved` enabled.
- Notification summary: “Controlled Slack notification test from the dev environment”.

The firing and resolved notification pair confirms the Slack notification path. The synthetic alert is not claimed to have been caused by the Service selector break drill.

### 5. Controlled dev-only Service break and recovery

- Dev Flask Service selector was deliberately mismatched.
- Service endpoints became empty during the controlled break.
- Service selector restored to `app=flask-app`.
- Recovered endpoint observed: `10.244.0.7:5000`.
- Dev Flask and PostgreSQL workloads remained 1/1 ready.
- Production was not touched.

This confirms the controlled dev-only break and recovery. The Slack synthetic alert test is documented separately.

### 6. AWS read-only orphan inventory

Region: `ap-south-1`

#### Stopped EC2 practice instances

| Instance ID | Name |
|---|---|
| i-077bdbd7182d3e3e3 | linux-practice-server |
| i-0f52589f3e81e304d | recovery-instance |
| i-0142f3e0c16058927 | june-practice-server |
| i-05b75db18f003c366 | vpc-test-server |

All four instances were observed stopped during inventory.

#### Elastic IP

- Allocation ID: `eipalloc-0454866b6394482e2`
- Public IP: `43.204.73.14`
- Association ID: absent.
- Network interface association: absent.
- Classification: unassociated / idle candidate for later owner review.

#### EBS volumes attached to stopped instances

| Volume ID | Attached instance |
|---|---|
| vol-07d30b0fe0e9c8380 | i-05b75db18f003c366 |
| vol-0e8bf0f0e4888b9c6 | i-077bdbd7182d3e3e3 |
| vol-0fdadc1e32fb60c08 | i-0142f3e0c16058927 |

- These were in-use gp3 8 GiB volumes attached to stopped instances.
- No unattached EBS volumes were found.
- The recovery instance was stopped and had a root EBS device `/dev/sda1`; its BlockDeviceMappings output was anomalously empty and should be rechecked before any action.

#### Other AWS resources

- No owned snapshots found.
- No ELBv2 or Classic Load Balancers found.
- No RDS instances found.

#### Cost visibility limitation

A November 2026 Cost Explorer query was denied with `AccessDenied` for `ce:GetCostAndUsage`. A cost estimate was not available from this audit. No IAM permission changes were made.

**AWS inventory conclusion:** PASS — read-only inventory completed; no AWS resource changes were made. The unassociated Elastic IP and stopped-instance attached volumes are inventory findings only, not deletion recommendations or completed cleanup.

### 7. Security / evidence handling

- Evidence files contain no secret values, credentials, tokens, or webhook URLs.
- DB_USER and DB_PASSWORD in `manifests/capstone-secret-template.yaml` were confirmed to be literal `<REPLACE>` template placeholders.
- No production resources, PVCs, Kubernetes secrets, or local secret files were changed.

## Stage 2 conclusion

**PASS.**

One-replica Loki with replication factor 1 and local lab storage was verified; reduced Alloy was shipping dev Flask logs; real LogQL queries returned recent logs; the Slack alert path delivered FIRING and RESOLVED notifications; the dev-only Service break/recovery was evidenced; and AWS orphan inventory was read-only with no changes made.
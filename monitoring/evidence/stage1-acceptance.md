# November 2026 — Stage 1 Acceptance Evidence

## Prometheus, Grafana, Flask Metrics, and Metrics Server

**Acceptance status:** PASS — documented disk-budget exception
**Environment:** Local Kubernetes development environment
**Production impact:** None

### 1. Prometheus / kube-prometheus-stack

- Helm chart version: 93.3.0.
- Prometheus Operator-managed Prometheus version: v3.16.0-distroless.
- Prometheus available and ready: 1/1.
- Grafana Deployment available: 1/1; Grafana pod containers: 3/3.
- Alertmanager available: 1/1.

### 2. Flask metrics instrumentation

- Running Flask source inspected inside the dev container.
- `/metrics` endpoint exists in `/app/app.py` at line 11.
- `/metrics` excluded from instrumentation at line 15.
- Dev image tag: `flask-docker-app:metrics-2b44b86`.
- Runtime image digest: `sha256:5df154363aff26c2c132720b85bf603d7cb5e334b2b73b8f9a9e6db8aaa186d5`
- Runtime digest captured. Deployment spec uses a tag rather than a digest-pinned reference.

### 3. ServiceMonitor and Prometheus target

- ServiceMonitor: `monitoring/flask-dev`.
- Release label: `release=kps`.
- Scrape path: `/metrics`.
- Scrape timeout: 10 seconds.
- Target port: 5000.
- Namespace selector: `dev`.
- Service selector: `app=flask-app`.
- Prometheus target: UP.
- Scrape URL: `http://10.244.0.7:5000/metrics`.
- Last scrape error: none.

### 4. Application-specific PromQL

Query:

```promql
sum(rate(flask_http_request_total[5m]))
```

Observed result: **0.3 requests/second**.

Observed application counter samples included GET / with HTTP 200: 1326 and GET with HTTP 500: 7.

### 5. Grafana dashboard

- Dashboard: `Flask Dev Observability`.
- UID: `adsdqmq`.
- Version: 7.
- Export: `monitoring/evidence/flask-dev-observability-dashboard.json`.
- JSON validated; title matched; six panels present.

Panels:
- Flask request rate
- HTTP requests by status
- Request rate by route
- P95 latency by route
- CPU
- Memory

The dashboard export and panel query definitions are retained. Separate screenshot-based visual-render verification is not claimed.

### 6. Metrics Server

- `kubectl top` independently verified through Metrics Server.
- Node sample: CPU 265m (13%); memory 2079Mi (26%).

### 7. Resource and disk budget

Observed workload usage:
- Alertmanager: 1m CPU / 33Mi memory.
- Grafana: 11m CPU / 462Mi memory.
- Prometheus Operator: 2m CPU / 30Mi memory.
- Prometheus: 8m CPU / 112Mi memory.

Root filesystem:
- Total: 32G.
- Used: 26G.
- Available: 4.4G.
- Used percentage: 86%.

**Disk-budget exception:** Available disk was 4.4 GiB, below the preferred 8 GiB threshold. Technical checks passed, but preferred disk headroom was not met. This is documented as an exception, not a disk-budget PASS.

Historical exit code 255 / reason Unknown restarts were observed. Current workloads were healthy at verification; Kubernetes warning events did not confirm the cause. Root cause remains unknown.

### 8. Security review

- Known credential-pattern scan returned no detected credential-token matches.
- `manifests/secret-demo.yaml` DEMO_TOKEN classified as a likely placeholder.
- `manifests/capstone-secret-template.yaml` DB_USER and DB_PASSWORD contain literal `<REPLACE>` placeholders, confirmed by repository owner.
- No secret-like files found in `monitoring/evidence/`.
- No credentials, tokens, webhook URLs, or secret values included in this evidence.

## Stage 1 conclusion

**PASS — documented disk-budget exception.**

Prometheus availability, Flask metrics instrumentation, ServiceMonitor configuration, target UP state, application-specific PromQL, Grafana dashboard export, and independent Metrics Server usage were verified. Disk headroom remains below the preferred threshold and is explicitly documented as an exception.
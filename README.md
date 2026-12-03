# flask-devops-app — Kubernetes Deployment & DevOps Capstone

A hands-on Kubernetes/DevOps learning project deploying a Flask application with PostgreSQL in a local `kind` cluster. The repository documents deployment, Helm lifecycle management, storage preservation, ingress/TLS, autoscaling, observability (Prometheus, Grafana, Loki, Grafana Alloy, Alertmanager), controlled failure engineering, diagnosis, recovery, and reproducibility.

**Project status:** Demonstration / learning project. **Not production-deployed.**

**Technical write-up:** [From Kubernetes Fundamentals to Helm, Ingress, TLS & Autoscaling: My Capstone Journey](https://dev.to/tanayjdev/from-kubernetes-fundamentals-to-helm-ingress-tls-autoscaling-my-capstone-journey-1je2)

![Kubernetes Flask + PostgreSQL Architecture](docs/k8s-flask-postgres-architecture.svg)

---

## Table of Contents

- [Project Overview](#project-overview)
- [Architecture](#architecture)
- [Environments](#environments)
- [Technology Stack](#technology-stack)
- [Helm](#helm)
- [Autoscaling](#autoscaling)
- [Observability and Alerting](#observability-and-alerting)
- [Ingress and TLS](#ingress-and-tls)
- [Resource Configuration](#resource-configuration)
- [Application Configuration and Secrets](#application-configuration-and-secrets)
- [Health Probes](#health-probes)
- [Storage and Data Preservation](#storage-and-data-preservation)
- [Service Discovery and Request Flow](#service-discovery-and-request-flow)
- [Security Decisions](#security-decisions)
- [Failure Engineering and Troubleshooting](#failure-engineering-and-troubleshooting)
- [Reproduction](#reproduction)
- [Verification and Evidence](#verification-and-evidence)
- [Automated Validation](#automated-validation)
- [Known Limitations](#known-limitations)
- [Deferred Work](#deferred-work)
- [Repository Structure](#repository-structure)

---

## Project Overview

This project is a practical Kubernetes engineering and debugging exercise. It focuses on understanding Kubernetes reconciliation and operating a multi-component application—not simply applying manifests.

Work documented in the repository includes:

- Flask and PostgreSQL deployment and internal networking.
- ConfigMap and Secret-based application configuration.
- Readiness, liveness, and startup probe behavior.
- Resource requests and limits.
- PersistentVolumeClaim-backed PostgreSQL storage.
- Dedicated ServiceAccount and workload API-access decisions.
- Helm chart development, values, helpers, releases, upgrades, rollback, and adoption of existing resources.
- Dev/Prod namespace isolation.
- Traefik Ingress, host/path routing, and TLS.
- Metrics-server prerequisites and Helm-managed CPU-based Horizontal Pod Autoscaling.
- Dev-scoped metrics, centralized logging, and alert notification verification (Prometheus, Grafana, Loki, Grafana Alloy, and Alertmanager).
- Dev-scoped metrics, centralized logging, and alert notification verification (Prometheus, Grafana, Loki, Grafana Alloy, and Alertmanager).
- Controlled failures, evidence-based diagnosis, recovery, and data-preservation checks.
- Reproducibility and documented verification procedures.

The project is a local learning environment. Successful tests in `kind` do not establish production readiness or production-grade durability, security, availability, or performance.

---

## Architecture

### High-level application flow

```text
                        External / Test Client
                                  |
                                  v
                         Traefik Ingress
                         HTTP / HTTPS routing
                                  |
                 +----------------+----------------+
                 |                                 |
                 v                                 v
             DEV NAMESPACE                    PROD NAMESPACE
                 |                                 |
        Dev Flask Ingress                  Prod Flask Ingress
                 |                                 |
                 v                                 v
          flask-app-svc                       flask-app-svc
             ClusterIP                           ClusterIP
                 |                                 |
                 v                                 v
        Flask Deployment                    Flask Deployment
        HPA-controlled                      Fixed replicas: 3
        1–3 replicas                         No HPA
                 |                                 |
                 v                                 v
           postgres-svc                       postgres-svc
             ClusterIP                           ClusterIP
                 |                                 |
                 v                                 v
        PostgreSQL Deployment              PostgreSQL Deployment
             1 replica                           1 replica
                 |                                 |
                 v                                 v
           postgres-pvc                       postgres-pvc
         Dev persistent storage             Prod persistent storage
```

### Configuration and workload identity

```text
flask-app-config  ────────► Flask Pod(s)
flask-app-secret  ────────► Flask Pod(s)
flask-app-sa      ────────► Flask Pod(s)
```

The Dev and Prod workloads are deployed into separate Kubernetes namespaces and use namespace-scoped resources, including their own PostgreSQL workload and PVC.

---

## Environments

| Environment | Namespace | Helm release | Chart version | Current documented workload state |
|---|---|---|---|---|
| Dev | `dev` | `flask-dev` | `0.4.0` | Flask Deployment controlled by HPA, 1–3 replicas; PostgreSQL 1 replica |
| Prod | `prod` | `flask-prod` | `0.3.0` | Flask Deployment fixed at 3 replicas; PostgreSQL 1 replica; no HPA |

The release versions and workload configuration above reflect the repository's recorded verification state. They are not a claim that both releases are currently running the same chart version.

### Namespace isolation

Dev and Prod use separate namespaces and separately managed Helm releases. They have distinct application and database resources, ConfigMaps, Secrets, Services, PVCs, and Ingress resources.

The project verifies separation and resource state within its local `kind` environment. Namespace isolation is not equivalent to a complete production security boundary.

---

## Technology Stack

- Kubernetes using a local `kind` cluster
- Helm
- Flask application
- PostgreSQL
- Kubernetes Deployments, Services, ConfigMaps, Secrets, ServiceAccounts, PVCs, and probes
- Metrics Server and `autoscaling/v2` HorizontalPodAutoscaler
- Prometheus (`kube-prometheus-stack`), ServiceMonitor, and PromQL
- Grafana (versioned 6-panel observability dashboard export)
- Loki (single-replica Monolithic), Grafana Alloy (namespace-scoped log collection), and LogQL
- Alertmanager (Slack notification state-transition testing)
- Traefik Ingress Controller
- TLS certificates stored as Kubernetes TLS Secrets
- Docker container images

---

## Helm

The application is managed using a Helm chart with shared templates and environment-specific values.

### Chart

```text
helm/flask-devops-app/
├── Chart.yaml
├── values.yaml
├── values-dev.yaml
├── values-prod.yaml
└── templates/
```

The chart includes templates for the application's Kubernetes resources and conditional HPA configuration.

### Releases

| Release | Namespace | Recorded deployed revision | Chart |
|---|---|---|---|
| `flask-dev` | `dev` | 9 | `flask-devops-app-0.4.0` |
| `flask-prod` | `prod` | 3 | `flask-devops-app-0.3.0` |

The Dev release includes the Helm-managed HPA. The Prod release does not.

### Helm lifecycle work

The documented exercises include:

- Chart creation and rendering.
- Shared templates, helper functions, and environment-specific values.
- Helm lint and rendered-manifest validation.
- Adoption of existing Kubernetes resources into Helm management.
- Upgrade failure diagnosis and recovery.
- Rollback.
- Verification that PostgreSQL PVC identity and data-preservation boundaries were maintained.
- Helm-managed Dev HPA integration.

Rendered examples are retained under [`docs/helm/rendered/`](docs/helm/rendered/). They are generated from the current source chart (`0.4.0`) and are review artifacts, not live-cluster exports. The recorded Prod release above remains at chart `0.3.0`; the rendered Prod example does not claim that Prod was upgraded.

---

## Automated Validation

GitHub Actions runs the Helm validation workflow on pushes to `main`, pull requests, and manual dispatch. It:

- runs `helm lint` against both Dev and Prod values;
- renders both releases using the pinned Helm version used for this project;
- parses the repository's Kubernetes manifests and rendered YAML;
- checks expected resource counts, HPA/replica settings, probes, Service ports, Ingress/TLS hosts, PVC settings, and external Secret references;
- fails when the checked-in Dev/Prod render snapshots differ from freshly generated output.

The checks validate chart rendering and repository YAML. They do **not** create a cluster, deploy workloads, or replace live runtime verification.

The validation logic is in [`scripts/validate_helm_render.py`](scripts/validate_helm_render.py), with the workflow in [`.github/workflows/helm-validation.yml`](.github/workflows/helm-validation.yml).

## Autoscaling

### Dev HPA

The Dev environment uses a `HorizontalPodAutoscaler` with API version `autoscaling/v2`.

| Setting | Value |
|---|---:|
| Target | `Deployment/flask-app` in `dev` |
| Minimum replicas | 1 |
| Maximum replicas | 3 |
| CPU utilization target | 70% |
| CPU request used for utilization | 25m |

The HPA is enabled through Dev Helm values. The Deployment's fixed `spec.replicas` is omitted when HPA is enabled so the autoscaler controls replica count.

### Verification status

The controlled HPA validation verified:

- Baseline at 1 replica with CPU below the configured target.
- Controlled load causing scale-up from 1 to 3 replicas.
- Three replicas becoming Ready during the test.
- Load removal and CPU reduction.
- The workload eventually returning to 1 replica.
- A controlled `scaleTargetRef` name failure and subsequent recovery.

The available evidence does **not** establish the exact natural intermediate `3 → 2 → 1` transition. This README does not claim that sequence.

Prod has no HPA and retains its fixed replica configuration.

---

## Observability and Alerting

A development Kubernetes observability lab for the Dev Flask workload, combining **Prometheus, Grafana, Loki, Grafana Alloy, and Alertmanager**.

### Metrics and Dashboards (Prometheus + Grafana)

- **Prometheus:** Configured a `ServiceMonitor` (`flask-dev`, `release=kps`) targeting the Dev Flask Service on port `5000` (`/metrics`, excluded from self-instrumentation) and verified that the scrape target was `UP`.
- **PromQL:** Queried application request metrics (`sum(rate(flask_http_request_total[5m]))`) and observed a point-in-time sample rate of approximately `0.3 requests/sec` during verification (not a load-test benchmark).
- **Grafana:** Exported a versioned dashboard JSON ([`monitoring/evidence/flask-dev-observability-dashboard.json`](monitoring/evidence/flask-dev-observability-dashboard.json)) containing six panels (request rate, HTTP status distribution, route-level rate, P95 latency by route, CPU, and memory).

### Centralized Logging (Grafana Alloy + Loki)

- **Grafana Alloy:** Configured log discovery and collection scoped to the `dev` namespace (`app=flask-app`) and forwarded streams to Loki.
- **Loki:** Deployed single-replica Monolithic Loki with local filesystem storage and 24-hour retention.
- **LogQL:** Verified queries (`{environment="dev",job="flask-dev"}` and `{namespace="dev",app="flask-app"}`) returning recent Flask application log streams.

### Alerting, Recovery, and AWS Inventory

- **Alertmanager:** Verified controlled alert notification state transitions (`FIRING` and `RESOLVED`) delivered to Slack.
- **Dev Service Recovery:** Performed a separate dev-only Service selector mismatch and recovery check, confirming endpoint restoration after fixing the selector.
- **AWS Read-Only Inventory:** Executed a read-only inventory of candidate idle resources without modifying AWS resources or calculating unverified cost savings.

### Observability Evidence

- [`monitoring/evidence/november-closeout.md`](monitoring/evidence/november-closeout.md)
- [`monitoring/evidence/stage1-acceptance.md`](monitoring/evidence/stage1-acceptance.md)
- [`monitoring/evidence/stage2-acceptance.md`](monitoring/evidence/stage2-acceptance.md)
- [`monitoring/evidence/flask-dev-observability-dashboard.json`](monitoring/evidence/flask-dev-observability-dashboard.json)

---

## Ingress and TLS

Traefik is used for HTTP/HTTPS ingress in the local cluster.

### Hosts

| Environment | Host |
|---|---|
| Dev | `dev.flask.k8s-capstone.local` |
| Prod | `flask.k8s-capstone.local` |

The repository documents host-based routing and path-based routing exercises, including a routing demonstration workload in Prod.

Separate TLS Secrets/certificates are used for Dev and Prod. The recorded verification includes certificate identity/SAN matching and validity checks for the certificates present in the tested environment.

Ingress/TLS behavior was exercised through controlled failure drills, diagnosis, and recovery. Local `kind` ingress and TLS verification do not establish public Internet exposure or production certificate lifecycle readiness.

---

## Resource Configuration

### Flask application

The following resource configurations were recorded from the tested deployments:

| Environment | Resource | Request | Limit |
|---|---|---:|---:|
| Dev | CPU | 25m | 75m |
| Dev | Memory | 32Mi | 64Mi |
| Prod | CPU | 50m | 150m |
| Prod | Memory | 64Mi | 128Mi |

The Dev CPU request is also the HPA utilization reference.

### PostgreSQL

The original project configuration documents the following baseline values:

| Resource | Request | Limit |
|---|---:|---:|
| CPU | 100m | 300m |
| Memory | 256Mi | 512Mi |

These are configuration baselines for the learning environment, not load-tested or production-tuned measurements.

---

## Application Configuration and Secrets

Non-sensitive application settings are provided through the ConfigMap `flask-app-config`. Documented environment settings include:

- `APP_MODE`
- `DB_HOST`
- `DB_NAME`
- `DB_PORT`

Database credentials are supplied through a Kubernetes Secret (`flask-app-secret` in the project configuration).

Runtime Secret values are not intended to be committed. Local credential creation and deployment instructions are documented separately; use the repository's Secret template and reproduction instructions rather than committing real credentials.

**Base64 is not encryption.** Kubernetes Secret confidentiality depends on access controls and cluster configuration, including encryption at rest where configured. This project does not claim an externally managed secrets system.

---

## Health Probes

The project uses Kubernetes startup, readiness, and liveness probes.

- **Readiness:** `/health` represents application health including the documented dependency-aware database check. An unready pod should not receive normal Service traffic.
- **Liveness:** `/` is used as the liveness endpoint based on the route's intended process-health semantics. Liveness should not be coupled unnecessarily to a transient external dependency.
- **Startup:** Startup protection allows the application time to initialize before normal readiness and liveness checks take effect.

Probe behavior, endpoint failures, and probe sensitivity were explored through controlled failure exercises. See the debugging history for specific test details.

---

## Storage and Data Preservation

PostgreSQL uses a `PersistentVolumeClaim` named `postgres-pvc` in each relevant namespace.

The local `kind` environment uses its configured local storage provisioning behavior. PVC-backed storage provides persistence across pod replacement, but it is not a backup strategy.

The repository records storage-preservation verification during Helm adoption, upgrades, rollback, and other controlled operations. The Dev and Prod PVCs have distinct bound volume identities in the recorded verification.

**Limitations:** the project does not demonstrate production-durable storage, tested disaster recovery, or a verified backup/restore process.

---

## Service Discovery and Request Flow

The Flask application uses Kubernetes Service DNS for internal communication.

```text
Flask application
    |
    +-- flask-app-svc  (ClusterIP; application traffic)
    |
    +-- postgres-svc   (ClusterIP; database traffic)
```

The documented application flow is:

```text
Client
  → Ingress
  → flask-app-svc
  → Flask Pod
  → postgres-svc
  → PostgreSQL Pod
  → postgres-pvc
```

Services provide stable discovery and routing independently of individual pod addresses.

---

## Security Decisions

### ServiceAccount and API access

The Flask workload uses the dedicated ServiceAccount `flask-app-sa`.

The application does not require Kubernetes API access for its core function. The recorded deployment configuration sets:

```yaml
automountServiceAccountToken: false
```

The RBAC audit found no application-specific Roles or RoleBindings required for this workload. The documented decision is **RBAC audited — no application RBAC required**, rather than granting unnecessary permissions.

### NetworkPolicy

NetworkPolicy work is **deferred**. The recorded local cluster uses `kindnet`, and enforcement was not verified. NetworkPolicy objects must not be represented as effective isolation unless the active CNI is confirmed to enforce them and the policy behavior is tested.

### Additional security limitations

- Kubernetes Secrets are used; an external secrets-management system is not implemented.
- Container image signing/provenance is not established.
- NetworkPolicy enforcement is not verified.
- Local namespace separation is not a complete production security boundary.
- The project is not a production security certification.

---

## Failure Engineering and Troubleshooting

Failure engineering is a core project activity. Controlled exercises include:

- Configuration failures.
- Service selector and routing failures.
- PostgreSQL dependency outages.
- Authentication/configuration errors.
- Broken readiness endpoints.
- Probe sensitivity and recovery behavior.
- Helm rendering, upgrade, rollback, and resource-adoption failures.
- Ingress/TLS failure drills.
- HPA target-reference failure and recovery.

The full chronological records are available in [`debugging-log/`](debugging-log/), including the October-specific log.

The diagnostic method is documented in [`docs/kubernetes-troubleshooting.md`](docs/kubernetes-troubleshooting.md). It emphasizes observing the actual Kubernetes state, checking events and logs, identifying the failure boundary, changing only the relevant component, and verifying recovery.

---

## Reproduction

For the documented rebuild and verification procedure, follow [`docs/reproduction.md`](docs/reproduction.md).

The repository records an isolated reproduction in namespace `sep28-repro`, including PostgreSQL and Flask rollouts, EndpointSlice checks, and a successful `/health` response indicating a connected database.

Follow the reproduction document for prerequisites, local Secret setup, commands, and cleanup. **Scope:** this is a verified September baseline rebuild in an isolated namespace, not a clean-cluster rebuild of the complete October Helm + Traefik + HPA environment. It verifies namespace-level reconstruction; it is not evidence of a fresh kind-cluster installation.

---

## Verification and Evidence

Verification is recorded through Kubernetes and Helm evidence rather than inferred from configuration alone.

The project evidence includes checks such as:

```bash
kubectl get deployments,pods,services,endpointslices -A
kubectl get pvc -A
kubectl get ingress -A
kubectl get hpa -A
helm list -A
helm history flask-dev -n dev
helm history flask-prod -n prod
helm get manifest flask-dev -n dev
helm get manifest flask-prod -n prod
```

Use the namespace and resource-specific commands in the relevant reproduction or debugging entry when checking a particular feature.

Supporting records:

- [`debugging-log/README.md`](debugging-log/README.md)
- [`debugging-log/october/README.md`](debugging-log/october/README.md)
- [`docs/october-sessions-20-30-evidence.md`](docs/october-sessions-20-30-evidence.md)
- [`docs/production-readiness-review.md`](docs/production-readiness-review.md) (September baseline snapshot)
- [`docs/helm-chart.md`](docs/helm-chart.md)
- [`docs/kubernetes-troubleshooting.md`](docs/kubernetes-troubleshooting.md)
- [`docs/reproduction.md`](docs/reproduction.md)
- [`docs/hpa-controlled-validation.md`](docs/hpa-controlled-validation.md)
- [`monitoring/evidence/november-closeout.md`](monitoring/evidence/november-closeout.md)
- [`monitoring/evidence/november-closeout.md`](monitoring/evidence/november-closeout.md)

Evidence is time-specific. The current state of a cluster can change after a verification record is created.

---

## Known Limitations

- Local `kind` learning environment; not production-deployed.
- PostgreSQL is a single replica per namespace; no database HA is implemented.
- No tested backup/restore or disaster-recovery procedure.
- Local storage provisioning is not production-durable storage.
- Kubernetes Secrets are not externally managed.
- Resource values are reasoned baselines, not production-tuned measurements.
- The bounded HPA exercise is a controlled lab validation, not a representative production-capacity benchmark; production throughput and capacity have not been established.
- Dev HPA behavior has been controlled-tested; the exact natural intermediate `3 → 2 → 1` sequence is not established by the available evidence.
- Prod has no HPA.
- Loki runs as a single replica with local ephemeral filesystem storage; log data is not durable.
- Lab root disk headroom during observability verification was 4.4 GiB (below the preferred 8 GiB threshold) and is recorded as a documented capacity exception.
- Controlled Slack alert tests verify notification state transitions, not production incident detection.
- NetworkPolicy enforcement is unverified and deferred.
- Image signing, provenance, and a production supply-chain security workflow are not implemented.
- Local ingress/TLS tests do not establish public exposure, automated certificate renewal, or production edge security.
- Namespace isolation does not replace a full production security architecture.

---

## Deferred Work

These are potential future extensions, not completed project features:

- EKS or another managed Kubernetes environment.
- Production-grade persistent storage and a tested backup/restore workflow.
- Managed PostgreSQL or a high-availability database design.
- External secrets management.
- NetworkPolicy implementation after CNI enforcement is verified.
- Image signing, provenance, and supply-chain controls.
- Further load testing and evidence-based resource tuning.
- Production-grade monitoring, alerting, and operational recovery procedures.

---

## Repository Structure

```text
.
├── debugging-log/
│   ├── README.md
│   └── october/
│       └── README.md
├── .github/
│   └── workflows/
│       └── helm-validation.yml
├── docs/
│   ├── helm-chart.md
│   ├── hpa-controlled-validation.md
│   ├── kubernetes-troubleshooting.md
│   ├── october-sessions-20-30-evidence.md
│   ├── production-readiness-review.md
│   ├── reproduction.md
│   └── helm/
│       └── rendered/
├── helm/
│   └── flask-devops-app/
│       ├── Chart.yaml
│       ├── values.yaml
│       ├── values-dev.yaml
│       ├── values-prod.yaml
│       └── templates/
├── manifests/
├── monitoring/
│   └── evidence/
├── scripts/
│   └── validate_helm_render.py
└── README.md
```

The tree above is an overview of the principal project areas, not an exhaustive listing of every file.

---

## Project Status

**Demonstration / learning project. NOT production-deployed.**

The project demonstrates practical Kubernetes and DevOps workflows, controlled failure engineering, Helm lifecycle operations, ingress/TLS configuration, storage-preservation checks, verified Dev HPA behavior, and dev-scoped observability/alerting in a local environment. Its documented successes and limitations are intentionally evidence-based.

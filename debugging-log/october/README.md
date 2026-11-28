# October 2026 debugging log

## 5 Oct 2026 — Helm template failure experiments

### Variant A — missing top-level key
The template temporarily referenced .Values.imagee.repository.
Observed lint output and exit code:
```text
==> Linting helm/flask-devops-app
[INFO] Chart.yaml: icon is recommended
[ERROR] templates/: flask-devops-app/templates/deployment.yaml:19:28
  executing "flask-devops-app/templates/deployment.yaml" at <.Values.imagee.repository>:
    nil pointer evaluating interface {}.repository

Error: 1 chart(s) linted, 1 chart(s) failed
```
Observed render output and exit code:
```text
Error: flask-devops-app/templates/deployment.yaml:19:28
  executing "flask-devops-app/templates/deployment.yaml" at <.Values.imagee.repository>:
    nil pointer evaluating interface {}.repository

Use --debug flag to render out invalid YAML
```

### Variant B — missing leaf key
The template temporarily referenced .Values.image.tagg.
Observed lint output and exit code:
```text
==> Linting helm/flask-devops-app
[INFO] Chart.yaml: icon is recommended

1 chart(s) linted, 0 chart(s) failed
```
Observed rendered output or error:
```text
---
# Source: flask-devops-app/templates/configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: flask-app-config
data:
  APP_MODE: "kubernetes-demo"
  DB_HOST: "postgres-svc"
  DB_NAME: "flaskapp"
  DB_PORT: "5432"

---
# Source: flask-devops-app/templates/service.yaml
apiVersion: v1
kind: Service
metadata:
  name: flask-app-svc
spec:
  type: ClusterIP
  selector:
    app: flask-app
  ports:
    - port: 80
      targetPort: 5000

---
# Source: flask-devops-app/templates/deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: flask-app
spec:
  replicas: 3
  selector:
    matchLabels:
      app: flask-app
  template:
    metadata:
      labels:
        app: flask-app
    spec:
      serviceAccountName: flask-app-sa
      automountServiceAccountToken: false
      containers:
        - name: flask
          image: "tanayjain29/flask-devops-app:"
          imagePullPolicy: IfNotPresent
          ports:
            - containerPort: 5000
          envFrom:
            - configMapRef:
                name: flask-app-config
          env:
            - name: DB_USER
              valueFrom:
                secretKeyRef:
                  name: flask-app-secret
                  key: DB_USER
            - name: DB_PASSWORD
              valueFrom:
                secretKeyRef:
                  name: flask-app-secret
                  key: DB_PASSWORD
          resources:
            requests:
              cpu: "50m"
              memory: "64Mi"
            limits:
              cpu: "150m"
              memory: "128Mi"
          startupProbe:
            httpGet:
              path: /health
              port: 5000
            periodSeconds: 3
            failureThreshold: 10
          readinessProbe:
            httpGet:
              path: /health
              port: 5000
            periodSeconds: 5
            failureThreshold: 2
          livenessProbe:
            httpGet:
              path: /
              port: 5000
            periodSeconds: 10
            failureThreshold: 3
```

### Restoration and final validation
The original Deployment template was restored from the saved good copy.
See docs/helm/rendered/prod-day1.yaml for the final rendered manifests.

### Live diff
See the actual diff captured during the October 5 session.
Every meaningful hunk must be reviewed; differences are not automatically harmless.

## 6 Oct 2026 — Helm values, helpers and releases
- Helper templates (`_helpers.tpl`) integrated across Deployment, Service, and ConfigMap.
- Environment-specific values (`values-dev.yaml` and `values-prod.yaml`) created and verified.
- Required image tag check validated (`image.tag=null` fails rendering).
- Ownership conflict and malformed ConfigMap type error boundaries verified in disposable namespaces.
- Raw Flask components successfully migrated to Helm releases (`flask-dev` in dev namespace, `flask-prod` in prod namespace).
- Endpoints, replica counts (Dev: 1, Prod: 3), and database-connected HTTP health probes verified via `helm-client` pods.
- PostgreSQL, PVCs, Secrets, and ServiceAccounts successfully preserved during migration.

## 8 Oct 2026 — Safe Helm Adoption and Migration
- Both environments (Dev & Prod) successfully migrated to full Helm management (7 resources each).
- PostgreSQL Deployments, Services, PVCs, and ServiceAccounts safely adopted via labels/annotations.
- Strict pre-upgrade diffs validated to prevent destructive `subPath` or PVC changes.
- Persistent volumes perfectly retained their exact identities and data.
- External application and database Secrets intentionally excluded from Helm management.
- HTTP `/health` endpoints and database connections confirmed healthy post-migration.

## 9 Oct 2026 — Helm upgrade, deliberate failure and rollback
- Chart version updated to 0.2.0 and normal upgrade verified.
- Deliberate service break (`targetPort=9999`) performed and diagnosed (Service routing failed while direct Pod-IP health check succeeded).
- Successful rollback to revision 5 (`GOOD_REV`) verified.
- PVC identity and database integrity (`visits` table count) fully preserved post-rollback.

## 10 Oct 2026 — Traefik Ingress + TLS Implementation
- Pinned Traefik controller (v41.6.0) installed in `traefik` namespace with ClusterIP service.
- Application chart upgraded to `0.3.0` with standard Kubernetes Ingress template.
- Separate self-signed TLS certificates generated and namespace-scoped secrets (`flask-tls-cert`) applied to `dev` and `prod`.
- HTTPS endpoints verified via port-forwarding with proper hostname resolution and trust validation.
- Standalone nginx `/demo` path-based routing demo successfully implemented in production.

## 12 Oct 2026 — Ingress and TLS Failure Drills & Recovery
- **Failure A (Wrong Host):** Patched dev Ingress host with a typo; observed unmatched host behavior; successfully restored original hostname.
- **Failure B (Wrong Path):** Patched demo Ingress path to `/wrongpath`; observed 404/failure while independent `/health` route remained healthy; restored `/demo`.
- **Failure C (Wrong Backend Port):** Patched demo Ingress backend port to `9999`; observed bad gateway/connection errors; restored port `80`.
- **Failure D (Controller Unavailable):** Scaled Traefik deployment to `0` replicas; observed service interruption; restored replicas and verified full recovery.
- **Failure E (Missing TLS Reference):** Patched production Ingress with a non-existent secret name; observed TLS/handshake fallback behavior; restored valid `flask-tls-cert` reference.

## 13 October — HPA Day 1 (Read-Only Prerequisite Gate & Design)
- **Workspace & Context:** `/workspaces/kubernetes-october` (`main`), context `kind-october-k8s`, Kubernetes server `v1.34.0` (client `v1.34.2`).
- **Node & CPU Capacity:** `october-k8s-control-plane` `Ready`; `2` capacity / `2` allocatable CPU; `1625m` (`81%`) requested, `375m` unrequested; `+50m` needed for `1 -> 3` scaling on `25m` CPU request.
- **Metrics Pipeline:** `metrics-server` `v0.9.0` (`1/1` Ready) with `--kubelet-insecure-tls` and `--metric-resolution=15s`; `v1beta1.metrics.k8s.io` `Available=True`; `kubectl top nodes` (`200m` / `10%` CPU, `1341Mi` / `16%` memory) and `kubectl top pods -n dev --containers` (`flask`: `3m` CPU / `22Mi`, `postgres`: `10m` CPU / `28Mi`) verified.
- **Workload & HPA Baseline:** `Deployment/flask-app` (`dev`) has `1/1` replicas, `RollingUpdate`, `25m` CPU request / `75m` limit (`32Mi` / `64Mi` memory), selector `app=flask-app`; no HPA in `dev` or `prod`; `autoscaling/v2` available; `kube-controller-manager` has no explicit `--horizontal-pod-autoscaler-*` flags (`300s` default scale-down stabilization).
- **Helm & Storage Gate:** `flask-dev` (`rev 8`) and `flask-prod` (`rev 3`) deployed on chart `0.3.0`; `8` resources in `flask-dev` manifest with no drift beyond trailing blank lines; PVCs bound (`dev`: `pvc-cb935e52-f84d-4489-b82c-ad557fe7e442`, `prod`: `pvc-690d2770-9d81-4405-bca4-f9c980ffa9c6`); external Secrets intact.
- **Readiness Decision:** `PASS` (no HPA created or applied today).

## 14 October — HPA Day 2: Helm Integration & Dev Deployment
- **Prerequisites & Baseline:** Context `kind-october-k8s` (server `v1.34.0`, Helm `v4.3.0+gbec5b06`); October 13 readiness gate `PASS`; `metrics-server` `v0.9.0` and `v1beta1.metrics.k8s.io` (`Available=True`) healthy; `flask-app` (`dev`) has `25m` CPU request / `75m` limit (`32Mi` / `64Mi` memory) and `1/1` ready replica; no HPA existed prior to upgrade.
- **Chart & Render Validation:** Chart bumped from `0.3.0` to `0.4.0`; added `hpa:` defaults (`enabled: false`) in `values.yaml`, enabled `hpa` (`minReplicas: 1`, `maxReplicas: 3`, `targetCPUUtilization: 70`) in `values-dev.yaml`, disabled `hpa` in `values-prod.yaml`, conditionally omitted `spec.replicas` in `templates/deployment.yaml` when `.Values.hpa.enabled` is true, and added `templates/hpa.yaml` (`autoscaling/v2`). `helm lint` passed; dev rendered 9 resources (1 HPA, `spec.replicas` omitted on `flask-app`); prod rendered 8 resources (0 HPAs, fixed replicas preserved); no Secrets rendered.
- **Deployment & Isolation:** Upgraded `flask-dev` in `dev` (rev 8 -> 9); created `HorizontalPodAutoscaler/flask-app-hpa` (`autoscaling/v2`) targeting `Deployment/flask-app` (`1` to `3` replicas, `70%` CPU utilization); `postgres-pvc` volume `pvc-cb935e52-f84d-4489-b82c-ad557fe7e442` remained `Bound` and unchanged; `flask-prod` remained at revision `3` with no HPA.

## 15 October — HPA Day 3: Historical Session Record

- October 15 was the planned HPA validation session. The historical Session 30 evidence record explicitly identified multi-replica scale-up and natural scale-down as unproven at closure.
- The subsequently performed controlled HPA load test, scale-up, target-reference failure/recovery drill, and post-test verification were executed on **28 November 2026**, not October 15.
- November 28 execution evidence is recorded separately below. These results must not be represented as October 15 execution evidence.

## 16 October — HPA Verification Plan & Security/Infrastructure Gates

- **HPA Status at October Closure:** The Session 30 evidence record documented the Dev HPA configuration (`minReplicas: 1`, `maxReplicas: 3`, CPU target `70%`) but explicitly recorded natural scale-down as **PENDING — NOT PROVEN**. The later November 28 controlled test separately confirmed scale-up to `3` replicas and eventual return to `1`; the exact natural `3 -> 2 -> 1` sequence is not claimed without supporting evidence.
- **Dev/Prod & Storage Audit:** Dev and Prod workload configurations were documented as isolated. PostgreSQL PVC identities were preserved:
  - Dev: `pvc-cb935e52-f84d-4489-b82c-ad557fe7e442`
  - Prod: `pvc-690d2770-9d81-4405-bca4-f9c980ffa9c6`
  - Neither PVC/PV nor PostgreSQL was deleted, recreated, or mutated.
- **TLS:** The Session 30 closure record documented the Dev and Prod TLS certificate/SAN/expiry verification. These are recorded closure findings; this section does not independently assign new execution timestamps.
- **RBAC:** `flask-app-sa` was audited; no application-specific Roles/RoleBindings were required. `automountServiceAccountToken: false`.
- **NetworkPolicy:** Deferred because kindnet CNI enforcement was not verified.
- **Terraform Native S3 Locking Gate (`/workspaces/aws-automation`):** Migration/deployment was deferred. No Terraform apply, destroy, or infrastructure mutation was performed for this gate.

## 28 November 2026 — HPA Controlled Load Test & Failure Recovery

- **Baseline:** Context `kind-october-k8s`, namespace `dev`, `HorizontalPodAutoscaler/flask-app-hpa` targeting `Deployment/flask-app`; minimum `1`, maximum `3`, CPU target `70%` over the `25m` CPU request. At `12:48:53 UTC`, CPU was `8%/70%` with `1` replica.
- **Controlled Load:** Started bounded `load-gen` against `http://flask-app-svc.dev.svc.cluster.local/health` at `12:51:31 UTC`.
- **Scale-Up:** At `12:52:02 UTC`, observed CPU `240%/70%` (`60m`); HPA initiated scale-up to `3` replicas. At `12:52:29 UTC`, all `3/3` Flask replicas were Ready and HPA reported `300%/70%`.
- **Load Cleanup:** Deleted `load-gen` at `12:52:30 UTC`. At `12:53:02 UTC`, CPU had dropped to `181%/70%`, while the HPA still retained `3` replicas during stabilization.
- **Failure/Recovery Drill:** Temporarily changed HPA `scaleTargetRef.name` to `flask-app-typo` at `13:02:55 UTC` and restored it to `flask-app` at `13:03:12 UTC`. Recovery and alignment with the `flask-dev` Helm release revision `9` were verified.
- **Final State:** HPA reported `8%/70%`, minimum `1`, maximum `3`, current `1`; Flask Deployment was `1/1` Ready.
- **Evidence Limitation:** This execution confirms scale-up from `1` to `3` and the eventual return to `1` after the load was removed. The supplied evidence does **not** establish the exact natural intermediate `3 -> 2 -> 1` transition, so that sequence is not claimed.
- **Safety:** Production remained at Helm revision `3` without an HPA. PostgreSQL PVCs remained Bound with unchanged volume identities. `load-gen` was removed and the Traefik port-forward was stopped.
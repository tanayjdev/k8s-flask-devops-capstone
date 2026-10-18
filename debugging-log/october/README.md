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

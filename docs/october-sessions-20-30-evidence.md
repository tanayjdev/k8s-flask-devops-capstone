# October 2026 Capstone — Verified Evidence & Closure Record (Sessions 20–30)

- **Evidence Scope:** October 20–30 capstone sessions
- **Repository & Branch:** `/workspaces/kubernetes-october` on `main` (base commit `ecafef1`)
- **Cluster & Versions:** `kind-october-k8s` (`october-k8s-control-plane` `Ready`), Kubernetes server `v1.34.0`, Helm `v4.3.0+gbec5b06`

> **Evidence boundary:** This record preserves what was established at Session 30 closure. At that point, multi-replica HPA scale-up and natural scale-down had not been proven. The separate [HPA Controlled Validation & Recovery](hpa-controlled-validation.md) record documents additional controlled validation: scale-up from 1 to 3 Ready replicas and an eventual return to 1. It does not establish the exact natural intermediate `3 → 2 → 1` sequence.

## 1. Helm Releases & Workloads
- `flask-dev` (`dev` namespace): `deployed`, revision `9`, chart `flask-devops-app-0.4.0` (`flask-app` `1/1` Ready, `flask-app-svc:80` -> `10.244.0.6:5000`, `postgres` `1/1` Ready).
- `flask-prod` (`prod` namespace): `deployed`, revision `3`, chart `flask-devops-app-0.3.0` (`flask-app` `3/3` Ready, `routing-demo-nginx` `1/1` Ready, `postgres` `1/1` Ready, no HPA).
- `traefik` (`traefik` namespace): `deployed`, revision `1`, chart `traefik-41.6.0` (`v3.7.13`, `1/1` Running).

## 2. Ingress & Lab TLS (Sessions 20–22)
- `dev.flask.k8s-capstone.local` (`dev/flask-tls-cert`, `kubernetes.io/tls`) and `flask.k8s-capstone.local` (`prod/flask-tls-cert`, `kubernetes.io/tls`) verified with SANs, expiry checks, live SHA-256 certificate fingerprints, and HTTPS `/health` (`HTTP 200` with `--cacert` and `--resolve`, no `-k`).

## 3. Metrics Server, CPU Request & Dev HPA (Sessions 23–30)
- `metrics-server` (`kube-system`, `v0.9.0`, `1/1` Running) and `v1beta1.metrics.k8s.io` (`Available=True`) verified; `kubectl top nodes` and `kubectl top pods -n dev --containers` returning live metrics.
- `dev` `flask` container CPU request `25m` / CPU limit `75m` (`3m`–`13m` observed across bounded checks).
- `dev/flask-app-hpa` (`autoscaling/v2`) configured with `minReplicas: 1`, `maxReplicas: 3`, target CPU utilization `70%` (`AbleToScale=True`, `ScalingActive=True`, `ScalingLimited=False`).
- **Session 30 closure state:** Multi-replica scale-up (a `52%/70%` peak was observed in Session 28) and natural scale-down were not proven within this record's session scope. The supplemental controlled validation is recorded separately. RBAC was audited as `NO APPLICATION RBAC REQUIRED` (`flask-app-sa`, `automountServiceAccountToken: false`); `NetworkPolicy` remains `DEFERRED` (`kindnet` CNI enforcement unconfirmed).

## 4. Storage Identity Preservation
- `dev/postgres-pvc`: `Bound` -> `pvc-cb935e52-f84d-4489-b82c-ad557fe7e442`
- `prod/postgres-pvc`: `Bound` -> `pvc-690d2770-9d81-4405-bca4-f9c980ffa9c6`
- Neither PVC/PV nor PostgreSQL was deleted, recreated, or mutated.

## 5. Terraform Native S3 Locking Gate (`/workspaces/aws-automation`)
- Repo `/workspaces/aws-automation` (`main`, `bf3eb7d`), `Terraform v1.15.6`, AWS caller identity `<AWS_ACCOUNT_ID>` (`tanay-boto3-user`) checked; migration is `DEFERRED` (no root `.tfstate` found in root directory; DynamoDB lock table not deleted).

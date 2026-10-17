# 1 October 2026 — Metrics Server and Deployment Strategies

## Environment and Metrics Server

- Roadmap lesson date: 1 October 2026.
- Actual practical execution date: 17 October 2026 (catch-up).
- Workspace: /workspaces/kubernetes-october.
- Kubernetes context: kind-october-k8s.
- Kubernetes client: v1.34.2.
- Kubernetes server: v1.34.0.
- Metrics Server image: registry.k8s.io/metrics-server/metrics-server:v0.9.0.
- Kind-only TLS workaround: --kubelet-insecure-tls added once after logs showed kubelet certificate verification failed because the node IP was absent from the certificate IP SANs.
- Metrics API: v1beta1.metrics.k8s.io reported Available=True.
- Node metrics observed: CPU 179m (8%), memory 834Mi (10%) in the final verification sample.
- Pod metrics: kubectl top pods -A returned actual CPU/memory samples.
- Security note: insecure kubelet TLS is a lab-only workaround, not the routine configuration for EKS.

## Capstone readiness

- PostgreSQL Deployment: rollout succeeded.
- PostgreSQL PVC: Bound, 500Mi.
- PostgreSQL Service EndpointSlice: populated.
- Flask Deployment: 2/2 replicas ready.
- Flask Service EndpointSlice: two Pod endpoints observed.
- Health response: {"database":"connected","status":"healthy"}.
- strategy-client was Ready and returned the healthy response before being deleted after the test.

## Recreate trial

- Observed rollout window: 2026-10-17 17:36:12–17:36:53 UTC.
- Successful request samples in the window: 26.
- Failed request samples in the window: 4.
- The combined log recorded failures at 17:36:44, 17:36:46, 17:36:48 and 17:36:51 UTC.
- Result: a temporary availability impact was observed during this Recreate trial.

## RollingUpdate trial

- Observed rollout window: 2026-10-17 17:38:43–17:38:56 UTC.
- Successful request samples in the window: 10.
- Failed request samples in the window: 0.
- Result: counts above are derived from recorded request samples for this window; they are not a guarantee of zero failures in every deployment.

## Comparison and limitations

The request watch ran continuously across both trials. The original combined log is preserved separately; the per-trial logs are filtered from it by the observed rollout timestamps. Therefore, these are windowed observations from one combined watch, not two independently started watch processes. Compare the actual counts above and avoid claiming a universal availability guarantee.

## Restoration

- Canonical manifest strategy: RollingUpdate.
- Kubernetes-reported strategy after restoration: RollingUpdate.
- Final Flask Deployment rollout: successfully rolled out.
- Metrics Server: 1/1 ready.
- Metrics API: Available=True.
- kubectl top nodes and kubectl top pods -A: actual values returned.

## Metrics Server resource configuration

- Resource requests inspected: CPU 100m, memory 200Mi.
- Resource limits: none configured in the inspected Deployment.
- These values are the observed configuration, not a recommendation for every environment.

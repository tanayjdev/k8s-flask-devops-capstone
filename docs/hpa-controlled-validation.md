# HPA Controlled Validation & Recovery

This supplemental record documents controlled validation of the Dev HorizontalPodAutoscaler and its recovery behavior in the local kind cluster. It is kept separate from the dated session log.

## Configuration

- Cluster context: `kind-october-k8s`
- Namespace: `dev`
- HPA: `HorizontalPodAutoscaler/flask-app-hpa`
- Target: `Deployment/flask-app`
- API: `autoscaling/v2`
- Minimum replicas: `1`
- Maximum replicas: `3`
- CPU utilization target: `70%`
- CPU request used for utilization: `25m`

## Controlled load validation

- **Baseline:** CPU utilization was `8%/70%` with `1` replica.
- **Load generation:** A bounded `load-gen` workload sent requests to `http://flask-app-svc.dev.svc.cluster.local/health`.
- **Scale-up:** CPU utilization reached `240%/70%` (`60m`), and the Flask Deployment reached `3/3` Ready replicas. HPA subsequently reported `300%/70%` CPU utilization.
- **Load removal:** The `load-gen` workload was removed. CPU utilization decreased to `181%/70%` while the HPA retained `3` replicas during stabilization.
- **Eventual return:** HPA later reported `8%/70%` CPU utilization with `1` current replica, and the Flask Deployment was verified at `1/1` Ready.

## Failure and recovery

The HPA `scaleTargetRef.name` was temporarily changed to the invalid target `flask-app-typo`. The failure was observed, the target was restored to `flask-app`, and HPA recovery was verified against the `flask-dev` Helm release.

## Evidence boundaries

- The controlled validation establishes scale-up from `1` to `3` Ready replicas and an eventual return to `1` after load removal.
- The exact natural intermediate `3 → 2 → 1` transition was not independently established and is not claimed.
- Prod remained unchanged at Helm revision `3`, with a fixed Flask replica count of `3` and no HPA.
- The Dev and Prod PostgreSQL PVCs remained Bound with their recorded volume identities:
  - Dev: `pvc-cb935e52-f84d-4489-b82c-ad557fe7e442`
  - Prod: `pvc-690d2770-9d81-4405-bca4-f9c980ffa9c6`

## Related operational checks

- Dev and Prod TLS certificate identity, SAN, and expiry checks are documented as closure findings.
- `flask-app-sa` was audited; no application-specific Roles or RoleBindings were required. `automountServiceAccountToken: false`.
- NetworkPolicy enforcement remains deferred because kindnet enforcement was not verified.
- The Terraform native S3 locking gate in `/workspaces/aws-automation` remained deferred; no Terraform `apply`, `destroy`, or infrastructure mutation was performed for that gate.
- The bounded load generator was removed and the Traefik port-forward was stopped. The Dev HPA and application workloads were left in their verified final state.

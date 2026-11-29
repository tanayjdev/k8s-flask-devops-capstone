# Helm Chart — Initial Conversion Notes (October 5–6)

> **Historical phase note:** This page describes only the first chart-conversion phase, when the Flask Deployment, Service, and ConfigMap were initially templated. The chart was subsequently expanded to cover PostgreSQL, PVCs, ServiceAccount, Ingress, and conditional HPA resources. Do not treat the narrow initial scope below as the final chart inventory; see the [current chart](../helm/flask-devops-app/) and [October log](../debugging-log/october/README.md).

Chart location: helm/flask-devops-app/

## Initial Scope: October 5–6
The chart templates only the Flask Deployment, Service and ConfigMap.
PostgreSQL, PVCs, Secret and ServiceAccount remain outside the chart
during this phase and continue to be managed by raw manifests.

## Decisions
- Preserve stable names: flask-app, flask-app-svc, flask-app-config.
- Use the actual pinned image tag sha-a8f36ea.
- Parameterize replicas and environment-specific resource values.
- Preserve the actual probe paths and timings.
- Preserve automountServiceAccountToken: false.
- Keep DB_PORT as a string in ConfigMap data.
- Render and review differences before any installation.
- No Helm release is installed as part of October 5.

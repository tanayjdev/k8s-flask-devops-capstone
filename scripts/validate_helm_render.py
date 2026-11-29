#!/usr/bin/env python3
"""Validate the expected Dev/Prod invariants in Helm-rendered manifests."""

from collections import Counter
from pathlib import Path
import sys

import yaml


def fail(message: str) -> None:
    raise SystemExit(f"FAIL: {message}")


def require(condition: bool, message: str) -> None:
    if not condition:
        fail(message)


def load_documents(path: str) -> list[dict]:
    source = Path(path)
    if not source.is_file():
        fail(f"rendered manifest does not exist: {source}")
    documents = [doc for doc in yaml.safe_load_all(source.read_text(encoding="utf-8")) if doc]
    require(bool(documents), f"{source} contains no Kubernetes resources")
    return documents


def get_resource(documents: list[dict], kind: str, name: str) -> dict:
    matches = [
        doc for doc in documents
        if doc.get("kind") == kind and doc.get("metadata", {}).get("name") == name
    ]
    require(len(matches) == 1, f"expected exactly one {kind}/{name}; found {len(matches)}")
    return matches[0]


def check_environment(path: str, environment: str) -> None:
    docs = load_documents(path)
    kinds = Counter(doc.get("kind") for doc in docs)
    expected = {
        "ServiceAccount": 1,
        "ConfigMap": 1,
        "PersistentVolumeClaim": 1,
        "Service": 2,
        "Deployment": 2,
        "Ingress": 1,
    }
    if environment == "dev":
        expected["HorizontalPodAutoscaler"] = 1
    require(kinds == Counter(expected), f"{environment}: unexpected resource inventory: {dict(kinds)}")
    require(not any(doc.get("kind") == "Secret" for doc in docs),
            f"{environment}: runtime Secret data must remain external to the chart")

    get_resource(docs, "ServiceAccount", "flask-app-sa")
    config = get_resource(docs, "ConfigMap", "flask-app-config")
    require(config.get("data", {}).get("DB_HOST") == "postgres-svc",
            f"{environment}: ConfigMap DB_HOST must be postgres-svc")

    app = get_resource(docs, "Deployment", "flask-app")
    app_spec = app.get("spec", {})
    pod_spec = app_spec.get("template", {}).get("spec", {})
    require(pod_spec.get("serviceAccountName") == "flask-app-sa",
            f"{environment}: Flask must use flask-app-sa")
    require(pod_spec.get("automountServiceAccountToken") is False,
            f"{environment}: ServiceAccount token automount must be disabled at Pod level")

    containers = pod_spec.get("containers", [])
    flask = next((container for container in containers if container.get("name") == "flask"), None)
    require(flask is not None, f"{environment}: Flask container is missing")
    resources = flask.get("resources", {})
    expected_cpu = "25m" if environment == "dev" else "50m"
    expected_memory = "32Mi" if environment == "dev" else "64Mi"
    require(resources.get("requests", {}).get("cpu") == expected_cpu,
            f"{environment}: unexpected Flask CPU request")
    require(resources.get("requests", {}).get("memory") == expected_memory,
            f"{environment}: unexpected Flask memory request")

    env = {entry.get("name"): entry for entry in flask.get("env", [])}
    for variable in ("DB_USER", "DB_PASSWORD"):
        reference = env.get(variable, {}).get("valueFrom", {}).get("secretKeyRef", {})
        require(reference.get("name") == "flask-app-secret",
                f"{environment}: {variable} must reference the external flask-app-secret")

    probes = flask
    require(probes.get("startupProbe", {}).get("httpGet", {}).get("path") == "/health",
            f"{environment}: startup probe must use /health")
    require(probes.get("readinessProbe", {}).get("httpGet", {}).get("path") == "/health",
            f"{environment}: readiness probe must use /health")
    require(probes.get("livenessProbe", {}).get("httpGet", {}).get("path") == "/",
            f"{environment}: liveness probe must use /")

    postgres = get_resource(docs, "Deployment", "postgres")
    require(postgres.get("spec", {}).get("replicas") == 1,
            f"{environment}: PostgreSQL must remain a single replica")

    pvc = get_resource(docs, "PersistentVolumeClaim", "postgres-pvc")
    pvc_spec = pvc.get("spec", {})
    require(pvc_spec.get("resources", {}).get("requests", {}).get("storage") == "500Mi",
            f"{environment}: PostgreSQL PVC request must be 500Mi")
    require(pvc_spec.get("storageClassName") == "standard",
            f"{environment}: PostgreSQL PVC storageClassName must be standard")

    app_service = get_resource(docs, "Service", "flask-app-svc")
    app_port = app_service.get("spec", {}).get("ports", [{}])[0]
    require(app_port.get("port") == 80 and app_port.get("targetPort") == 5000,
            f"{environment}: Flask Service must map port 80 to targetPort 5000")

    postgres_service = get_resource(docs, "Service", "postgres-svc")
    pg_port = postgres_service.get("spec", {}).get("ports", [{}])[0]
    require(pg_port.get("port") == 5432 and pg_port.get("targetPort") == 5432,
            f"{environment}: PostgreSQL Service must expose 5432")

    ingress = get_resource(docs, "Ingress", "flask-app-ingress")
    expected_host = (
        "dev.flask.k8s-capstone.local"
        if environment == "dev"
        else "flask.k8s-capstone.local"
    )
    ingress_spec = ingress.get("spec", {})
    require(ingress_spec.get("rules", [{}])[0].get("host") == expected_host,
            f"{environment}: unexpected Ingress host")
    tls = ingress_spec.get("tls", [{}])[0]
    require(expected_host in tls.get("hosts", []) and tls.get("secretName") == "flask-tls-cert",
            f"{environment}: TLS host/Secret reference mismatch")

    if environment == "dev":
        require("replicas" not in app_spec,
                "dev: fixed Deployment replicas must be omitted while HPA is enabled")
        hpa = get_resource(docs, "HorizontalPodAutoscaler", "flask-app-hpa")
        hpa_spec = hpa.get("spec", {})
        require(hpa_spec.get("scaleTargetRef", {}).get("name") == "flask-app",
                "dev: HPA must target Deployment/flask-app")
        require(hpa_spec.get("minReplicas") == 1 and hpa_spec.get("maxReplicas") == 3,
                "dev: HPA replica bounds must be 1–3")
        metric = hpa_spec.get("metrics", [{}])[0].get("resource", {}).get("target", {})
        require(metric.get("averageUtilization") == 70,
                "dev: HPA CPU utilization target must be 70%")
    else:
        require(app_spec.get("replicas") == 3,
                "prod: Flask Deployment must retain fixed replica count 3")
        require(not any(doc.get("kind") == "HorizontalPodAutoscaler" for doc in docs),
                "prod: HPA must remain disabled")

    print(f"PASS: {environment} render ({len(docs)} resources; HPA {'enabled' if environment == 'dev' else 'disabled'})")


def main() -> None:
    if len(sys.argv) != 3:
        fail("usage: validate_helm_render.py <dev-render.yaml> <prod-render.yaml>")
    check_environment(sys.argv[1], "dev")
    check_environment(sys.argv[2], "prod")


if __name__ == "__main__":
    main()

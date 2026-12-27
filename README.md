# Kubernetes & DevSecOps Engineering Capstone

[![DevSecOps CI](https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/workflows/devsecops-ci.yml/badge.svg)](https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/workflows/devsecops-ci.yml)

An evidence-driven engineering project combining a **Kubernetes failure-engineering lab** with a **fail-closed DevSecOps CI/CD pipeline** for a Flask + PostgreSQL application.

- **Kubernetes lab:** local multi-node `kind` cluster, reusable Helm chart, Traefik Ingress/TLS, Dev/Prod namespaces, HPA, Prometheus, Grafana, Loki, Grafana Alloy, Alertmanager, and controlled failure/recovery tests.
- **DevSecOps pipeline:** GitHub Actions pinned to full 40-character SHAs, `python:3.x-slim` base image assertion, fail-closed Trivy scan (`CRITICAL`/`HIGH`) before AWS auth, strict AWS OIDC (`sub`/`aud`), immutable SHA-tagged ECR pushes, digest-pinned Syft SPDX SBOMs, keyless Cosign signing/verification, and Vault Kubernetes Auth for runtime secrets.
- **Scope:** local learning and engineering demonstration environment — **not production-deployed**.

## Start here

| Destination | Purpose |
|---|---|
| [`.github/workflows/devsecops-ci.yml`](.github/workflows/devsecops-ci.yml) | Inspect the DevSecOps pipeline |
| [GitHub Actions runs](https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/workflows/devsecops-ci.yml) | Inspect real workflow runs |
| [Frozen evidence pack (`e9c9558`)](https://github.com/tanayjdev/k8s-flask-devops-capstone/tree/e9c95583a0f6b020a978ed38e1e614531c9ff5a2/docs/december-2026/evidence-pack) | Inspect sanitized December evidence |
| [`docs/december-2026/december-exit-gate.md`](docs/december-2026/december-exit-gate.md) | Inspect the frozen Day 27 exit-gate report (`december-2026-final`) |
| [`docs/december-2026/exit-gate-notes-r2.md`](docs/december-2026/exit-gate-notes-r2.md) | Inspect the repaired r2 verification notes (PR #56, #57) |
| [Dev.to write-up](https://dev.to/tanayjdev/i-built-a-fail-closed-cicd-pipeline-trivy-aws-oidc-vault-sboms-and-signed-image-digests-14pn) | Full technical breakdown and limits |

## Architecture

### 1. DevSecOps CI/CD pipeline (AWS)

```text
GitHub Actions (push to main)
 ├─ build-scan  [no cloud credentials]
 │    └─ assert python:3.x-slim -> docker build -> Trivy fail-closed (CRITICAL,HIGH)
 ├─ sbom        [no cloud credentials]
 │    └─ digest-pinned Syft -> SPDX JSON SBOM
 ├─ publish     [needs build-scan; AWS OIDC id-token: write]
 │    └─ strict sub/aud IAM trust -> immutable SHA tag push to ECR
 │       -> digest cross-check -> keyless Cosign sign -> Cosign verify
 └─ evidence    [needs sbom & publish; no cloud credentials]
      └─ bind SBOM, image digest, and signature record
```

### 2. Local Kubernetes & observability lab (`kind`)

- **Workloads:** Flask + PostgreSQL across separate Dev and Prod namespaces with independent Helm releases, PVCs, ConfigMaps/Secrets, and startup/readiness/liveness probes.
- **Networking & scaling:** Traefik Ingress with host/path routing and TLS; Helm-managed `autoscaling/v2` HPA in Dev (1–3 replicas, 70% CPU target).
- **Observability:** Prometheus (`ServiceMonitor`), 6-panel Grafana dashboard, Grafana Alloy + Loki log collection, and Alertmanager Slack notifications.
- **Runtime secrets:** Dev-mode HashiCorp Vault in `kind` with Kubernetes Auth (`TokenReview`, bound ServiceAccount, namespace, and audience `vault`).

## Key security controls

- **Fail-closed scanning:** `build-scan` runs with zero AWS credentials and exits non-zero on `CRITICAL`/`HIGH` vulnerabilities before `publish` can run.
- **No static cloud keys:** AWS authentication uses GitHub Actions OIDC with exact `StringEquals` matching on `aud` and `sub`.
- **Immutable references:** ECR repository tags are `IMMUTABLE` and tagged by full commit SHA; signatures and SBOMs bind to the exact `@sha256:` digest.
- **Keyless signing:** Cosign signs with short-lived GitHub OIDC certificates (no long-lived signing key in repo or CI secrets).
- **Pinned actions:** Workflow actions are referenced by verified 40-character commit SHAs, not mutable tags.

## Scope & honest limitations

- **CI-to-cluster boundary:** The pipeline builds, scans, signs, and pushes ECR digests. The local `kind` manifests do not yet pull those signed ECR digests via Argo CD — GitOps deployment and admission-time Cosign verification are planned for the January phase.
- **Non-atomic signing:** Image push and Cosign signing are separate steps; an image can exist in ECR unsigned until admission control rejects it.
- **Local Vault dev mode:** In-memory storage, no TLS, and no audit device. Intended only for demonstrating Kubernetes Auth without static tokens.
- **Not production-deployed:** Single PostgreSQL replica per namespace, no tested backup/restore, and NetworkPolicy enforcement unverified.
- **Verification history:** `december-2026-final` preserves the Day 27 snapshot honestly (`NOT READY` due to mid-run Vault restart and minor script defects). PR #56/#57 record the repaired r2 verification (`G01–G08`, `G11`, `G12`, `G14`, `G15` passing live; `G09.1` closed upstream; `G13.2` screenshot-diff against frozen `e9c9558` pack).

## Repository layout

- `.github/workflows/` — DevSecOps CI workflow and verification checks
- `docs/december-2026/` — Architecture docs, exit-gate reports, evidence pack, and write-up
- `manifests/` & Helm chart — Kubernetes application, Ingress, HPA, and observability configs
- `secrets/` — Local Vault lab documentation and setup
- `scripts/` — Verification, pin checking, SBOM, and exit-gate helpers

## Roadmap (January)

1. Minimal Terraform module (`infra/aws-ci/`) matching/importing the existing GitHub OIDC provider, IAM role, and immutable ECR repository.
2. Argo CD reconciliation deploying signed ECR `@sha256:` digests.
3. Short-lived ECR pull credentials and admission-time Cosign signature verification.
4. `pytest` application tests, static analysis (`bandit`/CodeQL), and Dependabot for action SHAs and base images.

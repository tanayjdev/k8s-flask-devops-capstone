# Security Policy

## Scope

This repository is a local learning and engineering demonstration lab — **not a production-deployed system**.

- No live customer data or production infrastructure is managed by this repository.
- Local HashiCorp Vault runs in dev mode (in-memory, no TLS) solely to demonstrate Kubernetes Auth without static tokens.
- GitHub Actions uses AWS OIDC with exact `sub`/`aud` matching; no static cloud access keys or long-lived Cosign signing keys are stored in this repository.

## Reporting a Vulnerability

If you discover a potential security issue or accidentally exposed identifier (such as an account ID, token, or credential-shaped string):

- **Do not** open a public issue containing sensitive values.
- Use **GitHub Private Vulnerability Reporting** (Security tab -> Report a vulnerability) if enabled, or contact the maintainer privately via LinkedIn (`in/tanayjdev`).

## Supported Versions

Only the latest state of `main` receives updates. Historical tags such as `december-2026-final` are preserved as immutable snapshots.

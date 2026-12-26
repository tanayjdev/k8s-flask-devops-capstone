# December 2026 Evidence Index

Every PASS in exit-gate.md must point to a row here. Evidence is sanitized: no account IDs, tokens, or secret values.

| ID | Day | Artifact | Path | Sanitized | Status |
|----|-----|----------|------|-----------|--------|
| E01 | 1  | Baseline report + execution log | docs/december-2026/execution-log.md | yes | CAPTURED |
| E02 | 2  | CI design | docs/december-2026/ci-design.md | n/a | CAPTURED |
| E03 | 3  | OSS week 1 notes | docs/december-2026/oss-week-1.md | n/a | CAPTURED |
| E04 | 4  | Action pins | docs/december-2026/action-pins.md | n/a | CAPTURED |
| E05 | 6  | IAM trust policy (sanitized) | docs/december-2026/iam-oidc-trust.md | yes | CAPTURED |
| E06 | 8  | OIDC failure test (sub mismatch, diagnosis, recovery) | docs/december-2026/oidc-failure-test.md | yes | CAPTURED |
| E07 | 10 | Trivy fail-closed / no-push test (runs V and C, ECR digest diff) | docs/december-2026/trivy-no-push-test.md | yes | CAPTURED |
| E08 | 11 | Vault lab setup (kind topology, dev-mode Vault, pinned versions) | secrets/vault-setup.md | yes | CAPTURED |
| E09 | 14 | Vault runtime validation (unauthorized access, invalid secrets, Vault outage) | docs/december-2026/vault-runtime-validation.md | yes | CAPTURED |
| E10 | 15 | Good-first-issue shortlist (vetted, linked, open at shortlisting) | docs/december-2026/good-first-issue-shortlist.md | n/a | CAPTURED |
| E11 | 17 | Must validation checklist (O, V, H re-runs, ECR review, gates, stretch readiness) | docs/december-2026/must-validation-checklist.md | yes | CAPTURED |
| E12 | 18 | SBOM (SPDX JSON, bound to the scanned image) and generation notes | docs/december-2026/sbom-generation.md, docs/december-2026/sbom/ | yes | CAPTURED |
| E13 | 20 | Cosign verification (exact digest, workflow identity constraints, negative matrix) | docs/december-2026/cosign-verification.md | yes | CAPTURED |
| E14 | 23 | End-to-end regression (clean run, step matrix, order, secret review, cross-reference, fresh clone) | docs/december-2026/end-to-end-regression.md, docs/december-2026/regression-evidence/ | yes | CAPTURED |
| E15 | 24 | Sanitized evidence pack (manifest, verifier, redaction record, screenshots) | docs/december-2026/evidence-pack/ | yes | CAPTURED |
| E16 | 3  | Workflow skeleton | .github/workflows/devsecops-ci.yml | n/a | CAPTURED |
| E17 | 4  | Pin resolver and checker scripts | scripts/resolve-action-pin.sh, scripts/check-action-pins.sh | n/a | CAPTURED |
| E18 | 5  | Build-and-scan stage, Dockerfile base guard, local Trivy runner | .github/workflows/devsecops-ci.yml, scripts/check-dockerfile-base.sh, scripts/trivy-local.sh | n/a | CAPTURED |
| E19 | 5  | Local Trivy gate test (vulnerable image exits non-zero) | docs/december-2026/trivy-local-test.md | yes | CAPTURED |
| E20 | 6  | Sanitized IAM JSON and live-role verifier | docs/december-2026/iam/, scripts/verify-oidc-trust.sh | yes | CAPTURED |
| E21 | 7  | First gated ECR push (sha tag, OIDC, immutable repo) | docs/december-2026/ecr-push-evidence.md | yes | CAPTURED |
| E22 | 8  | Guarded trust helper | scripts/oidc-set-trust-sub.sh | n/a | CAPTURED |
| E23 | 9  | Workflow audit script | scripts/audit-workflows.py | n/a | CAPTURED |
| E24 | 9  | OSS week 2 notes and CI hardening review | docs/december-2026/oss-week-2.md, docs/december-2026/ci-hardening-review.md | yes | CAPTURED |
| E25 | 11 | Lab manifests and Vault lab verifier | secrets/kind-vault-lab.yaml, secrets/vault-values-dev.yaml, scripts/verify-vault-lab.sh | yes | CAPTURED |
| E26 | 12 | Vault Kubernetes Auth config, policy, role and verifier | secrets/kubernetes-auth.md, secrets/vault/, secrets/k8s/, scripts/vault-k8s-auth-setup.sh, scripts/verify-vault-k8s-auth.sh | yes | CAPTURED |
| E27 | 13 | Flask Vault runtime integration, lab Deployment, runtime verifier, README draft | secrets/README.md, secrets/k8s/flask-deployment.yaml, scripts/verify-vault-runtime.sh, tests/test_vault_secrets.py | yes | CAPTURED |
| E28 | 14 | Validation script and client hardening | scripts/vault-validation-tests.sh, ./vault_secrets.py, tests/test_vault_secrets.py | yes | CAPTURED |
| E29 | 15 | OSS week 3 notes | docs/december-2026/oss-week-3.md | n/a | CAPTURED |
| E30 | 15 | Issue vetting script | scripts/vet-issue.sh | n/a | CAPTURED |
| E31 | 16 | Integration test record (CI leg, Vault leg, bridge, hygiene scan) | docs/december-2026/integration-test-record.md | yes | CAPTURED |
| E32 | 16 | Independent-leg runner with tripwires | scripts/integration-legs.sh | n/a | CAPTURED |
| E33 | 17 | ECR review, vulnerable-image runner and must-gate scripts | scripts/review-ecr.py, scripts/run-vuln-negative-test.sh, scripts/must-validation.sh | n/a | CAPTURED |
| E34 | 18 | SBOM tooling: generator, checker, image-pin resolver, tool-pin guard | scripts/sbom-generate.sh, scripts/sbom-check.sh, scripts/resolve-image-pin.sh, scripts/check-tool-pins.sh, docs/december-2026/tool-pins.md | n/a | CAPTURED |
| E35 | 19 | Cosign signing stage tooling: stage checker, key-absence checker, signing-permission verifier | scripts/check-signing-stage.py, scripts/check-no-signing-keys.sh, scripts/verify-ecr-signing-permissions.sh, docs/december-2026/iam/ | n/a | CAPTURED |
| E36 | 19 | Cosign signing stage notes (design, identity, run evidence, smoke verification, limits) | docs/december-2026/cosign-signing-stage.md | yes | CAPTURED |
| E37 | 20 | Digest-only verifier and pinned Cosign installer | scripts/verify-cosign-digest.sh, scripts/install-cosign-local.sh | n/a | CAPTURED |
| E38 | 21 | OSS session 4 notes, four-session summary, shortlist decision, research scripts | docs/december-2026/oss-week-4.md, docs/december-2026/oss-notes-summary.md, scripts/issue-activity.sh, scripts/contrib-changes.sh, scripts/oss-sandbox-run.sh, scripts/oss-summary.sh, scripts/check-oss-notes.sh | n/a | CAPTURED |
| E39 | 22 | Integrated stretch CI (SBOM, signing, in-CI verification, evidence record) | .github/workflows/devsecops-ci.yml, docs/december-2026/ci-stretch-integration.md, docs/december-2026/release-evidence/ | yes | CAPTURED |
| E40 | 22 | Stretch integration tooling: evidence script and tests, step rehearsal, order proof, ECR-actions measurement, static checker | scripts/release-evidence.sh, scripts/test-release-evidence.sh, scripts/run-step.py, scripts/ci-order-proof.sh, scripts/ecr-actions-used.sh, scripts/check-signing-stage.py | n/a | CAPTURED |
| E41 | 23 | Regression tooling: step matrix, secret scanner and self-test, cross-reference, fresh-clone check | scripts/e2e-step-matrix.py, scripts/scan-for-secrets.sh, scripts/test-scan-for-secrets.sh, scripts/e2e-xref.py, scripts/e2e-fresh-clone.sh | n/a | CAPTURED |
| E42 | 24 | Evidence-pack tooling and build record | scripts/packlib.py, scripts/verify-pack.py, scripts/build-evidence-pack.py, scripts/test-evidence-pack.py, scripts/evidence-pack.map, docs/december-2026/evidence-pack-build.md | yes | CAPTURED |
| E43 | 25 | Final Vault lab guide and final CI architecture (generated tables, checked against code and pins) | secrets/README.md, docs/december-2026/ci-architecture.md, docs/december-2026/ci-design.md | yes | CAPTURED |
| E44 | 25 | Lab reproduction from a fresh clone (empty environment) and the lab scripts | docs/december-2026/lab-reproduction.md, scripts/lab-up.sh, scripts/lab-down.sh, scripts/check-docs.py, scripts/gen-ci-architecture.py | yes | CAPTURED |
| E45 | 26 | Dev.to article and LinkedIn post (sources, rendered text, claim ledger, publication record) | docs/december-2026/writeup/ | yes | CAPTURED |
| E46 | 26 | Write-up checker (claim ledger, forbidden phrases, links, self-test) | scripts/check-writeup.py | n/a | CAPTURED |
| E47 | 27 | Exit-gate tooling and January handoff register | scripts/exit-gate.py, scripts/recheck-pins.sh, scripts/ecr-inventory.sh, scripts/verify-exit-tag.sh, docs/december-2026/january-handoff.tsv | yes | CAPTURED |
| E48 | 27 | December exit gate: final report, generated summary, results, handoff register and notes | docs/december-2026/december-exit-gate.md, docs/december-2026/exit-gate.md, docs/december-2026/exit-gate-results.json | yes | CAPTURED |

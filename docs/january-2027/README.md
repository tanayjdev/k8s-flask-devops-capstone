# January 2027 — Kubernetes Capstone Execution & Evidence

Frozen v2.0 scope: verify exact Helm fidelity, adopt the existing development environment (`flask-dev`) into Argo CD without recreating anything, prove GitOps rollback, close the month with a verifiable profile. Nothing here adds a technology, project or feature — see [`scope-decision-record.md`](scope-decision-record.md) for what is deferred and why.

Status on Day 1 (2026-12-30): **baseline and plan only — nothing has been executed against the cluster yet.** Every file below is listed with its planned day; the Status column is updated as work lands. December evidence under [`docs/december-2026/`](../december-2026/) is frozen and never edited.

## Plan and Day 1 records

| File | Purpose | Status |
| --- | --- | --- |
| [`execution-plan.md`](execution-plan.md) | Frozen v2.0 day-by-day plan (26 execution days, 12 CKA sessions, 19 test cases, gates G0–G5) | Committed Day 1 |
| [`scope-decision-record.md`](scope-decision-record.md) | Plan of record; dispositions for the README January roadmap and `january-handoff.tsv` P01–P09, X01–X12 | Committed Day 1 |
| [`baseline/january-baseline.md`](baseline/january-baseline.md) | January baseline: §1 repository and Git state (Day 1); §2–9 cluster, release, inventory, storage, health, Secret references, headroom (Day 2) | §1 complete — §2–9 pending Day 2 |
| [`commit-evidence-register.md`](commit-evidence-register.md) | Commit-to-evidence register: every merge → PR, commit, files, gate, tests, evidence, result | Live — updated at every merge |

## Phase 2–4 evidence files (planned, not started)

Paths are named by the plan; the Status column changes when the file is written. Until then each is **NOT STARTED**.

| File | Purpose | Planned day | Status |
| --- | --- | --- | --- |
| `environment-compatibility-matrix.md` | MUST 3 compatibility matrix (Kubernetes, kind, Helm, Argo CD, tracking method, context, namespace, release) | D3–D7, updated D9 | NOT STARTED |
| `helm-fidelity/helm-fidelity-report.md` | MUST 2 fidelity: identity, values, render reproducibility, `kubectl diff` classification, verdict | D4–D7 | NOT STARTED |
| `helm-fidelity/ownership-analysis.md` | Field managers, Helm metadata, tracking-method prediction | D6 | NOT STARTED |
| `argocd/pin-record.md` | Pinned Argo CD version, source URL, `install.yaml` SHA-256 | D6, updated D9 | NOT STARTED |
| `argocd/installation-plan.md` | Pre-install preparation and rollback scope | D8 | NOT STARTED |
| `argocd/installation-evidence.md` | Installation output, version, CRD/API, tracking method | D9 | NOT STARTED |
| `argocd/adoption-decision-record.md` | Step 5: Option A / Option B / BLOCKED with all nine required items | D10 | NOT STARTED |
| `gitops/argocd/flask-dev-application.yaml` (repo path `gitops/argocd/`) | Argo CD Application manifest, manual sync, safety settings off | D11 | NOT STARTED |
| `argocd/pre-sync-review.md` | Step 7: `argocd app diff` classification, STOP checklist, pre-sync sign-off | D11–D12 | NOT STARTED |
| `argocd/sync-evidence.md` | Step 8: sync result, UID before/after table, residual diff | D12 | NOT STARTED |
| `verification/post-adoption-verification.md` (+ topic files) | Step 9 and REG checks: identities, tracking, health, endpoints, DB, PVC, ingress, HPA, Secrets | D13 | NOT STARTED |
| `gitops/verification.md` | MUST 5 GitOps configuration and steady-state verification | D15 | NOT STARTED |
| `gitops/rollback-procedure.md` | MUST 6 nine-point rollback procedure and recovery boundary | D15 | NOT STARTED |
| `gitops/git-change-record.md` | Change ticket `JAN-GITOPS-CHG-01` (HPA `maxReplicas` 3→4 and revert) | D15–D17 | NOT STARTED |
| `gitops/rollback-verification.md` | REC-01–05 post-revert evidence | D17 | NOT STARTED |
| `testing/test-matrix.md` | 19 test cases (POS/NEG/REG/REC) | D8 | NOT STARTED |
| `testing/test-results.md` | Per-test records with actual results and evidence | D13, D17–D19 | NOT STARTED |
| `gate-g1-decision.md` / `gate-g2-decision.md` / `gate-g3-decision.md` | Formal gate decisions with evidence pointers | D7 / D14 / D20 | NOT STARTED |
| `known-limitations.md` | Limitations and recovery boundaries summary | D19 | NOT STARTED |
| `profile/resume-validation.md` | Resume validation checklist and claim→evidence map (no PII) | D21–D22 | NOT STARTED |
| `profile/linkedin-update-record.md` | LinkedIn changes and claims ↔ evidence | D23 | NOT STARTED |
| `profile/github-update-record.md` | GitHub README/profile/pin changes with commit SHA | D24 | NOT STARTED |
| `final-acceptance-report.md` | MUST 10 final report, 34-row scorecard, deferred list; tag `january-2027-final` | D25–D26 | NOT STARTED |
| `SHA256SUMS` | Checksums over January evidence files | D26 | NOT STARTED |
| `evidence/` | Raw sanitized command outputs (`d02-*` … `d26-*`) | D2 onward | NOT STARTED |

## Rules for this directory

- **Sanitization:** no Secret values, admin passwords, tokens, kubeconfig content, private keys, e-mail addresses or account IDs. Secret evidence is names and keys only.
- **Commit-to-evidence:** every merge adds a row to [`commit-evidence-register.md`](commit-evidence-register.md); every evidence file says which commit it was captured at; stale evidence is marked stale and re-run, never edited.
- **Reviews:** every PR records "self-reviewed; independent human review unavailable" honestly until an independent reviewer exists — no approval is invented.
- **December is frozen:** `docs/december-2026/` is never modified by January work.

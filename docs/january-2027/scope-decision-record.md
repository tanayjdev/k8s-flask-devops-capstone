# January 2027 Scope Decision Record

| Field | Value |
| --- | --- |
| Status | ACTIVE — frozen scope for January 2027 |
| Date (UTC) | 2026-12-30 (Day 1) |
| Baseline commit | `bcdb13857a0bc0477cc89b380c888f91ba17251b` |
| Plan of record | [`execution-plan.md`](execution-plan.md) — the frozen v2.0 January 2027 scope |
| Applies to | January 2027 only; nothing in this record changes December 2026 evidence or scope |

## 1. Decision

The frozen v2.0 January scope is the only plan of record for January 2027. The month covers exactly:

1. **MUST 1** — January baseline (repository, cluster, Helm release, inventory, health, PVC, Secret references).
2. **MUST 2** — Exact Helm fidelity and reproducibility.
3. **MUST 3** — Environment compatibility matrix (before any Argo CD Application manifest design).
4. **MUST 4** — Deterministic Argo CD adoption procedure for the existing development environment (nine ordered steps, safety settings off).
5. **MUST 5** — GitOps verification, including one controlled safe Git change in the development environment.
6. **MUST 6** — Documented GitOps rollback and recovery with its recovery boundary.
7. **MUST 7** — Test matrix: Positive, Negative, Regression and Recovery cases (19 cases).
8. **MUST 8** — One-page Cloud/DevOps resume.
9. **MUST 9** — LinkedIn and GitHub profile updates from verified evidence.
10. **MUST 10** — January evidence package under `docs/january-2027/`.

Explicitly excluded from January (no additions): AIOps, LLM incident response, autonomous remediation, production Argo CD adoption, production Argo Rollouts, multi-cloud GitOps, new infrastructure projects, cluster redesign, new application architecture, service mesh, observability expansion, new cloud spending, rebuilding December work.

Stretch work is deferred, not implied: Argo Rollouts (Stretch 1), open-source contribution (Stretch 2) and production adoption research (Stretch 3) are not started in January — see section 6.

## 2. Why this record exists

The repository already contains January asks written in December that point away from the frozen scope — the root `README.md` "Roadmap (January)" and `docs/december-2026/january-handoff.tsv` (prerequisites P01–P09 and gaps X01–X12). Leaving them unrecorded would either (a) make January look like it ignored its own handoff, or (b) tempt an unplanned change that breaks Helm fidelity or expands scope. This record dispositions every one of them explicitly.

## 3. Root `README.md` "Roadmap (January)" dispositions

| Item | What it asks | Disposition for January 2027 | Reason |
| --- | --- | --- | --- |
| 1 | Minimal Terraform module (`infra/aws-ci/`) matching/importing the GitHub OIDC provider, IAM role, immutable ECR repository | **DEFERRED** to February or later | Outside frozen v2.0 (new IaC project, new cloud scope); no new cloud spending in January |
| 2 | Argo CD reconciliation deploying signed ECR `@sha256:` digests | **DEFERRED in part** | January adopts the existing development environment into Argo CD with the existing image reference unchanged (`tanayjain29/flask-devops-app:sha-a8f36ea`) to satisfy Helm fidelity; digest-based deployment would change the image reference and also depends on P03 (cluster pull access to ECR) |
| 3 | Short-lived ECR pull credentials and admission-time Cosign signature verification | **DEFERRED** | New components outside frozen v2.0 (and in the excluded list) |
| 4 | `pytest` application tests, static analysis (`bandit`/CodeQL), Dependabot for action SHAs and base images | **DEFERRED** | Outside frozen v2.0; no CI changes planned in January |

The README roadmap is corrected on Day 24 (`docs/january-2027/execution-plan.md`, Day 24) to state what January actually delivered and to keep the deferred items clearly marked as not started.

## 4. `docs/december-2026/january-handoff.tsv` prerequisite dispositions (P01–P09)

| ID | Disposition | January handling / reason |
| --- | --- | --- |
| P01 | **DEFERRED** | Deploy by digest would change the image reference the existing release uses; frozen v2.0 keeps the current image reference and proves fidelity instead of changing it (Days 4–5, 10–13) |
| P02 | **DEFERRED** | Admission-time Cosign verification requires a policy engine — a new component outside frozen v2.0 |
| P03 | **DEFERRED** | Short-lived ECR pull credentials for kind are outside frozen v2.0; no ECR image is pulled in January |
| P04 | **ADOPTED IN PART** | Argo CD is pinned to one exact release tag and its `install.yaml` SHA-256 is recorded in `argocd/pin-record.md` (Day 6), in the style of `docs/december-2026/tool-pins.md`; no new pin-checker script is written in January |
| P05 | **DEFERRED** | Depends on P01/P02; no ECR digest is referenced in January |
| P06 | **DEFERRED** | Vault stays a dev-mode lab; it is out of the January scope and is not part of the Argo CD managed set (consistent with keeping it outside GitOps) |
| P07 | **DEFERRED** | No pipeline run is planned in January; re-measure with `scripts/ecr-actions-used.sh` only after the first pipeline run (February or later) |
| P08 | **KEPT as a standing constraint** | Any change touching files covered by the existing validators keeps them in the definition of done (`helm-validation.yml`, `scripts/validate_helm_render.py`; docs checks where their environment applies) |
| P09 | **KEPT — verified no January impact** | `docs/december-2026/evidence-pack` sources are mapped in `scripts/evidence-pack.map`: 44 source entries, all under `docs/december-2026/**` and `secrets/**`. January writes only `docs/january-2027/**`, `gitops/**` and (Day 24) `README.md` — none are pack sources, so the frozen December pack is not invalidated. If a mapped source is ever touched, rebuild with `scripts/build-evidence-pack.py` and re-review; never edit the pack |

## 5. `docs/december-2026/january-handoff.tsv` gap dispositions (X01–X12)

| ID | Disposition | Reason / January handling |
| --- | --- | --- |
| X01 | DEFERRED | Admission control is out of scope; CI signing is unchanged in January |
| X02 | DEFERRED | SBOM attestation is out of scope |
| X03 | DEFERRED | Build provenance is out of scope |
| X04 | NO CHANGE | Vault remains a dev-mode lab outside the January scope; no Vault work in January |
| X05 | DEFERRED | Outage rehearsal is only relevant with an admission policy, which is out of scope |
| X06 | NO CHANGE | No reproducibility claim is made; January claims Helm render fidelity only |
| X07 | DEFERRED | ECR image handling is outside frozen v2.0 |
| X08 | KEPT | Human review stays in the evidence sanitization step for January evidence; pattern scans are run where available |
| X09 | DEFERRED | Open-source contribution (Stretch 2) is not started in January; the shortlisted December issue is closed upstream (G09.1) and must be re-vetted before any future action |
| X10 | NO CHANGE | Tool pin record is unchanged; no new tool release is evaluated in January |
| X11 | NO CHANGE | December post status is recorded as-is |
| X12 | OPEN — carried into January | Every January PR records "self-reviewed; independent human review unavailable" honestly; the final acceptance report repeats the limitation and asks for an independent reader |

## 6. Stretch disposition

- **Stretch 1 — Argo Rollouts:** DEFERRED. Gate G4 (Stretch authorization) requires every MUST gate PASS, including MUST 8–10, whose closure falls on Days 25–26; no January execution day remains after that. Eligibility is assessed once on Day 25 and recorded; implementation is February at the earliest if still desired.
- **Stretch 2 — Open-source contribution:** DEFERRED. The December shortlist is closed upstream; re-vetting belongs outside January.
- **Stretch 3 — Production adoption research:** DEFERRED. No production sync or modification in January; any future production adoption needs its own approval and safety plan.

## 7. Change control for this record

The scope is frozen. Any change to it requires a dated entry appended to this record with the reason and the gate it affects. No activity outside section 1 may be added to January without such an entry. December evidence under `docs/december-2026/` and the Vault lab under `secrets/` are not modified by January work.

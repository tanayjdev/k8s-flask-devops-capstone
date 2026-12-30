# January 2027 · Kubernetes Capstone Execution Plan

<p class="lede">Frozen v2.0 scope. Verify exact Helm fidelity, adopt the existing <code>flask-dev</code> environment into Argo CD without recreating anything, prove GitOps rollback, and close the month with a defensible profile. Nothing here adds a technology, project or feature. Where the prompt contradicts itself or contradicts the repository, the contradiction is written down rather than smoothed over.</p>

<p class="dmeta">Prepared 30 December 2026 for Tanay Jain · <code>tanayjdev/k8s-flask-devops-capstone</code> · <code>main</code> at <code>bcdb1385</code> · status: plan of record · frozen v2.0 scope · committed on Day 1</p>

<div class="counts">
  <span><b>26</b> execution days</span><span><b>5</b> strict rest days</span><span><b>12</b> CKA sessions</span><span><b>19</b> test cases</span><span><b>6</b> gates</span><span><b>~60 h</b> realistic total</span>
</div>

## Read this first

- **The month has 26 execution days, not 27.** Your calendar table labels Jan 31 as "Day 27", but your rest rule names Jan 31 as strict rest. Rest wins: Day 27 exists in this plan only as a rest row with no tasks.
- **The honest time budget is about 60 focused hours, not 25–31.** The frozen MUST list (baseline, compatibility matrix, 19 test cases, adoption, rollback, evidence package, resume, LinkedIn, GitHub, 12 CKA sessions) does not fit in 12–16 h + 4–6 h + CKA; the realistic split is ~44 h engineering and evidence, ~7 h profile, ~9 h CKA — 2.3 h average per execution day, peak days at 3.0 h. That fits inside your 2.5–3 h daily ceiling; the "12–16 h" line is the number that has to be corrected, not the scope.
- **Your repository points the other way from the frozen scope in three places** — the README roadmap, `docs/december-2026/january-handoff.tsv` (P01–P09, X01–X12) and the December exit gate's January prerequisites all ask for a Terraform module, digest-based deployment, admission-time Cosign verification, ECR pull credentials and pytest. v2.0 excludes all of those. Day 1 records them as deferred with one-line reasons instead of silently ignoring them.
- **The sharpest technical risk is label and metadata ownership, not the sync command.** This chart itself writes `app.kubernetes.io/instance: {{ .Release.Name }}` and `app.kubernetes.io/managed-by: {{ .Release.Service }}` into every resource's labels (`templates/_helpers.tpl`). That collides with Argo CD's default label-based tracking (`app.kubernetes.io/instance: <Application name>`). If Application name equals release name (`flask-dev`), Argo CD may treat all nine objects as already tracked and adoption looks free — which is exactly when a silent label or annotation rewrite goes unnoticed. Days 6, 10 and 11 settle it from observed evidence; if no path is proven safe the decision record reads `BLOCKED — NO SAFE ADOPTION PATH VERIFIED`.
- **Argo CD is not installed anywhere yet.** No Argo CD file exists in the repository tree. Phase 2 therefore starts by installing a pinned release into the capstone kind cluster only — never into `vault-lab`, which December's lab record shows as a separate cluster. The install itself is not one of your listed tasks but MUST 3–5 cannot be met without it.
- **Argo Rollouts (Stretch 1) cannot legally start this month.** G4 requires every MUST gate to be PASS, and the last MUST items (resume, profiles, evidence package) close on Jan 29–30. Default: deferred, assessed once on Day 25, implemented in February at the earliest.
- **What I could verify and what I could not.** I read the public repository at `bcdb1385` on 30 December 2026 (branches, tag, commits, PRs #45–#59, chart templates, values, workflows, validation script, December exit-gate files, January handoff). I cannot reach your kind cluster or Windows host from here, so every cluster fact is a Day 1/2 command result and is marked as such — never invented.

## Verified starting state — 30 December 2026

Everything in this table was observed directly from GitHub at `main` = `bcdb1385`; nothing is carried over from memory or assumed from your prompt.

| Fact | Verified value | Source |
| --- | --- | --- |
| Default branch | `main` at `bcdb1385` (2026-12-27), only branch; 316 tracked files (`git ls-files`) | GitHub API |
| December tag | `december-2026-final` → `c6f68632` (PR #55 "docs: December exit gate (Day 27)"). Its parent `6a03333d` (PR #54, exit-gate tooling) is the commit the exit gate evaluated; your prompt's `6a033033` is a shortened typo of it | Tags + commits API, `exit-gate-results.json` |
| Commits after the tag | PR #56 `cb746df3`, PR #57 `e27e4034`, PR #58 `3ebffc11` (README rewrite), PR #59 `80785bb2` (LICENSE, SECURITY), then direct commit `bcdb1385` (LinkedIn post revision, no PR in #1–#59) | PRs + commits API |
| December result, frozen | Day 27 snapshot: 10 PASS, 1 PARTIAL, 4 BLOCKED; hygiene 6/8. r2 (PR #56/#57): 12/15 gates, 7/8 hygiene; G09.1 still fails because the upstream issue closed (real drift, left failing on purpose); G13.2 differs from the frozen `e9c9558` pack | `docs/december-2026/exit-gate.md`, `exit-gate-notes-r2.md` |
| Chart | `flask/flask-devops-app` → name `flask-devops-app`, version `0.4.0`, appVersion `sha-a8f36ea`, `apiVersion: v2` | `helm/flask-devops-app/Chart.yaml` |
| Dev values | `replicaCount: 1`; Flask requests 25m/32Mi, limits 75m/64Mi; PVC 500Mi, ReadWriteOnce, `storageClassName: standard`, `volumeMode: Filesystem`; ingress host `dev.flask.k8s-capstone.local`, class `traefik`; HPA enabled 1–3 at 70% CPU; image `tanayjain29/flask-devops-app:sha-a8f36ea` | `helm/flask-devops-app/values-dev.yaml`, `values.yaml` |
| Rendered inventory (dev) | 9 objects: ServiceAccount `flask-app-sa`, ConfigMap `flask-app-config`, PVC `postgres-pvc`, Service `flask-app-svc` + `postgres-svc`, Deployment `flask-app` + `postgres`, Ingress `flask-app-ingress`, HPA `flask-app-hpa`. No Secret template — the validator asserts runtime Secrets stay external | `templates/*`, `scripts/validate_helm_render.py` |
| External Secret references | `flask-app-secret` (keys `DB_USER`, `DB_PASSWORD`), `postgres-secret` (key `POSTGRES_PASSWORD`), `flask-tls-cert` (Ingress TLS). Names only; no values exist in the repository | `templates/deployment.yaml`, `postgres-deployment.yaml`, `ingress.yaml` |
| Label scheme | Selectors are the stable `app: flask-app` (and `app: postgres`). Common labels bake in `app.kubernetes.io/instance: {{ .Release.Name }}`, `app.kubernetes.io/managed-by: {{ .Release.Service }}`, `helm.sh/chart: flask-devops-app-0.4.0` | `templates/_helpers.tpl` |
| CI rendering | `helm-validation.yml` pins Helm `v4.3.0` and Python 3.12, renders `helm template flask-dev … --namespace dev -f values-dev.yaml` and prod, runs `validate_helm_render.py`, then `diff -u` against `docs/helm/rendered/dev.yaml` and `prod.yaml` — so any chart or values change must regenerate the committed snapshot or CI fails | `.github/workflows/helm-validation.yml` |
| Committed dev render | `docs/helm/rendered/dev.yaml` shows release name `flask-dev`, chart 0.4.0. This is a render snapshot, not proof of installed release state | `docs/helm/rendered/dev.yaml` |
| Lab tool versions on record | December reproduction (Linux): docker 28.5.1-1, kind v0.33.0, helm v4.3.0. Windows host versions are unverified until Day 2 | `docs/december-2026/lab-reproduction.md` |
| Argo CD | No Argo CD file, directory or reference anywhere in the tree; cluster state unknown until Day 2. Nothing in the repo has ever been tracked by it | repository tree scan |
| Repo conventions | `docs/<month>-<year>/` evidence layout, `SHA256SUMS` + `PACK.json` + `SANITIZATION.md`, `scripts/check-docs.py`, `scripts/check-tool-pins.sh`, `scripts/validate_helm_render.py`; docs-only commits use `[skip ci]` | repository files |
| January docs December already wrote | `docs/december-2026/january-handoff.tsv` lists prerequisites P01–P09 and gaps X01–X12; README "Roadmap (January)" lists a Terraform module, Argo CD digest deployment, ECR pull credentials with admission verification, and pytest — all outside frozen v2.0 | README, handoff TSV |
| GitHub profile (for Phase 4) | Name Tanay Jain, location Jaipur, 8 public repos, blog `https://www.foliov.com/u/tanayjain`. Resume projects map to `k8s-flask-devops-capstone`, `terraform-lab`, `flask-docker-app`. LinkedIn URL is not on the GitHub profile — needed from you on Day 21 | GitHub API |

## Contradictions, corrections and stop signs

**C1 — Jan 31 is both Day 27 and a strict rest day.**
What is wrong: the calendar table assigns Day 27 to Jan 31; the rest rule names Jan 31. Why it matters: quietly dropping the row breaks the day numbering you will reference all month; quietly filling it breaks the rest rule. Correction: Jan 31 stays strict rest; this plan lists "Day 27 — rest" with no tasks and uses Days 1–26 for work. Verified: 1 Jan 2027 is a Friday; Sundays are the 3rd, 10th, 17th, 24th and 31st.

**C2 — The time constraints contradict each other.**
What is wrong: 26 days at the stated 2.5–3 h ceiling is 65–78 h of capacity, while the stated targets add to 25–31 h (12–16 h capstone + 4–6 h profile + ~9 h CKA). Why it matters: one of the two numbers is fiction, and a plan built on fiction gets abandoned in week two. Correction: keep the 2.5–3 h daily ceiling, plan to ~60 h total (44 h engineering/evidence, 7 h profile, 9 h CKA; 2.3 h average, peak 3.0 h), and delete the 12–16 h line from the plan of record. If a week is lost, cut what remains of Stretch (already zero) — never a gate. Verified: per-day estimates summed in this document.

**C3 — The repository's own January roadmap asks for a different January.**
What is wrong: README roadmap items 1–4 and `january-handoff.tsv` P01–P03, P05–P07 plus gaps X01–X12 request a Terraform module, digest-based deployment of ECR images, admission-time Cosign verification, short-lived ECR pull credentials and pytest. v2.0 freezes January to Helm fidelity and safe Argo CD adoption of the existing deployment with unchanged image reference and excludes new features and technologies. Why it matters: leaving the gap unrecorded means a future reader (or recruiter) sees a repo that ignored its own handoff; closing it on the fly would break Helm fidelity (image reference must not change) and blow scope. Correction: Day 1 writes `docs/january-2027/scope-decision-record.md` — P01, P02, P03, P05, P06, P07, X01–X07, X09, X10, X12 deferred to February with a one-line reason each; P04 adopted in part (Argo CD install manifest pinned to an exact release and sha256 recorded, in the style of `docs/december-2026/tool-pins.md`); P08 kept (existing validators stay in the definition of done); P09 kept in spirit (December evidence is not edited; `scripts/build-evidence-pack.py` reads December sources, so confirm on Day 1 whether any January file touches them). README roadmap corrected on Day 24 to state the actual January scope and results. Verified: README and handoff TSV at `bcdb1385`.

**C4 — Stretch 1 has no legal window in January.**
What is wrong: G4 requires every MUST gate PASS, including MUST 8–10 (resume, LinkedIn/GitHub, evidence package and acceptance report), which close on Jan 29–30. The earliest G4 is the end of Day 25; Day 26 is the audit; Jan 30–31 are closure and rest. Why it matters: pretending there is room for Argo Rollouts means rushing MUST items or waiving G4. Correction: default is deferred. Day 25 records the G4 review and its outcome; if every MUST gate is PASS, the note says "eligible, not implemented — February", nothing more. Stretch 2 (OSS) is also deferred: the shortlisted December issue is closed upstream (G09.1), and any new issue needs re-vetting that does not belong in this month. Stretch 3 stays a research note only. Verified: gate map below.

**C5 — Helm and Argo CD will collide on the `instance` label; `Prune=false` alone does not make adoption safe.**
What is wrong: `_helpers.tpl` bakes `app.kubernetes.io/instance: {{ .Release.Name }}` and `app.kubernetes.io/managed-by: {{ .Release.Service }}` into all nine resources. Argo CD's default tracking uses the same `app.kubernetes.io/instance` label. Separately, Helm injects `meta.helm.sh/release-name` and `meta.helm.sh/release-namespace` annotations at install time; those are not in a `helm template` render, so Argo CD's diff will show them as live-only metadata to remove unless you say otherwise — and removing them cuts the Helm release off from its own objects. Why it matters: a first sync that "succeeds" can still rewrite identity labels or strip ownership annotations; the app stays up while the release model quietly breaks for the next `helm upgrade`. Correction: Day 6 records the field ownership and what each tracking method does to these labels; Day 10 writes the coexist/adopt decision (Option A safe coexistence, Option B controlled adoption, or `BLOCKED — NO SAFE ADOPTION PATH VERIFIED`); Day 11 runs `argocd app diff` and classifies every line against Day 6's prediction before anything is synced. If the diff contains an unexpected label or annotation rewrite, the pre-sync gate stops. Verified: `templates/_helpers.tpl` and the other templates.

**C6 — Secrets are external by design and must stay untouched.**
What is wrong (as a risk, not an error): the chart has no Secret template and `validate_helm_render.py` fails if one appears; three external references exist (`flask-app-secret`: `DB_USER`, `DB_PASSWORD`; `postgres-secret`: `POSTGRES_PASSWORD`; `flask-tls-cert` for TLS). Why it matters: if Argo ever manages a Secret, plaintext lands in Git or a sync overwrites live data; a broken reference takes Flask or PostgreSQL down on the next restart. Correction: evidence records names and keys only (`kubectl get secret -n dev` names; go-template over `.data` keys, never `-o yaml`); renders and live manifests are checked for Secret documents and changed references; any diff touching a secret reference is a STOP. Verified: templates and validator.

**C7 — Two clusters, one machine; the prompt's baseline has the wrong SHA.**
What is wrong: the prompt ties `6a033033` and tag `december-2026-final` together, but the tag sits on `c6f68632` (its parent `6a03333d` is the evaluated commit); the prompt's component list also omits the monitoring stack and the separate `vault-lab` kind cluster recorded in `lab-reproduction.md`. Why it matters: traceability claims fail on the wrong SHA, and "the cluster" is ambiguous — installing Argo CD into `vault-lab` or acting on a `prod` context is a real hazard. Correction: the baseline quotes full SHAs from the API; Day 2 lists `kind get clusters`, identifies and records the exact kubeconfig context that hosts the dev release, and states in writing that `vault-lab` is out of scope. Verified: GitHub API and `docs/december-2026/lab-reproduction.md`.

**C8 — "Argo CD version if present" means Phase 2 must install it first.**
What is wrong: MUST 3 allows "absence documented", but MUST 4–9 assume Argo CD exists, and nothing in the repository or December evidence says it was ever installed. Why it matters: skipping the install blocks the month; installing from a floating `stable` URL makes the run unreproducible and unpinnable. Correction: Day 9 installs a pinned Argo CD release manifest (exact version tag, `sha256` recorded) into namespace `argocd` in the capstone kind cluster only. Argo CD renders Helm charts with its own bundled Helm library, which is not the repo's Helm `v4.3.0`; parity is a compatibility-matrix row and is proven by test POS-02 (diff `argocd app manifests` against `helm template`), not assumed. Verified: repository tree and `helm-validation.yml`.

**C9 — Resume inputs are not all derivable from the repository.**
What is wrong: you asked for working GitHub, LinkedIn and Portfolio links plus three projects. Verified: GitHub `tanayjdev`, the three project repositories, and portfolio `https://www.foliov.com/u/tanayjain` (from your GitHub profile — confirm it loads on Day 21). Not derivable: your LinkedIn URL, education and graduation details, target role and locations, and how you want CKA status worded. Why it matters: inventing any of these fails ATS parsing and interview defence. Correction: Day 21 opens by asking you for those items in one message; every other line comes from evidence. Numbers allowed on the resume are evidence counts (for example: 15-gate exit state, 19-case test matrix, 9-resource dev stack) stated as facts — never invented percentages, user counts or cost savings.

## Gates, adoption order and standing rules

| Gate | Closes | Required evidence | If not PASS |
| --- | --- | --- | --- |
| **G0** January baseline | Day 2 | Repository state, Git state, project structure inspected, December evidence preserved untouched, cluster access status documented (or `BLOCKED`) | Baseline work does not proceed to design; Day 3 starts with the documented blocker |
| **G1** Phase 1 completion | Day 7, buffer Day 8 | January baseline report, Helm fidelity report, release identity, render comparison, resource inventory, health baseline, compatibility matrix (all 7 conditions) | Phase 2 and Application manifest design are blocked; Days 9 onward run the fallback rule |
| **G2** Phase 2 adoption | Day 14 | Compatibility matrix PASS, deterministic decision, documented coexist/adopt strategy, pre-sync approval, safe manual sync result, tracking verification, post-adoption inventory, Flask + PostgreSQL health, PVC and Secret reference verification | Phase 3 blocked until any destructive or unexplained difference is resolved |
| **G3** Phase 3 GitOps and recovery | Day 20 | Controlled GitOps change, manual sync evidence, configuration revert, recovery verification, PVC preservation, DB/app integrity, complete 19-case test matrix | Phase 4 cannot present final acceptance |
| **G4** Stretch authorization | Day 25 review | Every MUST gate PASS (strictly, no partials) | Stretch stays deferred; recorded, not hidden |
| **G5** January final acceptance | Day 26 | Final report distinguishing verified / partially verified / blocked / deferred / not started | Month is not marked complete by calendar |

**The nine-step adoption order — do not reorder.**

| Step | What | Day(s) | Stop if |
| --- | --- | --- | --- |
| 1 | Compatibility gate: versions, tracking method, cluster context, namespace, release recorded | 3–7, closed 7/8, re-confirmed 9–10 | Any required fact `NOT VERIFIED` |
| 2 | Dry-run Helm render with exact release identity (`flask-dev`, namespace `dev`, `values-dev.yaml`) | 4, repeated 10 | Render differs from committed snapshot or validator fails |
| 3 | Diff against live, API-normalised (`kubectl diff`, later `argocd app diff`) | 5, 10–11 | Any unexplained difference in name, selector, storage, image or immutable field |
| 4 | Field-ownership conflicts: Helm annotations/labels, managed fields, tracking behaviour | 6, 10–11 | Ownership rewrite cannot be predicted and bounded |
| 5 | Written decision: Option A coexistence, Option B controlled adoption, or `BLOCKED — NO SAFE ADOPTION PATH VERIFIED` | 10 (before any manifest exists) | Neither option proven safe from evidence |
| 6 | Application manifest with safety settings (manual sync; no automated block; `Prune=false`, `SelfHeal=false`, `Replace=false`, `Force=false`) | 11 | Manifest needs any setting outside this list |
| 7 | Pre-sync approval gate: full Argo diff reviewed, create/update/delete list confirmed, pre-sync snapshot captured | 11–12 | Any unexpected create, delete, replace, PVC action or Secret change |
| 8 | Controlled manual sync, capture exact result, verify live objects | 12 | Sync output shows anything not in the approved plan |
| 9 | Post-adoption verification: identities, tracking, health, endpoints, DB, PVC, ingress, HPA, Secrets | 13, gate 14 | Any regression versus the Day 2/12 baseline |

Draft shape of the sync settings only — the manifest itself is written on Day 11, after the decision record exists:

```yaml
spec:
  syncPolicy:
    # no automated: block — manual synchronization only
    syncOptions:
      - Prune=false
      - SelfHeal=false
      - Replace=false
      - Force=false
```

**Standing rules for every day.**

1. Safety > Evidence > Correctness > Reproducibility > Delivery > Feature count.
2. No cluster write before G1 PASS and the Day 10 decision record. No sync before the Day 11/12 pre-sync gate. No `helm upgrade` or `helm uninstall` on `flask-dev` after adoption except through the documented break-glass in the rollback procedure.
3. Development namespace only. `prod` namespace and the `vault-lab` cluster are never modified, synced or installed into.
4. No secret values in any file, terminal capture or evidence: names, keys and references only. No credentials, tokens, kubeconfigs, private keys or admin passwords committed.
5. Evidence is machine-readable command output first; screenshots only where a console adds something. Each evidence file names the commit it was captured at; if a later change invalidates it, mark it stale and re-run.
6. December evidence under `docs/december-2026/` is frozen: never rewritten. January evidence lives in `docs/january-2027/` only.
7. Every merge adds a row to the commit-to-evidence register (date, branch, PR, commit SHA, message, files, gate, test IDs, evidence paths, result, merge status).
8. Docs-only commits use `[skip ci]` as December did; any chart or values change runs Helm validation and must update `docs/helm/rendered/*.yaml`.
9. Independent human review is unavailable as of today; every PR records "self-reviewed, no independent reviewer" honestly. Do not write an approval that did not happen.
10. **Fallback rule** (from your prompt, stated once so every day can cite it): if a gate, compatibility check or prerequisite blocks the scheduled step, do not force it. Spend the day on root-cause diagnosis, inspection of the relevant configuration, documentation of the blocker, sanitized evidence capture, identifying the safest corrective action, updating statuses, and preparing the next safe step. Never bypass a gate, weaken a safety setting, use `--force`, delete or recreate a resource, or mark an unverified item PASS.
## Calendar, CKA cadence and time budget

<!--CALENDAR-->

Straight days: January 2027 begins on a Friday. The five Sundays (3, 10, 17, 24, 31) are strict rest days and carry no mandatory engineering, CKA, resume or profile work. Day numbers 1–26 follow your table for every date except Jan 31, which appears as Day 27 · rest only.

| Phase | Dates | Days | CKA sessions | Gate closed | Estimated time |
| --- | --- | --- | --- | --- | --- |
| 1 · Baseline, compatibility, Helm fidelity | Jan 1–9 | D1–D8 | 3 (Jan 4, 6, 8) | G1 (Day 7; buffer Day 8) | 15.5 h engineering + 2.25 h CKA = 17.75 h |
| 2 · Argo CD adoption | Jan 11–16 | D9–D14 | 3 (Jan 11, 13, 15) | G2 (Day 14) | 12.75 h engineering + 2.25 h CKA = 15.0 h |
| 3 · GitOps verification and rollback | Jan 18–23 | D15–D20 | 3 (Jan 18, 20, 22) | G3 (Day 20) | 12.25 h engineering + 2.25 h CKA = 14.5 h |
| 4 · Evidence, profile, acceptance | Jan 25–30 | D21–D26 | 3 (Jan 25, 27, 29) | G4 review (Day 25), G5 (Day 26) | 3.75 h engineering + 7.0 h profile + 2.25 h CKA = 13.0 h |
| **Total** | Jan 1–30 | **26 days** | **12** | G0–G5 | **60.25 h** (44.25 engineering/evidence, 7.0 profile, 9.0 CKA) |

This is the honest arithmetic behind C2: 2.3 h average per execution day, peak days at 3.0 h, lowest days 1.5 h. Your daily ceiling of 2.5–3 h is the right ceiling; the 12–16 h capstone line is not reachable with the frozen MUST list and is removed from the plan of record.

**CKA schedule — exactly the cadence you fixed (Mon / Wed / Fri, 30–45 min each).** No CKA on Jan 1, 2, 3, rest days, or any Sunday. Jan 1–3 is setup only and adds no quota.

| Session | Date | Day | Focus (30–45 min, practical, timed where noted) |
| --- | --- | --- | --- |
| S1 | Mon Jan 4 | D3 | Cluster architecture and control plane; imperative kubectl speed (`run`, `create`, `expose`, `api-resources`, context/namespace hygiene) |
| S2 | Wed Jan 6 | D5 | Workloads: Deployments, rolling update and rollback, ReplicaSets, static pods and DaemonSets overview |
| S3 | Fri Jan 8 | D7 | ConfigMaps and Secrets: env vs volume, projection, immutability (never write real values into notes) |
| S4 | Mon Jan 11 | D9 | Scheduling: requests/limits and QoS, taints/tolerations, nodeSelector, affinity, PriorityClass |
| S5 | Wed Jan 13 | D11 | Services and networking: ClusterIP/NodePort, EndpointSlices, Ingress, NetworkPolicy, CoreDNS |
| S6 | Fri Jan 15 | D13 | Storage: PV/PVC/StorageClass, access modes, reclaim policy, StatefulSet basics |
| S7 | Mon Jan 18 | D15 | Troubleshooting I: pod states, events, logs, probes, image pulls, CrashLoopBackOff |
| S8 | Wed Jan 20 | D17 | Troubleshooting II: Service/endpoints/DNS failures, node conditions, resource pressure |
| S9 | Fri Jan 22 | D19 | Cluster maintenance: drain/cordon, kubeadm upgrade flow, etcd backup and restore, certificate renewal |
| S10 | Mon Jan 25 | D21 | RBAC and ServiceAccounts, tokens, basic admission |
| S11 | Wed Jan 27 | D23 | Timed mixed lab: 6–8 short tasks in 30–40 minutes |
| S12 | Fri Jan 29 | D25 | Mini mock (short task set) and review of the error log kept since S1 |

Keep one CKA error log outside the repository (or in a private note) — the capstone repo stays focused on capstone evidence.

## Daily plan

**How to read a day.** Every execution day carries the ten fields you asked for. Commands and paths are at planning level: exact runnable commands are issued at `Start Day N` after the day's live inspection, because the repository and cluster state must be read first (for example, the live release name and namespace are confirmed on Day 2, not assumed from the CI render). Shell is labelled where it matters — `PowerShell` for your Windows host, `Bash` where redirection or line endings would break CI (PowerShell `>` writes UTF-16 and will make `diff -u` fail against committed UTF-8 snapshots), `kubectl exec` for container shells. No command output in this plan is invented; anything not yet run is marked pending.

**End-of-day status block** (copy into the day's evidence/log file — all six lines, even when empty):

```text
Completed: …
Pending: …
Blocked: …
Evidence captured: <paths>
Commit / PR: <SHA | PR # | none>
Next-day dependency: <what Day N+1 needs from today>
```

**If a gate blocks the day**, use the fallback rule from the standing rules: diagnose, inspect, document the blocker, capture sanitized evidence, name the safest corrective action, update the gate/test status, prepare the next safe step. A blocked task stays visibly blocked; it never becomes a PASS.

<!--DAYINDEX-->

## Phase 1 — Baseline, compatibility and Helm fidelity (Jan 1–9)

### Day 1 — Fri 1 Jan — Baseline: repository state, scope decisions, evidence skeleton {#day-1}

<p class="dm">Phase 1 · G0 opens · 1.5 h · CKA none · Branch <code>docs/jan-2027-plan</code></p>

**1 · Primary objective.** Freeze a verifiable January baseline for the repository and its history, record the scope decisions that keep v2.0 frozen, and create the evidence skeleton. No cluster access, no chart or values change.

**2 · Technical tasks.**

1. Confirm the local clone is clean and on `origin/main`; record `git rev-parse HEAD`, `git status --porcelain`, the commit `git rev-list -n1 december-2026-final` resolves to, and the last ten commits. Compare against the verified table above; record any difference instead of overwriting.
2. Confirm PRs #55–#59 are merged and record the December result as frozen history (do not re-run or edit December files).
3. Write `docs/january-2027/scope-decision-record.md`: v2.0 is the plan of record; one-line disposition and reason for README roadmap items 1–4 and for `january-handoff.tsv` P01–P09, X01–X12; P04 partially adopted; confirm whether `scripts/build-evidence-pack.py` reads any file January will edit.
4. Create the `docs/january-2027/` skeleton from the layout section: `README.md` index (files marked planned), `commit-evidence-register.md` with its header row.
5. Commit on `docs/jan-2027-plan` with message `docs: add January 2027 execution plan and scope decision record [skip ci]` (commit this plan as `docs/january-2027/execution-plan.md` if you want it beside the evidence; otherwise keep it out of the repo and say so in the README index), open PR, self-review the diff, merge, and record PR number and merge SHA in the register.
6. Prove December is untouched: `git diff --name-only <baseline>..HEAD -- docs/december-2026/` is empty.

**3 · Repository files and paths.** Read: `README.md`, `docs/december-2026/january-handoff.tsv`, `docs/december-2026/exit-gate.md`, `docs/december-2026/exit-gate-notes-r2.md`, `docs/december-2026/exit-gate-results.json`, `docs/december-2026/evidence-pack/`. Write: `docs/january-2027/README.md`, `docs/january-2027/scope-decision-record.md`, `docs/january-2027/commit-evidence-register.md`, (optional) `docs/january-2027/execution-plan.md`. New paths follow the existing `docs/<month>-<year>/` convention; confirm on this day that the directory name reads cleanly beside `docs/december-2026/`.

**4 · Commands and tools.** `PowerShell`: `git status`, `git rev-parse HEAD`, `git log --oneline -10`, `git rev-list -n1 december-2026-final`, `git checkout -b`, `git commit`, `git push`, `gh pr list`, `gh pr view`, `gh pr create`. If `gh` is unavailable, use the GitHub web UI and record the same fields.

**5 · Expected deliverables.** Scope decision record with every README roadmap item and handoff row dispositioned; evidence skeleton; register with its first rows; one merged docs-only PR.

**6 · Verification.** Register row cites the real merge SHA; `git status` clean; December directory diff empty; PR shows `[skip ci]` docs-only commit; README index lists exactly the files that exist or are marked planned.

**7 · Acceptance criteria.** PASS: all six tasks done and merged. PARTIAL: documents written, PR open. BLOCKED: clone or GitHub access unavailable (fallback: record blocker; continue from web UI evidence).

**8 · Risks and safety checks.** Never force-push or amend shared history; never edit frozen December files (record the SHA correction for the prompt only in January docs); keep the commit docs-only.

**9 · Estimated time.** 1.5 h.

**10 · End-of-day status.** Completed: scope record, skeleton, PR. Pending: register rows for later merges. Blocked: expected none. Evidence: register + PR diff. Commit/PR: record merge SHA. Next-day dependency: clean tree and frozen baseline for Day 2's read-only cluster capture.

### Day 2 — Sat 2 Jan — Baseline: cluster state, release identity, inventory, health {#day-2}

<p class="dm">Phase 1 · G0 closes · 2.5 h · CKA none · Branch <code>docs/jan-2027-baseline</code></p>

**1 · Primary objective.** Capture a read-only baseline of the live capstone cluster before any change: the exact context, namespaces, Helm release metadata and effective values, all dev resources with UIDs, PVC/PV identity, application and PostgreSQL health, Secret references, and cluster headroom. G0 closes at the end of this day.

**2 · Technical tasks.**

1. `kind get clusters`; list kubeconfig contexts; identify which cluster hosts the dev release and record its exact context name; identify `vault-lab` (if present) and write "out of scope — never modified" in the baseline; confirm the active context before every later command.
2. Record namespaces (`kubectl get ns`) and mark `dev`, `prod`, `vault` presence.
3. Helm state: `helm list -A`; `helm get metadata flask-dev -n dev` (chart, version, appVersion, revision, status, timestamps); `helm history flask-dev -n dev`; `helm get values flask-dev -n dev --all` (review output before saving; redact anything secret-shaped); save `helm get manifest flask-dev -n dev` as sanitized evidence for Day 4 comparison. If the release name or namespace differs from `flask-dev`/`dev`, stop and record the actual identity as the finding — do not force the assumed name.
4. Inventory for `dev`: ServiceAccount, ConfigMap, PVC, Services, Deployments, Ingress, HPA, ReplicaSets, Pods, Endpoints, EndpointSlices, Secret names, and the bound PV. Save `-o wide` tables and `-o yaml` snapshots; build a summary table with UID, creationTimestamp and generation for each object (expected: the nine rendered objects plus controller-owned ReplicaSets/Pods/Endpoints/EndpointSlices).
5. Storage identity: `kubectl -n dev get pvc postgres-pvc -o yaml` (capture UID, volumeName, storageClassName, accessModes, capacity, status), the bound PV (`kubectl get pv <name> -o yaml`: UID, reclaim policy, storage class, claimRef); `kubectl -n prod get pvc -o yaml` for reference only (read-only).
6. Health baseline: pod readiness and restart counts; Deployment availability; `kubectl -n dev rollout status deploy/flask-app deploy/postgres`; endpoints non-empty; `kubectl -n dev port-forward svc/flask-app-svc 5080:80` + `curl.exe http://127.0.0.1:5080/health`; `kubectl -n dev exec deploy/postgres -- pg_isready -U dbadmin`; in psql: `\dt` to find tables, then per-table `SELECT count(*)`, plus `SELECT pg_database_size('flaskapp')` and `SELECT version()` — record all numbers as the baseline.
7. Secret references: `kubectl -n dev get secret` names only; for `flask-app-secret`, `postgres-secret`, `flask-tls-cert` record keys only via go-template over `.data` keys; never `-o yaml` on a Secret. Confirm the three references exist and match the rendered templates.
8. Headroom: `kubectl describe nodes` for allocatable and allocated requests on both nodes; note disk pressure conditions and free space (Argo CD will add pods on Day 9).
9. Write `docs/january-2027/baseline/january-baseline.md` with sections Repo, Cluster, Release, Values, Inventory, Storage, Health, Secret references, Headroom, and G0 status; commit evidence under `docs/january-2027/evidence/d02-*` (sanitized); PR; merge; register row.

**3 · Repository files and paths.** Write: `docs/january-2027/baseline/january-baseline.md`, `docs/january-2027/evidence/d02-*.txt` (or `.yaml` for snapshots after sanitizing), register. Read-only references: `helm/flask-devops-app/values-dev.yaml`, templates, `kind-multinode-config.yaml`.

**4 · Commands and tools.** `PowerShell`: `kind`, `kubectl`, `helm`, `curl.exe` (not the `Invoke-WebRequest` alias), `git`, `gh`. `kubectl exec` for `psql`/`pg_isready` inside the PostgreSQL pod.

**5 · Expected deliverables.** Complete January baseline report; sanitized evidence set; G0 verdict recorded (PASS/PARTIAL/BLOCKED).

**6 · Verification.** Every baseline row cites its command or evidence file; object count reconciles against the nine-object render with any delta listed as a finding; all UIDs captured; health numbers recorded twice (pod health + psql row counts) so Day 13 can compare; `git diff --stat` shows only `docs/january-2027/`.

**7 · Acceptance criteria.** PASS: all sections captured with output, context and cluster named, G0 PASS. PARTIAL: cluster reachable but a fact unretrievable — list it and mark which day will retry. BLOCKED: cluster unreachable or contexts ambiguous — fallback: pure repository work, record the blocker, do not guess live state.

**8 · Risks and safety checks.** Wrong-context hazard — print the context before every command; read-only only (no apply/delete/patch/exec writes beyond read queries); Secrets never dumped; raw outputs sanitized (no cluster endpoints containing personal identifiers beyond localhost/kind, no tokens); `prod` read-only, `vault-lab` untouched.

**9 · Estimated time.** 2.5 h.

**10 · End-of-day status.** Completed: baseline report, G0 verdict. Pending: any missing fact. Blocked: as found. Evidence: d02 files. Commit/PR: merge SHA. Next-day dependency: version data and confirmed context for the compatibility matrix.

### Day 3 — Mon 4 Jan — Compatibility matrix v1 and CKA S1 {#day-3}

<p class="dm">Phase 1 · G1 in progress · 2.25 h (1.5 h + CKA 0.75 h) · CKA S1 · Branch <code>docs/jan-compat-matrix</code></p>

**1 · Primary objective.** Record the actual installed versions and configuration for every row of the environment compatibility matrix; document Argo CD's absence as a verified fact; deliver `environment-compatibility-matrix.md` v1 and run CKA session S1.

**2 · Technical tasks.**

1. Capture versions: `kubectl version -o yaml` (client and server gitVersion); node version and node image (`kubectl get nodes -o wide`; `docker inspect <node> --format '{{.Config.Image}}'`) to record the exact `kindest/node` tag; `kind version`; `helm version`; `docker version`; `argocd version --client` (expected: not found); `gh --version` if used.
2. Capture Argo CD state: `kubectl get ns argocd` (expected NotFound), `kubectl get crd` filtered for `argoproj`, `kubectl api-resources` filtered for `argoproj` — record "not installed" with the command output.
3. Re-cite from Day 2: cluster context, development namespace, release name/namespace/revision; do not retype from memory.
4. Fill every matrix row: Component, Detected version/configuration, Detection command or source, Compatibility finding, Limitations, Verification status, Evidence reference. Rows: Kubernetes, kind, Helm, Argo CD (`not installed — pinned install planned Day 9`), Argo CD tracking (`resource.trackingMethod`: read from `argocd-cm` after install; if unset, document the effective default for the chosen pinned version from its own documentation and mark "to confirm from the first Application diff on Day 11"), Argo CD namespace (planned `argocd`), cluster context (verified), dev namespace (verified), Helm release (name, namespace, revision — verified).
5. Research compatibility findings at execution time from the pinned Argo CD release's own docs: supported Kubernetes range against the recorded server version; the Helm library version the pinned Argo CD renders with against the repo's Helm `v4.3.0` and chart `apiVersion: v2`; note whether `argocd` CLI matches the server version you pinned. Cite the page you read; do not fill from memory.
6. Commit matrix v1 on `docs/jan-compat-matrix` as a draft PR (merged on Day 7 with G1). Record the branch in the register as open.
7. CKA S1 (30–45 min): cluster architecture and control plane; timed imperative-kubectl drills; log every mistake to the CKA error log.

**3 · Repository files and paths.** Write: `docs/january-2027/environment-compatibility-matrix.md`, `docs/january-2027/evidence/d03-versions.txt`. CKA notes stay local, not in the repo.

**4 · Commands and tools.** `PowerShell`: `kubectl`, `kind`, `helm`, `docker`, `argocd` (expected missing), `git`, `gh`.

**5 · Expected deliverables.** Matrix v1 with every row filled or explicitly `NOT VERIFIED`/`BLOCKED until Day 9` with reason; version evidence file; CKA S1 logged.

**6 · Verification.** Each version string also appears verbatim in the evidence file; no row relies on "assume" or memory; the Argo CD-absent proof contains the actual NotFound output.

**7 · Acceptance criteria.** PASS: all rows recorded or explicitly pending-install with reason. PARTIAL: a version/detection blocked (document). BLOCKED: G0 not passed — finish G0 first via fallback; matrix cannot stand on an unrecorded environment.

**8 · Risks and safety checks.** No installs or writes today; no kubeconfig/token content copied into evidence; cite documentation for Argo CD default behaviour instead of guessing.

**9 · Estimated time.** 2.25 h (1.5 h engineering + 0.75 h CKA).

**10 · End-of-day status.** Completed: matrix v1, evidence, CKA S1. Pending: post-install rows. Blocked: as found. Evidence: d03 file. Commit/PR: draft PR link. Next-day dependency: confirmed release identity for the render reproducibility check.

### Day 4 — Tue 5 Jan — Helm fidelity I: exact render, values, chart identity {#day-4}

<p class="dm">Phase 1 · G1 in progress · 2.5 h · CKA none · Branch <code>docs/jan-helm-fidelity</code></p>

**1 · Primary objective.** Establish exactly what Helm deploys today: release identity, effective values, chart artifact identity and checksum, and whether a fresh render with `flask-dev`/`dev`/`values-dev.yaml` reproduces the installed release manifest. Produce report sections 1–4 and list any drift as a finding.

**2 · Technical tasks.**

1. Record from Day 2: release name, namespace, revision, chart version (`0.4.0` expected), appVersion, first/last deployed timestamps.
2. Chart source identity: `git log -1 -- helm/flask-devops-app/Chart.yaml`; SHA-256 of every chart file; `helm package helm/flask-devops-app -d <temp>` and `sha256sum` of the resulting `.tgz` — record as the recreated-package checksum, and state plainly that it is not proof of the original install artifact unless the original package is recovered (it is not in the repo).
3. Render: run in `Bash` (or write UTF-8 explicitly from PowerShell): `helm template flask-dev helm/flask-devops-app --namespace dev -f helm/flask-devops-app/values-dev.yaml > docs/january-2027/evidence/d04-dev-rendered.yaml`. Compare it to committed `docs/helm/rendered/dev.yaml` with `diff -u` / `git diff --no-index`; record identical-or-diff.
4. Compare render vs installed: diff `helm get manifest flask-dev -n dev` (Day 2 capture) against the fresh render; record per-object differences if any. Compare effective values (`helm get values flask-dev -n dev --all`) against `values-dev.yaml` + chart defaults; any live value that diverges from the repo is a drift finding — record it, do not fix it.
5. Validate: `helm lint helm/flask-devops-app -f helm/flask-devops-app/values-dev.yaml`; render prod to a temp file the same way CI does and run `python scripts/validate_helm_render.py <dev render> <prod render>` — expect exit 0, inventory 9 objects, no Secret.
6. Write `docs/january-2027/helm-fidelity/helm-fidelity-report.md` sections 1–4 (identity, values, render reproducibility, chart checksum). Leave the live diff classification and verdict to Day 5.
7. Commit report + sanitized evidence on `docs/jan-helm-fidelity`; update register.

**3 · Repository files and paths.** Read: `helm/flask-devops-app/**`, `.github/workflows/helm-validation.yml`, `scripts/validate_helm_render.py`, `docs/helm/rendered/dev.yaml`, `docs/helm/rendered/prod.yaml`. Write: `helm-fidelity/helm-fidelity-report.md`, `evidence/d04-dev-rendered.yaml`, `evidence/d04-*.txt`.

**4 · Commands and tools.** `Bash`: `helm template`, `helm package`, `sha256sum`, `diff -u`, redirection. `PowerShell`: `Get-FileHash`, `git`, `gh`, `helm lint`. `python` for the validator.

**5 · Expected deliverables.** Report sections 1–4; evidence render + checksums; explicit list of drift findings (may be empty); pending verdict note.

**6 · Verification.** Validator exits 0; render diff against the committed snapshot shown; every claim cites a file or command; checksum recorded with the command that produced it.

**7 · Acceptance criteria.** PASS: fresh render reproduces the installed manifest and live values match repo values (or every difference is explained). PARTIAL: differences found and explained but resolution deferred to Day 5 classification. BLOCKED: release not found or cluster unavailable — fallback; do not proceed to a fidelity PASS.

**8 · Risks and safety checks.** No `helm upgrade`, no `helm rollback`, no edit of values to hide drift; PowerShell encoding trap on `>`; values output reviewed for secrets before saving; Helm package writes to a temp dir, never into the repo.

**9 · Estimated time.** 2.5 h.

**10 · End-of-day status.** Completed: report draft, evidence. Pending: live diff classification. Blocked: as found. Evidence: d04 files. Commit/PR: branch. Next-day dependency: sanitized render for `kubectl diff`.

### Day 5 — Wed 6 Jan — Helm fidelity II: server-side diff, classification, verdict draft + CKA S2 {#day-5}

<p class="dm">Phase 1 · G1 in progress · 2.75 h (2.0 h + CKA 0.75 h) · CKA S2</p>

**1 · Primary objective.** Compare the intended render with live objects using the API-aware diff, classify every difference (defaulting, Helm-injected metadata, controller fields, genuine drift), and record the Helm fidelity verdict draft. Run CKA S2.

**2 · Technical tasks.**

1. Run `kubectl diff -n dev -f docs/january-2027/evidence/d04-dev-rendered.yaml` (server-side dry run, changes nothing). Read the exit code correctly: `0` = no differences, `1` = differences shown, `>1` = error. Save stdout to `evidence/d05-kubectl-diff.txt`.
2. Classify every hunk in a table: Resource, Field, Live value, Rendered value, Class (A server defaulting / B Helm-injected or ownership metadata / C genuine spec drift / D controller-written status/finalizer), Meaning, Action. Classes: A examples — Service `clusterIP`, port `protocol`, Deployment `progressDeadlineSeconds`/`strategy` defaults, pod `terminationMessagePath`, HPA `status`; B — `meta.helm.sh/release-name`, `meta.helm.sh/release-namespace`, `app.kubernetes.io/managed-by`; C — any difference in name, selector, labels that feed selectors, image, replicas, probes, resources, ingress host/TLS, HPA bounds; D — status, conditions, observedGeneration.
3. Check immutables specifically: Deployment selectors (`app: flask-app`, `app: postgres`), Service `clusterIP` (rendered omits it; live has it — class A), PVC spec (`storageClassName: standard`, accessModes, 500Mi, volumeMode), HPA namespace literal.
4. Any class C line is a fidelity finding: record it, do not fix it, and set the verdict to PARTIAL at best until explained.
5. Write report sections 5–7: comparison, classification table, provisional verdict with the evidence behind it. Commit on `docs/jan-helm-fidelity`; update register.
6. CKA S2 (30–45 min): Deployments, rolling update/rollback, ReplicaSet inspection; log mistakes.

**3 · Repository files and paths.** Write: `helm-fidelity/helm-fidelity-report.md` (sections 5–7), `evidence/d05-kubectl-diff.txt`, `evidence/d05-diff-classification.md`.

**4 · Commands and tools.** `PowerShell`/`Bash`: `kubectl diff`, `kubectl get -o yaml`, `diff`, `python` validator re-run, `git`.

**5 · Expected deliverables.** Fully classified diff (no unclassified hunk); fidelity verdict draft (PASS/PARTIAL/BLOCKED) tied to evidence; CKA S2 logged.

**6 · Verification.** Every hunk carries a class; class C is empty for a clean PASS; validator still exits 0; verdict text matches the table (no PASS with an unexplained class C line).

**7 · Acceptance criteria.** PASS/PARTIAL/BLOCKED stated as defined; BLOCKED if the diff cannot be produced (fallback). A PARTIAL verdict blocks Phase 2 per G1 — record it and diagnose on Days 6–8.

**8 · Risks and safety checks.** `kubectl diff` is read-only — never follow it with `apply`; do not save Secret content (no Secret is in the render; if the diff ever touches a Secret, stop and record); do not treat defaulting noise as drift.

**9 · Estimated time.** 2.75 h (2.0 h engineering + 0.75 h CKA).

**10 · End-of-day status.** Completed: classification, verdict draft, CKA S2. Pending: final verdict after ownership analysis. Blocked: as found. Evidence: d05 files. Commit/PR: branch. Next-day dependency: classified diff for the ownership and tracking analysis.

### Day 6 — Thu 7 Jan — Ownership, field managers, tracking collision; Argo CD pin and headroom {#day-6}

<p class="dm">Phase 1 · G1 in progress · 2.5 h · CKA none · Branch <code>docs/jan-helm-fidelity</code> (pin record may live in <code>docs/january-2027/argocd/</code>)</p>

**1 · Primary objective.** Record who owns the fields today, predict exactly what each Argo CD tracking method does to the baked `app.kubernetes.io/instance` label and Helm's install-time annotations, select the pinned Argo CD version with a recorded sha256, and confirm cluster headroom for the Argo CD control plane.

**2 · Technical tasks.**

1. Field managers: for all nine objects, `kubectl -n dev get <kind> <name> -o jsonpath='{range .metadata.managedFields[*]}{.manager}{" | "}{.operation}{" | "}{.fieldsType}{"\n"}{end}'`; save to `evidence/d06-managed-fields.txt`. Note which managers write Deployment spec, replicas (HPA vs Deployment controller on a 1-replica HPA target), Service, HPA.
2. Helm ownership metadata: for each of the nine objects read `app.kubernetes.io/managed-by`, `app.kubernetes.io/instance`, `meta.helm.sh/release-name`, `meta.helm.sh/release-namespace` via jsonpath; expected `Helm`, `flask-dev`, `flask-dev`, `dev` — record the actual table; if any object is missing them, that is a finding.
3. Helm release storage: `kubectl -n dev get secret -l owner=helm` (names, status/version labels only — no `-o yaml`); record the release secret name and revision count as release-identity evidence.
4. Write `docs/january-2027/helm-fidelity/ownership-analysis.md`: current owner model per object; what **label tracking** (default) does when Application name equals `flask-dev` versus differs (label already matches vs full-label rewrite on every object); what **annotation tracking** would do (adds `argocd.argoproj.io/tracking-id`, leaves the instance label); what `argocd app diff` will show for Helm's `meta.helm.sh/*` annotations and `app.kubernetes.io/managed-by: Helm` (present live, absent from a `helm template` render) — the two handling options (`ignoreDifferences` to preserve them and keep the release valid, versus accept removal and declare the release retired with `helm upgrade/uninstall` forbidden); consequences for future `helm upgrade`; recommendation inputs for the Day 10 decision (do not finalize the decision today).
5. Argo CD pin: at execution time, check the upstream release list for the pinned version you will install; choose one exact stable release tag (no `stable`, no `latest`), read its supported Kubernetes versions and its bundled Helm version from its release notes; download `manifests/install.yaml` for that tag into a temp folder and compute SHA-256; write `docs/january-2027/argocd/pin-record.md` with version, URL, sha256, date, source citations, status `pinned, not installed`.
6. Headroom: sum requests against allocatable for both kind nodes (from Day 2 `describe nodes`); compare with the Argo CD pod footprint the pinned manifest will add; record `headroom` in the compatibility matrix appendix or ownership doc; if headroom is tight, state the risk now (Day 9 does not shrink safety; it documents).
7. Commit ownership analysis, pin record and evidence on `docs/jan-helm-fidelity`; register rows.

**3 · Repository files and paths.** Write: `helm-fidelity/ownership-analysis.md`, `argocd/pin-record.md`, `evidence/d06-*`. Read: `templates/_helpers.tpl` and all templates.

**4 · Commands and tools.** `PowerShell`: `kubectl get -o jsonpath`, `helm`, `curl.exe` or `Invoke-WebRequest` (then `Get-FileHash -Algorithm SHA256`), `git`.

**5 · Expected deliverables.** Ownership analysis with prediction table for both tracking methods; pinned Argo CD version with sha256; headroom finding.

**6 · Verification.** Managed fields and metadata output exist for all nine objects; checksum computed and recorded; no secret data captured; pin uses an exact tag with a cited source.

**7 · Acceptance criteria.** PASS: three artifacts complete. PARTIAL: pin selection or checksum blocked by network — record and continue; Day 7 matrix can state the condition. BLOCKED: ownership data unretrievable — fallback; Phase 2 cannot be designed without it.

**8 · Risks and safety checks.** Do not apply anything from the Argo CD manifest today; do not touch live labels/annotations; do not state Argo CD defaults from memory — cite the pinned version's documentation and mark the empirical check as Day 11.

**9 · Estimated time.** 2.5 h.

**10 · End-of-day status.** Completed: analysis, pin, headroom. Pending: final matrix rows. Blocked: as found. Evidence: d06 files. Commit/PR: branch. Next-day dependency: all of this feeds the G1 decision.

### Day 7 — Fri 8 Jan — Compatibility matrix final, Gate G1 decision, CKA S3 {#day-7}

<p class="dm">Phase 1 · G1 closes · 2.25 h (1.5 h + CKA 0.75 h) · CKA S3 · Branches <code>docs/jan-compat-matrix</code>, <code>docs/jan-helm-fidelity</code></p>

**1 · Primary objective.** Close Phase 1: finalize the matrix with Day 6 inputs, write the formal G1 decision record with PASS/PARTIAL/BLOCKED tied to evidence, merge the Phase 1 documentation PRs, and run CKA S3.

**2 · Technical tasks.**

1. Finalize `environment-compatibility-matrix.md`: include headroom, pin record reference, tracking analysis status ("not installed — effective value to be read from argocd-cm on Day 9 and confirmed on the first diff Day 11"). All seven compatibility conditions from the gate list must be answered: Kubernetes recorded ✓, kind ✓, Helm ✓, Argo CD recorded-or-absence-documented ✓, tracking behaviour identified (pre-install state documented + pinned-version default cited + verification scheduled) ✓/partial, constraints understood ✓, target cluster and namespace confirmed ✓.
2. Write `docs/january-2027/gate-g1-decision.md`: table of G1 criteria (baseline report, Helm fidelity report, release identity, render comparison, resource inventory, health baseline, compatibility matrix) each with status and evidence path; overall G1 verdict; if PASS, state "Phase 2 permitted from Day 9"; if PARTIAL/BLOCKED, state exactly what blocks and that Days 9+ use the fallback rule.
3. Finalize Helm fidelity verdict (PASS/PARTIAL/BLOCKED) in the report using Day 5 + Day 6 evidence; ensure verdict consistency: no PASS if class C drift or unexplained tracking conflict exists.
4. Merge `docs/jan-compat-matrix` and `docs/jan-helm-fidelity` PRs after self-review; verify CI result; record register rows (PR #, merge SHA, files, gate G1, evidence paths).
5. CKA S3 (30–45 min): ConfigMaps and Secrets (env vs volume, projection, immutability); log mistakes.

**3 · Repository files and paths.** Write: matrix final, `gate-g1-decision.md`, report verdict lines, register rows.

**4 · Commands and tools.** `git`, `gh` (merge, checks), `Bash`/`PowerShell` for any re-render.

**5 · Expected deliverables.** G1 verdict recorded; both Phase 1 PRs merged; register current through Day 7.

**6 · Verification.** Every G1 criterion has an evidence path; overall verdict equals the worst underlying status; register SHAs match merged commits; CI status recorded.

**7 · Acceptance criteria.** PASS only when every G1 criterion is PASS; otherwise record the true PARTIAL/BLOCKED and do not start Phase 2. No rounding up.

**8 · Risks and safety checks.** Schedule pressure is not an argument; an unresolved class C diff is a real block, not a detail; never claim tracking behaviour verified before Argo CD exists and a diff is observed.

**9 · Estimated time.** 2.25 h (1.5 h engineering + 0.75 h CKA).

**10 · End-of-day status.** Completed: G1 verdict, merges, CKA S3. Pending: post-install verification rows. Blocked: as found. Evidence: gate file, report. Commit/PR: merge SHAs. Next-day dependency: G1 verdict decides Day 8.

### Day 8 — Sat 9 Jan — Phase 1 buffer, G1 close-out, install preparation, test-matrix skeleton {#day-8}

<p class="dm">Phase 1 buffer · 1.5 h · CKA none · Branch <code>docs/jan-argocd-prep</code> · No cluster writes</p>

**1 · Primary objective.** Absorb any Phase 1 slippage, and if G1 is PASS, prepare — not perform — the Day 9 Argo CD install, plus open the test matrix skeleton. If G1 is not PASS, this day completes the missing Phase 1 evidence instead.

**2 · Technical tasks.**

1. If G0 or G1 items remain open: finish the diagnosis/documentation, keep the gate visibly open, and record that Day 9 defers to the fallback rule.
2. If G1 PASS: re-verify the pin sha256 against the file you will apply; obtain the `argocd` Windows CLI for the pinned version from that exact release and record version + sha256; prepare the pre-install snapshot command list; write `docs/january-2027/argocd/installation-plan.md` (exact manifest URL, checksum, namespace `argocd`, target context, verification steps, what the installer does *not* touch; rollback = deleting the argocd namespace resources only, which removes Argo CD itself and never touches `dev`).
3. Confirm the pinned `install.yaml` contains no resources outside Argo CD's own CRDs and namespace-scoped objects (grep for `namespace: dev`/`production` or chart names must be empty) — so installing it cannot alter the application.
4. Create `docs/january-2027/testing/test-matrix.md` from the matrix in this plan with every status `NOT RUN`; commit it and `installation-plan.md` on `docs/jan-argocd-prep`.
5. Merge what is ready; update register.

**3 · Repository files and paths.** Write: `argocd/installation-plan.md`, `testing/test-matrix.md`, evidence `d08-*`; register.

**4 · Commands and tools.** `PowerShell`: `Get-FileHash`, `curl.exe`, `Select-String`, `git`, `gh`.

**5 · Expected deliverables.** G1 closed cleanly or blocker documented; installation plan and pinned CLI ready; test matrix skeleton committed.

**6 · Verification.** Checksum matches the Day 6 record; installer manifest inspected for scope; `git status` clean; register rows complete.

**7 · Acceptance criteria.** PASS: G1 PASS and prep artifacts ready. BLOCKED: G1 not PASS — Day 9 is not an install day; use the fallback rule and record it.

**8 · Risks and safety checks.** Do not install today; only the pinned version, never a floating URL; confirm no existing `argoproj` CRDs before Day 9.

**9 · Estimated time.** 1.5 h.

**10 · End-of-day status.** Completed: prep artifacts. Pending: install. Blocked: G1 if applicable. Evidence: plan file. Commit/PR: merge SHA. Next-day dependency: G1 PASS + verified pin for the Day 9 install.

## Phase 2 — Argo CD adoption design and controlled implementation (Jan 11–16)

### Day 9 — Mon 11 Jan — Install pinned Argo CD; record actual version and tracking method; CKA S4 {#day-9}

<p class="dm">Phase 2 · G1 must be PASS · 3.0 h (2.25 h + CKA 0.75 h) · CKA S4 · Branch <code>docs/jan-argocd-adoption-evidence</code></p>

**1 · Primary objective.** Install the pinned Argo CD release into namespace `argocd` of the capstone kind cluster only, prove it is healthy, read the actual `resource.tracking.method` from `argocd-cm` (or document the effective default for the pinned version and the exact verification on Day 11), and update the compatibility matrix from "absent" to verified. No Application is created today.

**2 · Technical tasks.**

1. Pre-install snapshot: confirm context prints the capstone cluster; snapshot dev object UIDs to `evidence/d09-pre-install-uids.txt`; confirm `kubectl get crd` has no `argoproj` entry and `kubectl get ns argocd` is NotFound; `git status` clean.
2. Apply: `kubectl create namespace argocd` (or namespace already in the manifest) then `kubectl apply -f <pinned install.yaml> --namespace argocd` — record the exact command and full output; if client-side apply fails on the CRD annotation-size limit, apply server-side for that apply and record why (this is a documented API limit, not a troubleshooting `--force`). Never install into any other cluster/namespace.
3. Wait until every pod in `argocd` is Ready (`kubectl -n argocd get pods -w`); record pod names, images (which carry the version), readiness and restart counts.
4. Verify API and version: `kubectl get crd applications.argoproj.io`; `kubectl api-resources | Select-String argoproj`; server version from `kubectl -n argocd get deploy argocd-server -o jsonpath='{.spec.template.spec.containers[0].image}'`; client `argocd version` after `kubectl -n argocd port-forward svc/argocd-server 8080:443` and `argocd login localhost:8080` with the admin password read from the initial-admin-secret **via prompt/stdin only — never echoed to a file, shell history or evidence**. Record only "login succeeded" and the version strings.
5. Tracking method: `kubectl -n argocd get configmap argocd-cm -o yaml` — record whether `resource.tracking.method` is present and its value. If absent, record "not configured; effective default for <pinned version> is <value> per the version's documented release behaviour" and mark the empirical confirmation as Day 11's first `argocd app diff`. Do not guess if the version's default is not documented: mark `NOT VERIFIED` and plan a minimal check.
6. Update `environment-compatibility-matrix.md` rows: Argo CD version (VERIFIED), namespace argocd (VERIFIED), tracking method (VERIFIED or PENDING-FIRST-DIFF), CRD/API present (VERIFIED), k8s/Helm-lib compatibility finding (cited). Update `argocd/pin-record.md` with installation result. Write `argocd/installation-evidence.md`.
7. Prove `dev` untouched: re-list dev UIDs and diff against pre-install file — identical.
8. CKA S4 (30–45 min): scheduling; log mistakes.

**3 · Repository files and paths.** Write: `argocd/installation-evidence.md`, `argocd/pin-record.md` update, `environment-compatibility-matrix.md` update, `evidence/d09-*`.

**4 · Commands and tools.** `PowerShell`: `kubectl`, `argocd` CLI, `port-forward`, `git`, `gh`. Never persist the admin password.

**5 · Expected deliverables.** Argo CD running and healthy; version, namespace, CRD/API and tracking facts recorded with source; dev UIDs unchanged; matrix updated.

**6 · Verification.** All argocd pods Ready; Application CRD served; dev UID list identical pre/post; no password or token text appears in any evidence file (search them before commit); register row.

**7 · Acceptance criteria.** PASS: installed, healthy, facts recorded, `dev` untouched. PARTIAL: installed but a matrix fact pending (e.g., tracking default to confirm on first diff) — allowed and explicitly carried to Day 11. BLOCKED: pods cannot schedule or apply fails — stop, diagnose, document; if resources are the cause, record the decision needed rather than shrinking safety.

**8 · Risks and safety checks.** Double-check the context twice (a wrong cluster here is the worst mistake of the month); admin credentials never stored; no Application created; no `--force`; no prod/vault-lab contact.

**9 · Estimated time.** 3.0 h (2.25 h engineering + 0.75 h CKA).

**10 · End-of-day status.** Completed: installation evidence, matrix update, CKA S4. Pending: tracking confirmation. Blocked: as found. Evidence: d09 files. Commit/PR: branch. Next-day dependency: installed Argo facts for the decision record.

### Day 10 — Tue 12 Jan — Step 5: the coexist/adopt decision record (no manifest yet) {#day-10}

<p class="dm">Phase 2 · 2.5 h · CKA none · No manifest files, no sync</p>

**1 · Primary objective.** Convert Phase 1 and Day 9 evidence into the written Step 5 decision record that explicitly chooses Option A (safe coexistence), Option B (controlled adoption), or `BLOCKED — NO SAFE ADOPTION PATH VERIFIED` — before any Application manifest exists.

**2 · Technical tasks.**

1. Re-check Steps 1–4 against the installed reality: compatibility gate PASS; tracking method known (or its Day 11 confirmation written as a blocking precondition); `kubectl diff` classification unchanged; ownership table accurate.
2. Write `docs/january-2027/argocd/adoption-decision-record.md` with every required item: why the option was selected; existing ownership per resource (nine objects: Helm release `flask-dev`, labels, annotations, field managers); expected ownership after the operation; exact resources affected (all nine, none created/deleted); expected manifest changes on the first sync (tracking metadata + any `ignoreDifferences` handling of `meta.helm.sh/*` and `managed-by`); potential conflicts (label rewrite if names differ, Helm metadata drift, HPA/Deployment field managers, future `helm upgrade`); risks; rollback method (git revert, `argocd app rollback`/history, break-glass back to Helm-only with the original values file, plus the data boundary); acceptance conditions (the pre-sync gate list); decision (A, B or BLOCKED) with reasoning tied to evidence.
3. For whichever option is chosen, state the concrete mechanism explicitly: Application name; tracking method; whether `ignoreDifferences` is used and for which exact fields; whether Helm release metadata is preserved or the release is declared retired; the policy on `helm upgrade/uninstall` afterwards.
4. Note the other option and why it was not chosen — a future reader must see the alternative was considered against evidence.
5. Commit the record (no Application YAML, no `gitops/` file yet); update the open PR; register.

**3 · Repository files and paths.** Write: `argocd/adoption-decision-record.md`; register.

**4 · Commands and tools.** `git`, `gh`; read-only `kubectl -n dev get` if re-citing live values (timestamp them).

**5 · Expected deliverables.** Complete decision record with all nine required items and a clear decision.

**6 · Verification.** Every claim cites an evidence file from Days 2–9; repository and cluster contain no Application manifest yet (`kubectl -n argocd get applications.argoproj.io` empty); record re-read against your Step 5 list.

**7 · Acceptance criteria.** PASS: decision is A or B, grounded in evidence → Day 11 proceeds. PARTIAL/BLOCKED: neither option proven safe → record `BLOCKED — NO SAFE ADOPTION PATH VERIFIED`; Day 11 does not create the manifest and runs the fallback rule.

**8 · Risks and safety checks.** Do not default to "B" because it is convenient; do not leave the metadata handling vague ("Argo will figure it out"); do not omit the PVC/Secret stop rules from acceptance conditions.

**9 · Estimated time.** 2.5 h.

**10 · End-of-day status.** Completed: decision record. Pending: manifest and diff. Blocked: decision itself if BLOCKED. Evidence: record file. Commit/PR: branch. Next-day dependency: an A/B decision to create the manifest; a BLOCKED decision changes Day 11 to diagnosis.

### Day 11 — Wed 13 Jan — Steps 6–7: Application manifest, Application CR, full Argo diff, pre-sync review; CKA S5 {#day-11}

<p class="dm">Phase 2 · 2.75 h (2.0 h + CKA 0.75 h) · CKA S5 · Branches <code>feat/jan-argocd-adoption</code> → main</p>

**1 · Primary objective.** Create the Application manifest carrying the six safety properties, merge and apply only the Application object, capture the complete Argo CD diff and rendered manifests, and classify every resource action against the Day 10 predictions for the pre-sync gate. No sync today. Run CKA S5.

**2 · Technical tasks.**

1. Branch `feat/jan-argocd-adoption`; create the manifest at `gitops/argocd/flask-dev-application.yaml` (new `gitops/` directory — state the path choice in the PR; there is no existing convention for it in the repo as of `bcdb1385`). Fields per decision record: name (from record; `flask-dev` expected), `namespace: argocd`, `spec.project: default`, `source.repoURL`, `targetRevision: main`, `path: helm/flask-devops-app`, `helm.releaseName: flask-dev`, `helm.valueFiles` (resolve the correct relative form by evidence: check `argocd app manifests` output — if the file path does not resolve, fix the form and record which form the pinned version uses; do not guess), `destination.server: https://kubernetes.default.svc`, `destination.namespace: dev`, `syncPolicy.syncOptions: [Prune=false, SelfHeal=false, Replace=false, Force=false]`, **no `automated` block**, `ignoreDifferences` only exactly as the decision record states.
2. Validate the manifest locally (`kubectl apply --dry-run=client -f`), review the diff, commit `feat: add development Argo CD application (manual sync, prune disabled)`, push, open PR, self-review, merge; record merge SHA.
3. Apply only the Application object from `main`: `kubectl apply -f gitops/argocd/flask-dev-application.yaml` (this writes one `Application` CR in namespace `argocd`; it does not change workloads while manual sync is the only mode). Record its UID.
4. Refresh and read: `argocd app get flask-dev --refresh`, `argocd app diff flask-dev`, `argocd app manifests flask-dev`. Save to `evidence/d11-*`. Record sync status (expect `OutOfSync`), health status, and the resource list Argo reports (9 resources).
5. Classify every diff hunk and every resource action: per resource — create/update/delete/none; expected change (tracking metadata per method, Helm metadata handling, ignoreDifferences effect); compare line by line with Day 10's predictions; list any unexpected create, delete, replace, immutable-field change, PVC action or Secret touch. Any of those is a STOP.
6. Write `docs/january-2027/argocd/pre-sync-review.md`: application summary, rendered-vs-live diff, resource action table, prediction match table, STOP checklist results, required pre-sync snapshot list (for Day 12), gate status `PENDING SIGN-OFF (Day 12)` or `BLOCKED`.
7. CKA S5 (30–45 min): Services and networking; log mistakes.

**3 · Repository files and paths.** Write: `gitops/argocd/flask-dev-application.yaml`, `argocd/pre-sync-review.md`, `evidence/d11-*`, register.

**4 · Commands and tools.** `PowerShell`: `kubectl`, `argocd`, `git`, `gh`.

**5 · Expected deliverables.** Manifest merged; Application CR applied in `argocd` only; `argocd app diff` and `argocd app manifests` captured; pre-sync review with all diffs classified; CKA S5 logged.

**6 · Verification.** Literal check that the manifest has no `automated:` line and has all four `=false` sync options; Argo reports exactly 9 resources and `OutOfSync`; every diff line is classified; no resource action is create/delete; application UID and status recorded.

**7 · Acceptance criteria.** PASS: manifest safe and diff matches predictions → Day 12 signs off and syncs. PARTIAL: diff requires an adjustment permitted by the decision record (for example a `valueFiles` path form) — fix, re-capture, record. BLOCKED: unexpected create/delete/replace/PVC/Secret action → STOP; Day 12 becomes a diagnosis day and the gate stays blocked.

**8 · Risks and safety checks.** Applying the Application CR is allowed; running `argocd app sync` is not (Day 12); never add `--force`, never edit the Application to add `automated`; if the diff is empty or Argo reports `Synced` before any sync, stop — that means tracking already matched before adoption and must be understood before proceeding (C5).

**9 · Estimated time.** 2.75 h (2.0 h engineering + 0.75 h CKA).

**10 · End-of-day status.** Completed: manifest, diff capture, review. Pending: sign-off/sync. Blocked: gate result. Evidence: d11 files. Commit/PR: PR # + merge SHA. Next-day dependency: PASS gate from Day 11 for the Day 12 sync; otherwise diagnosis.

### Day 12 — Thu 14 Jan — Steps 7–8: pre-sync snapshot, sign-off, controlled manual sync {#day-12}

<p class="dm">Phase 2 · 2.5 h · CKA none · The single most sensitive day of the month</p>

**1 · Primary objective.** Capture the complete pre-sync baseline, complete the pre-sync approval checklist, perform the one manual sync with every safety setting off, and verify the live result immediately against the pre-sync state.

**2 · Technical tasks.**

1. Pre-sync snapshot: re-list all nine dev objects with UID, generation, resourceVersion; pod list; PVC/PV identity; endpoints/EndpointSlices; health (`/health`, `pg_isready`, row counts, db size); optionally a local `pg_dump` of `flaskapp` saved privately (never committed; data is sensitive). Save `evidence/d12-pre-sync-*.txt`.
2. Complete the pre-sync checklist in `pre-sync-review.md`: every create/update/delete listed and expected; no replacement; no PVC deletion/recreation; no Secret managed; no prod namespace; app + Postgres baseline healthy; decision record valid; self-review note; sign-off line.
3. If the pinned CLI supports `argocd app sync flask-dev --dry-run`, run it and record the output; if unsupported, skip and record that it was skipped. Then the real sync: `argocd app sync flask-dev` with no flags that change policy. Capture stdout/stderr to `evidence/d12-sync-output.txt`; record start/finish timestamps and `argocd app history flask-dev` id.
4. Immediate post-sync verification: `argocd app get flask-dev` (sync/health status); re-list the nine objects; build the UID comparison table pre vs post — all identical; PVC uid and volumeName identical; pods ready with no unexpected restarts; endpoints non-empty; `/health`; `pg_isready`; run `argocd app diff flask-dev` again (expect no diff).
5. Write `docs/january-2027/argocd/sync-evidence.md`: what Argo reported (count and names of updated resources), observed changes vs predictions (exact field diff — expected: tracking metadata and whatever the decision record allowed), unexpected items (must be none), residual diff result.
6. Sanitize, commit, update PR and register with commit SHA.

**3 · Repository files and paths.** Write: `argocd/sync-evidence.md`, `argocd/pre-sync-review.md` (completed), `evidence/d12-*`, register.

**4 · Commands and tools.** `PowerShell`: `argocd`, `kubectl`, `curl.exe`, `kubectl exec … psql`, `git`, `gh`.

**5 · Expected deliverables.** Sync completed with captured output; UID table pre/post; residual diff check; sync evidence document.

**6 · Verification.** UID table identical in every row; PVC and PV unchanged; health endpoints green; `argocd app get` shows Synced, health Healthy; no resource deleted; sync output lists only expected resources.

**7 · Acceptance criteria.** PASS: sync matched the approved plan exactly. PARTIAL: sync completed with a residual diff that is expected and explained (record and carry to Day 13). BLOCKED: any unexpected change — stop, do not improvise, record and begin the rollback procedure from the draft (which becomes official on Day 15); G2 blocked.

**8 · Risks and safety checks.** Confirm context again before sync; read the Application spec in the cluster to confirm `Prune=false` and no automated policy; do not retry a failed sync with different flags — diagnose; snapshot before, always; `pg_dump` stays local.

**9 · Estimated time.** 2.5 h.

**10 · End-of-day status.** Completed: sync evidence. Pending: full verification. Blocked: as found. Evidence: d12 files. Commit/PR: merge/commit SHA. Next-day dependency: a clean or explained post-sync state for Day 13.

### Day 13 — Fri 15 Jan — Step 9: post-adoption verification and G2 evidence pack; CKA S6 {#day-13}

<p class="dm">Phase 2 · 2.75 h (2.0 h + CKA 0.75 h) · CKA S6</p>

**1 · Primary objective.** Verify the post-adoption state across every MUST 4/5 check, record each result with evidence, and complete the verification files that G2 needs. Run CKA S6.

**2 · Technical tasks.**

1. Execute and record: resource identities (UID, generation) vs baseline; Argo tracking metadata on all nine objects (label or annotation per the recorded method — print the exact value); Application health; Deployment readiness (`kubectl -n dev rollout status deploy/flask-app deploy/postgres`); Pod readiness, restart counts, images (immutable tag `sha-a8f36ea`); Service endpoints; EndpointSlices (names, addresses, ports); Flask `/health` via port-forward and via Ingress (host `dev.flask.k8s-capstone.local` with a local resolver or `curl.exe --resolve`); PostgreSQL health (`pg_isready`, `psql SELECT version()`, per-table row counts and db size vs Day 2 baseline); database connectivity from the Flask pod; PVC binding/identity (uid, volumeName, PV uid, capacity, storageClass, access mode); HPA (`kubectl -n dev get hpa flask-app-hpa -o yaml` — min/max/target and currentReplicas; metrics may be unknown without metrics-server — record truthfully); Secret references (three references intact, keys exist, no values read).
2. Render parity (POS-02): `argocd app manifests flask-dev` vs Day 4 `helm template` render — diff after stripping Argo-added metadata; record identical fields or differences.
3. Fill `docs/january-2027/testing/test-results.md` rows for POS-02, POS-03, REG-01 to REG-06 with actual results and evidence paths (rows needing the revert stay `NOT RUN` until Day 17).
4. Write `verification/post-adoption-verification.md` plus the topic files: `resource-inventory.md`, `app-health.md`, `postgres-health.md`, `pvc-preservation.md`, `secret-reference-integrity.md`, `gitops-render-parity.md` (short files with evidence links are fine; split only if the index reads better).
5. Sanitize, commit, PR update, register.
6. CKA S6 (30–45 min): storage; log mistakes.

**3 · Repository files and paths.** Write: `verification/*`, `testing/test-results.md` rows, `evidence/d13-*`.

**4 · Commands and tools.** `PowerShell`: `kubectl`, `argocd`, `curl.exe`, `psql` via `kubectl exec`, `git`, `gh`.

**5 · Expected deliverables.** Full verification record with every check PASS/PARTIAL/BLOCKED; test results for the adoption-related cases; G2 evidence complete except the gate decision.

**6 · Verification.** Every check names its command/output file; comparisons cite the Day 2/Day 12 baseline values; no check says "looks fine" without a value; search evidence for secret-like strings before commit.

**7 · Acceptance criteria.** PASS: all checks PASS and match baseline or expected post-adoption state. PARTIAL: a check unverifiable for a stated reason (e.g., metrics-server absent). BLOCKED: any regression — STOP; consider rollback; G2 blocked.

**8 · Risks and safety checks.** Verify only — no restarts, no edits, no "quick fix"; choose high port-forward ports to avoid clashes; never dump secret values.

**9 · Estimated time.** 2.75 h (2.0 h engineering + 0.75 h CKA).

**10 · End-of-day status.** Completed: verification files, test rows, CKA S6. Pending: gate decision. Blocked: as found. Evidence: d13 files. Commit/PR: branch. Next-day dependency: verification results for G2.

### Day 14 — Sat 16 Jan — Gate G2 decision and Phase 2 closure {#day-14}

<p class="dm">Phase 2 · G2 closes · 1.5 h · CKA none · Branch <code>docs/jan-argocd-adoption-evidence</code></p>

**1 · Primary objective.** Formally decide G2 from evidence, merge the Phase 2 evidence PR, and either open Phase 3 or record the blocker and keep Phase 3 closed.

**2 · Technical tasks.**

1. Write `docs/january-2027/gate-g2-decision.md`: criteria table (compatibility matrix PASS, deterministic decision, documented strategy, pre-sync approval, safe manual sync result, Argo tracking verification, post-adoption inventory, Flask health, PostgreSQL health, PVC verification, Secret reference verification) with status and evidence path per row; overall verdict; list any evidence stale relative to current `main` (state the commit each evidence file was captured at and note that only docs/gitops-manifest commits have landed since).
2. Verify register completeness for every Phase 2 merge (PR #, SHA, files, gate, tests, evidence, result, merge status).
3. Merge `docs/jan-argocd-adoption-evidence` PR after self-review; confirm CI result; record register row.
4. If G2 PASS: write the Phase 3 opening note (nothing else today; Day 15 starts the GitOps verification and rollback design). If not PASS: record the blocker, the exact corrective steps and the day(s) that will carry them; Phase 3 does not start.

**3 · Repository files and paths.** Write: `gate-g2-decision.md`, register.

**4 · Commands and tools.** `git`, `gh`.

**5 · Expected deliverables.** G2 verdict recorded; PR merged; register current through Day 14.

**6 · Verification.** G2 verdict equals the worst status in its criteria table; no unresolved PARTIAL promoted to PASS; register SHAs match merged commits; PR CI green.

**7 · Acceptance criteria.** PASS/PARTIAL/BLOCKED as defined; only PASS authorizes Phase 3.

**8 · Risks and safety checks.** Do not let the calendar wave anything through; do not merge evidence whose commit does not exist.

**9 · Estimated time.** 1.5 h.

**10 · End-of-day status.** Completed: G2 decision, merge. Pending: Phase 3. Blocked: as found. Evidence: gate file. Commit/PR: merge SHA. Next-day dependency: G2 PASS for Day 15.
## Phase 3 — GitOps verification and rollback (Jan 18–23)

### Day 15 — Mon 18 Jan — GitOps verification part 1, safe-change design, rollback procedure; CKA S7 {#day-15}

<p class="dm">Phase 3 · G2 must be PASS · 2.75 h (2.0 h + CKA 0.75 h) · CKA S7 · Branch <code>docs/jan-gitops-evidence</code></p>

**1 · Primary objective.** Verify the GitOps configuration Argo CD is actually using (source repo, revision, chart path, values, release name, destination, namespace), confirm steady state, choose and justify the one safe Git change, and write the official rollback procedure with its recovery boundary. Run CKA S7.

**2 · Technical tasks.**

1. Config verification: `argocd app get flask-dev` — record source repoURL, targetRevision and resolved synced revision (`status.sync.revision`), path, Helm releaseName and value files, destination server and namespace, project; cross-check each against the decision record. Confirm `argocd app diff flask-dev` is empty and status Synced/Healthy; record.
2. Steady-state proof: `argocd app history flask-dev`; record sync id and revision; note that application health shown by Argo is a health heuristic, not proof of correctness — correctness evidence lives in the verification files.
3. Choose the safe Git change. Primary candidate: `helm/flask-devops-app/values-dev.yaml` → `hpa.maxReplicas: 3 → 4` (revert restores 3). Why it is the safest demonstrable change: it alters exactly one object (the HPA spec), touches no pod template (no rollout, no restart), no storage, no Secret, no ingress host/TLS, no image reference, no selectors; the change and its revert are symmetric; CI requires the dev render snapshot to be regenerated (so the change also exercises the repo's own validation). Record a candidate table with rejected alternatives and reasons: `replicaCount` (no effect while HPA enabled — `replicas` is omitted from the Deployment), ConfigMap-only change (no visible effect until a pod restart — misleading), resource request tweak (triggers a single-replica rollout), image tag (violates Helm fidelity), anything touching storage/selectors (immutable). Confirm `maxReplicas` is 3 in the live HPA and in `values-dev.yaml` before committing to the plan.
4. Write `docs/january-2027/gitops/rollback-procedure.md` (MUST 6): the ordered nine-point procedure (git revert → Argo reconcile of reverted desired state → Deployment state → Service and EndpointSlice state → Flask health → PostgreSQL connectivity → PVC identity and binding → application data preservation → no unexpected deletion/recreation); the exact planned commands at planning level; required pre-change snapshots; the **recovery boundary** section in plain words: Git revert and Argo CD restore desired configuration only — they do not restore database contents, PVC contents or any external state; no schema changes occur in this exercise; a separate persistent-data recovery path exists only via the local `pg_dump` taken before change (untested, explicitly labelled); break-glass back to Helm-only is documented and not routine; `argocd app rollback` rolls the synced revision back in history and is not a data restore; never delete or recreate the PVC.
5. Open `docs/january-2027/gitops/git-change-record.md` with the change ticket (`JAN-GITOPS-CHG-01`), the exact diff to be made, and the pre-sync checklist that Day 16 will follow.
6. CKA S7 (30–45 min): troubleshooting I; log mistakes.

**3 · Repository files and paths.** Write: `gitops/verification.md`, `gitops/rollback-procedure.md`, `gitops/git-change-record.md` (draft). Read: `values-dev.yaml`, `docs/helm/rendered/dev.yaml`, chart templates for HPA.

**4 · Commands and tools.** `PowerShell`: `argocd`, `kubectl`, `helm`, `git`, `gh`.

**5 · Expected deliverables.** Configuration verification record; change decision with rejected alternatives; rollback procedure with recovery boundary; change record opened; CKA S7 logged.

**6 · Verification.** Every config field in the record matches `argocd app get` output; the chosen change names the single field and both files it touches (`values-dev.yaml`, `docs/helm/rendered/dev.yaml`); rollback procedure contains all nine verification points and states what GitOps rollback does not recover.

**7 · Acceptance criteria.** PASS: record, decision and procedure complete. PARTIAL: a config field unexplained (record, resolve before change). BLOCKED: `argocd app diff` not empty at steady state — diagnose drift first; do not introduce a second change on top of unexplained drift.

**8 · Risks and safety checks.** Do not pick a change that triggers a pod rollout to "prove" sync — restart risk on a single replica for no evidence gain; do not describe git revert as data recovery; confirm live `maxReplicas` is really 3 before writing the change.

**9 · Estimated time.** 2.75 h (2.0 h engineering + 0.75 h CKA).

**10 · End-of-day status.** Completed: verification record, rollback procedure, change ticket, CKA S7. Pending: change execution. Blocked: as found. Evidence: config outputs. Commit/PR: branch. Next-day dependency: PASS for the Day 16 change.

### Day 16 — Tue 19 Jan — Controlled safe Git change through manual sync (POS-04) {#day-16}

<p class="dm">Phase 3 · 2.5 h · CKA none · Branch <code>chore/jan-gitops-change-hpa</code> → main</p>

**1 · Primary objective.** Execute ticket `JAN-GITOPS-CHG-01`: change `hpa.maxReplicas` 3→4 in `values-dev.yaml` through a reviewed PR (with regenerated render snapshot so CI passes), observe Argo CD's diff while auto-sync is off, sync manually, and prove only the HPA changed.

**2 · Technical tasks.**

1. Pre-change snapshot: all nine objects' UID/generation; pod list and restart counts; HPA spec; health (`/health`, `pg_isready`); row counts; optional local `pg_dump`. Save `evidence/d16-pre-*.txt`.
2. Branch from `main`: `chore/jan-gitops-change-hpa`. Edit `helm/flask-devops-app/values-dev.yaml`: `hpa.maxReplicas: 3` → `4` (leave everything else byte-identical). Regenerate the committed snapshot in `Bash` (or UTF-8 explicit write from PowerShell): `helm template flask-dev helm/flask-devops-app --namespace dev -f helm/flask-devops-app/values-dev.yaml > docs/helm/rendered/dev.yaml`. Verify `git diff --stat` lists exactly those two files and the diff is one line in values plus the matching line in the snapshot.
3. Run local checks: `helm lint helm/flask-devops-app -f helm/flask-devops-app/values-dev.yaml`; `python scripts/validate_helm_render.py docs/helm/rendered/dev.yaml docs/helm/rendered/prod.yaml`. Commit `chore: raise dev HPA maxReplicas to 4 for GitOps change-control test` (**no** `[skip ci]` — Helm validation must run), push, open PR, confirm the `Helm validation` check passes (the snapshot-diff step is the one that would fail if you forgot the snapshot), self-review, merge; record PR and merge SHA.
4. Observe Argo: `argocd app get flask-dev --refresh` (expect OutOfSync), `argocd app diff flask-dev` → expect exactly one change, the HPA's `spec.maxReplicas` 3→4. Capture `evidence/d16-argocd-diff.txt`. Pre-sync mini-gate: only the expected HPA change; no create/delete; no PVC/Secret/Deployment/pod-template field; record PASS.
5. Manual sync: `argocd app sync flask-dev`; capture output; verify live HPA (`kubectl -n dev get hpa flask-app-hpa -o yaml` shows `maxReplicas: 4`); verify all nine UIDs unchanged, pod UIDs and restart counts unchanged (no rollout), endpoints unchanged, `/health`, `pg_isready`; `argocd app diff flask-dev` empty again.
6. Complete `gitops/git-change-record.md`: ticket, commit SHA, PR, diff observed, sync id, live result, all verification values, PASS/PARTIAL/BLOCKED. Commit evidence; register row (values commit SHA + evidence commit SHA).

**3 · Repository files and paths.** Modify: `helm/flask-devops-app/values-dev.yaml`, `docs/helm/rendered/dev.yaml`. Write: `gitops/git-change-record.md`, `evidence/d16-*`.

**4 · Commands and tools.** `Bash`: `helm template` redirection, `diff`, `git`. `PowerShell`: `helm lint`, `python`, `git`, `gh`, `kubectl`, `argocd`, `curl.exe`.

**5 · Expected deliverables.** Merged change PR with green Helm validation; Argo diff evidence showing the single expected change; manual sync evidence; post-change verification; change record PASS.

**6 · Verification.** Live `maxReplicas` = 4; before/after UID lists identical; pod restart counts unchanged; `argocd app diff` empty; CI green on the PR; register rows complete.

**7 · Acceptance criteria.** PASS: only the HPA changed and everything else held. PARTIAL: an expected side effect (e.g., HPA status/event change) explained. BLOCKED: any unexpected resource changed or the diff contained more than the HPA — stop, do not sync, record; revert the PR if already merged.

**8 · Risks and safety checks.** No `--force`, no extra flags on sync; do not edit the snapshot by hand — always regenerate; do not commit the diff capture with any secret-looking strings; confirm context before sync.

**9 · Estimated time.** 2.5 h.

**10 · End-of-day status.** Completed: change merged and synced; evidence. Pending: revert. Blocked: as found. Evidence: d16 files. Commit/PR: two SHAs. Next-day dependency: a verified change for the revert on Day 17.

### Day 17 — Wed 20 Jan — Git revert, manual reconciliation, recovery verification (REC-01–05); CKA S8 {#day-17}

<p class="dm">Phase 3 · 2.75 h (2.0 h + CKA 0.75 h) · CKA S8 · Branch <code>revert/jan-gitops-change-hpa</code> → main</p>

**1 · Primary objective.** Revert the Day 16 change through a reviewed PR, let Argo show the reverted desired state, sync manually, and prove recovery across the procedure's nine checks — including that data and the PVC were never at risk and nothing was recreated. Run CKA S8.

**2 · Technical tasks.**

1. Pre-revert snapshot: UIDs, pod restart counts, HPA spec, health, row counts — same fields as Day 16.
2. Revert: branch `revert/jan-gitops-change-hpa` from `main`; `git revert <Day 16 commit>` (if the change had landed as a merge commit with multiple parents, use `git revert -m 1 <sha>` and say so in the record; December's history is squashed single-commit PRs, so a plain revert is expected). Result restores `values-dev.yaml` and the snapshot. Commit message `revert: restore dev HPA maxReplicas to 3 after GitOps change-control test` (or git's default revert message kept conventional). Push, PR, CI green, self-review, merge; record PR and merge SHA.
3. Argo: refresh, `argocd app get` (OutOfSync), `argocd app diff` → expect only HPA `spec.maxReplicas` 4→3; capture; mini-gate PASS; `argocd app sync flask-dev`; capture output.
4. Post-revert verification, all nine points: Deployment state (ready, images unchanged); Service and EndpointSlices (selectors unchanged, endpoints non-empty, same addresses); Flask health; PostgreSQL connectivity; PVC identity and binding (uid, volumeName, PV uid unchanged); application data (per-table row counts and db size equal baseline — record the numbers, not "same"); no unexpected resource deleted or recreated (UID comparison table); `argocd app diff` empty; `argocd app get` Synced/Healthy; HPA `maxReplicas: 3`.
5. Complete REC-01–REC-05 rows in `testing/test-results.md` with actual results; write `gitops/rollback-verification.md`, including a "recovery boundary confirmed" paragraph: desired configuration returned to the previous revision; data was never modified by either change (counts identical) so no restore was needed — and this is not evidence that GitOps rollback can recover data.
6. Sanitize, commit, PR update, register row. CKA S8 (30–45 min): troubleshooting II; log mistakes.

**3 · Repository files and paths.** Modify: `helm/flask-devops-app/values-dev.yaml`, `docs/helm/rendered/dev.yaml` (via revert). Write: `gitops/rollback-verification.md`, `testing/test-results.md` rows, `evidence/d17-*`.

**4 · Commands and tools.** `PowerShell`: `git`, `gh`, `kubectl`, `argocd`, `curl.exe`, `psql` via `kubectl exec`.

**5 · Expected deliverables.** Merged revert PR; Argo diff and sync evidence; nine-point recovery verification; REC-01–05 recorded; recovery boundary written; CKA S8 logged.

**6 · Verification.** Live `maxReplicas` = 3; UID table identical across Day 16 and Day 17; PVC and PV identical; health and row counts equal the Day 2 baseline; diff empty; PR CI green.

**7 · Acceptance criteria.** PASS: all nine checks pass and data is provably unchanged. PARTIAL: a check unverifiable for a stated reason. BLOCKED: any identity change, PVC change or data difference — STOP; follow the persistent-data recovery path only as documented; record honestly; G3 blocked.

**8 · Risks and safety checks.** Never `kubectl delete`, never recreate the PVC, no schema statements; do not describe the revert as data recovery; capture evidence before deciding.

**9 · Estimated time.** 2.75 h (2.0 h engineering + 0.75 h CKA).

**10 · End-of-day status.** Completed: revert verified, REC rows, CKA S8. Pending: remaining test matrix. Blocked: as found. Evidence: d17 files. Commit/PR: revert SHA. Next-day dependency: green recovery for the rest of the matrix.

### Day 18 — Thu 21 Jan — Test matrix part 1: positive, regression and isolated negative tests {#day-18}

<p class="dm">Phase 3 · 2.5 h · CKA none</p>

**1 · Primary objective.** Execute and record POS-01–POS-04, REG-01–REG-06, NEG-01, NEG-02 and NEG-04 with actual evidence; every row gets all ten fields.

**2 · Technical tasks.**

1. POS-01: re-render dev with exact identity and run `validate_helm_render.py` against dev + prod renders; record expected inventory and validator result.
2. POS-02: diff `argocd app manifests flask-dev` against the fresh render (strip Argo-server-added metadata; record the comparison method); confirm source, revision, path, value files, release name, destination.
3. POS-03: consolidate Day 12 evidence — reviewed manual sync with safe diff, existing resources intact — cite UIDs.
4. POS-04: consolidate Day 16 evidence — controlled change diff and sync.
5. REG-01–REG-06: consolidate from Day 13, 16, 17 with explicit before/after values each: inventory/UIDs; Service selectors + EndpointSlices; PVC identity/storage class/binding; Secret reference integrity (names/keys only); Flask + PostgreSQL functionality incl. row counts; Argo tracking + Helm release identity (tracking metadata on all nine, `helm list -n dev` and `helm get metadata flask-dev -n dev` still present, revision unchanged, no unexplained diff).
6. NEG-01 (isolated render, no cluster): `helm template flask-dev helm/flask-devops-app -n dev -f helm/flask-devops-app/values-dev.yaml --set image.tag=` → expect the chart's `required` failure (`image.tag must be set - pin an explicit version`); capture exit code and stderr; prove live untouched by UID re-list before/after (identical). Record PASS.
7. NEG-02 (isolated API validation, no persistence): write a temporary malformed manifest outside the repo (for example an `apps/v1` Deployment with no `spec.selector`); run `kubectl apply --dry-run=server -f <temp>`; expect API validation rejection; confirm nothing persisted (list deployments/pods unchanged); note in the record that server dry-run sends the object for validation but never stores it.
8. NEG-04 (isolated render, no secret values): `helm template flask-dev helm/flask-devops-app -n dev -f helm/flask-devops-app/values-dev.yaml --set existingSecret=flask-app-secret-typo` → parse `secretKeyRef` names and compare against live Secret names (`kubectl -n dev get secret -o custom-columns=NAME:.metadata.name --no-headers`); expect the mismatch (`flask-app-secret-typo` absent) flagged; confirm no secret data was read or written anywhere.
9. Fill every row's fields (ID, objective, preconditions, procedure, expected, actual, evidence location, status, failure details, follow-up). Commit + register.

**3 · Repository files and paths.** Write: `testing/test-results.md` (rows), `evidence/d18-*`.

**4 · Commands and tools.** `PowerShell`: `helm`, `python`, `kubectl` (dry-run only), `argocd`, `git`.

**5 · Expected deliverables.** 13 test rows complete with evidence: POS-01–04, REG-01–06, NEG-01, NEG-02, NEG-04.

**6 · Verification.** No row is PASS without an observed result and a file path; negative tests show the failure and the untouched live state; Secret values never appear in output.

**7 · Acceptance criteria.** PASS: all listed tests executed and recorded honestly (a test may be FAIL — that is recorded, not hidden). PARTIAL: a test blocked by environment with reason. BLOCKED: a MUST test failing — Go to G3 blocked; fix or document.

**8 · Risks and safety checks.** Negative tests never touch the live cluster with invalid configuration except `--dry-run=server`; never delete or corrupt anything; never print Secret data; temp files not committed.

**9 · Estimated time.** 2.5 h.

**10 · End-of-day status.** Completed: test rows. Pending: NEG-03, limitations. Blocked: as found. Evidence: d18 files. Commit/PR: branch. Next-day dependency: matrix completeness for G3.

### Day 19 — Fri 22 Jan — Test matrix part 2: NEG-03, limitations, G3 readiness; CKA S9 {#day-19}

<p class="dm">Phase 3 · 2.5 h (1.75 h + CKA 0.75 h) · CKA S9</p>

**1 · Primary objective.** Complete NEG-03 without executing anything, finalize every test status, write known limitations and recovery boundaries, and confirm G3 evidence is complete. Run CKA S9.

**2 · Technical tasks.**

1. NEG-03 (simulated deletion in a reviewed diff, never executed): render to a temp file with `--set hpa.enabled=false` (override only; **do not** edit `values-dev.yaml`, do not commit, do not apply, do not sync). Compare the 8-object render against the 9 live objects → the diff shows `flask-app-hpa` would drop out of the desired set. Run the pre-sync gate rule against it: the gate's condition "no resource may disappear from the desired set" triggers BLOCK — record the gate's block decision. Record the nuance truthfully: with `Prune=false` Argo would leave the HPA stranded rather than delete it, which is itself an unacceptable orphaned-resource outcome; the gate blocks either way. Capture evidence (`evidence/d19-neg03-*.txt`); confirm live objects unchanged (HPA still present, UID same).
2. Verify all 19 test IDs have a final status, evidence path, failure details and follow-up where needed; summary counts by category.
3. Write `docs/january-2027/known-limitations.md`: single-author review (no independent reviewer for any PR); local kind lab, dev-mode Vault untouched and out of scope; no database backup/restore rehearsal (the local `pg_dump` is untested); no HPA load test (configuration only); no Argo Rollouts; negative tests are render/validation-level only, not fault injection; evidence captures local-only; Argo CD admin credential handling (password never recorded); anything else observed during the month.
4. Confirm G3 criteria list is answerable from files (controlled change, sync evidence, revert, recovery verification, PVC preservation, DB/app integrity, complete matrix).
5. Commit; register. CKA S9 (30–45 min): cluster maintenance; log mistakes.

**3 · Repository files and paths.** Write: `testing/test-results.md` (NEG-03 + summary), `known-limitations.md`, `evidence/d19-*`.

**4 · Commands and tools.** `PowerShell`: `helm template --set`, `diff`/`Compare-Object`, `kubectl get` (read-only), `git`, `gh`.

**5 · Expected deliverables.** NEG-03 recorded PASS with gate block evidence; complete matrix summary; known limitations.

**6 · Verification.** NEG-03 evidence shows no cluster write; live HPA unchanged; all 19 rows final; limitations match what was actually observed (no generic list).

**7 · Acceptance criteria.** PASS: all 19 tests recorded and limitations written. PARTIAL/BLOCKED per failing tests; any MUST-level FAIL blocks G3.

**8 · Risks and safety checks.** Do not execute the simulated deletion; do not commit the override file; do not let a passing sync tempt you to test pruning on live.

**9 · Estimated time.** 2.5 h (1.75 h engineering + 0.75 h CKA).

**10 · End-of-day status.** Completed: matrix complete, limitations, CKA S9. Pending: gate. Blocked: as found. Evidence: d19 files. Commit/PR: branch. Next-day dependency: G3 decision.

### Day 20 — Sat 23 Jan — Gate G3 decision, Phase 3 closure and buffer {#day-20}

<p class="dm">Phase 3 · G3 closes · 1.5 h · CKA none · Branch <code>docs/jan-gitops-evidence</code></p>

**1 · Primary objective.** Formally decide G3 from evidence, merge the Phase 3 PR, and close Phase 3 cleanly or record the blocker. Buffer for anything that slipped earlier in the week.

**2 · Technical tasks.**

1. Write `docs/january-2027/gate-g3-decision.md`: criteria table (controlled GitOps change, manual sync evidence, configuration revert, recovery verification, PVC preservation, database/application integrity, complete 19-case test matrix) each with status and evidence path; overall verdict; list of any FAIL/WARN items and whether they block Phase 4 final acceptance.
2. Verify register rows for every Phase 3 merge (change PR, revert PR, evidence PRs) with SHAs and evidence paths.
3. Merge `docs/jan-gitops-evidence` after self-review; check CI; register row.
4. Buffer: finish any leftover evidence or mark it explicitly PENDING/BLOCKED; do not start Phase 4 today.

**3 · Repository files and paths.** Write: `gate-g3-decision.md`, register.

**4 · Commands and tools.** `git`, `gh`.

**5 · Expected deliverables.** G3 verdict recorded; PR merged; register current through Day 20.

**6 · Verification.** Verdict equals the worst criterion status; every test ID cited; PR CI green.

**7 · Acceptance criteria.** PASS/PARTIAL/BLOCKED as defined; Phase 4 final acceptance cannot present as complete with G3 not PASS.

**8 · Risks and safety checks.** No scope additions; do not call a FAIL a PASS because the audit is near; record what remains.

**9 · Estimated time.** 1.5 h.

**10 · End-of-day status.** Completed: G3 decision, merge. Pending: Phase 4. Blocked: as found. Evidence: gate file. Commit/PR: merge SHA. Next-day dependency: G3 status for Phase 4.

## Phase 4 — Final evidence, professional profile and January acceptance (Jan 25–30)

### Day 21 — Mon 25 Jan — Resume v1: inputs, evidence bullets, ATS draft, validation; CKA S10 {#day-21}

<p class="dm">Phase 4 · 2.75 h (2.0 h + CKA 0.75 h) · CKA S10 · Resume file kept outside the public repo</p>

**1 · Primary objective.** Produce the first complete one-page ATS resume draft built only from verified evidence, starting by collecting the inputs only Tanay has, and validate the PDF mechanically. Run CKA S10.

**2 · Technical tasks.**

1. Ask Tanay for the inputs that cannot be derived: LinkedIn profile URL; education line (degree, institution, graduation year); target role titles and locations; how to word CKA status (e.g., "CKA in preparation — exam booked" only if true; otherwise omit); phone/email to include (or omit). Record answers in the profile notes; don't put contact details into any public repo file.
2. Evidence inventory: read `terraform-lab` and `flask-docker-app` READMEs and record factual technology/scale facts; for the capstone use only verified facts from `docs/january-2027/` (chart 0.4.0, nine-resource dev stack, Helm fidelity, Argo CD manual-sync adoption with pre/post UID equivalence, controlled change and revert verified, 19-case test matrix results, December 15-gate exit state 12/15 r2 as a historical fact). No metrics that are not evidence counts; no "improved", "reduced", "saved" without a measured basis.
3. Draft single-column, ATS-safe resume (Markdown or docx source): Contact (GitHub, LinkedIn, portfolio `https://www.foliov.com/u/tanayjain` after confirming it loads), Summary (Cloud/DevOps direction, honest level), Skills (grouped, only things demonstrably used), Projects (three: Kubernetes Failure Engineering Capstone; Terraform IaC Platform — `terraform-lab`; Flask + PostgreSQL CI/CD on AWS — `flask-docker-app`), Education, Certifications only if confirmed. Each project 3–4 bullets pairing technology with the verified thing done.
4. Export PDF; validate: extract text (`pdftotext -layout`), check reading order, check every link (spot-check with `curl -I` or the browser), dates and consistency, spelling, confirm exactly one page (`pdfinfo`), confirm no important text exists only as an image. Fix and re-export once.
5. Write `docs/january-2027/profile/resume-validation.md`: the validation checklist with results, the resume version, and a claim-to-evidence map (each bullet → evidence file). No contact details or personal identifiers inside the repo file.
6. CKA S10 (30–45 min): RBAC and ServiceAccounts; log mistakes.

**3 · Repository files and paths.** Write: `profile/resume-validation.md`. Resume source and PDF live in a private local folder, not in the repo.

**4 · Commands and tools.** Document editor + PDF export; `pdftotext`, `pdfinfo` (or equivalent) in `Bash`/WSL; `curl.exe`; `git`, `gh`.

**5 · Expected deliverables.** Resume draft PDF; validation record; claim-to-evidence map; CKA S10 logged.

**6 · Verification.** Text extraction shows all sections in correct order; page count 1; links resolve; every bullet has an evidence line; no invented number.

**7 · Acceptance criteria.** PASS: draft + validation record complete. PARTIAL: missing Tanay input forces an omission (record which and why). BLOCKED: an input the day cannot proceed without (e.g., no way to produce a PDF) — fallback asks for the input and continues with the rest.

**8 · Risks and safety checks.** No invented employers, certifications, metrics or production claims; do not label the capstone "production"; keep PII out of the public repo; portfolio link only after it loads.

**9 · Estimated time.** 2.75 h (2.0 h engineering + 0.75 h CKA).

**10 · End-of-day status.** Completed: draft, validation record, CKA S10. Pending: fixes. Blocked: inputs. Evidence: validation file. Commit/PR: branch. Next-day dependency: validation findings for Day 22.

### Day 22 — Tue 26 Jan — Resume v2: fix findings, final one-page PDF {#day-22}

<p class="dm">Phase 4 · 2.0 h · CKA none</p>

**1 · Primary objective.** Correct every validation finding from Day 21, re-export the PDF, and complete the validation checklist as PASS on the final file — genuinely one page, text-extractable, links working, dates consistent, spelling clean.

**2 · Technical tasks.**

1. Apply fixes from the validation record: reading order (columns removed if any), broken or non-working links (verify each opens the intended profile/repo), date formatting consistency, tense consistency, one-page fit without shrinking type below readable size (keep body ≥ 10 pt).
2. Interview-defence pass: for each bullet ask "what evidence file proves this, and what would I say if asked 'how'?" Anything not answerable is rewritten to the evidence or removed.
3. Re-export final PDF (clear file name, e.g., `Tanay Jain — Cloud DevOps Engineer — Resume.pdf`), re-run all checks, update `profile/resume-validation.md` with final results and file hash (hash only — the PDF stays private).
4. Commit validation record; register.

**3 · Repository files and paths.** Write: `profile/resume-validation.md` final. Resume PDF remains private.

**4 · Commands and tools.** Editor + PDF export; `pdftotext`, `pdfinfo`, `sha256sum`/`Get-FileHash`; `git`.

**5 · Expected deliverables.** Final one-page resume PDF; validation checklist all PASS; claim map complete.

**6 · Verification.** `pdfinfo` page count 1; extracted text contains every section and link text; every link returns the intended target; spell-check clean; hash recorded.

**7 · Acceptance criteria.** PASS: all validation checks pass on the final file. PARTIAL: cosmetic issue documented. BLOCKED: cannot meet one page without cutting essential content — choose content priority and record; do not shrink to unreadable.

**8 · Risks and safety checks.** Do not add claims to fill space; keep ATS-friendly text (no tables/graphics carrying text); don't commit PII.

**9 · Estimated time.** 2.0 h.

**10 · End-of-day status.** Completed: final resume, validation PASS. Pending: profiles. Blocked: as found. Evidence: validation file. Commit/PR: branch. Next-day dependency: verified claim list for LinkedIn.

### Day 23 — Wed 27 Jan — LinkedIn update and CKA S11 {#day-23}

<p class="dm">Phase 4 · 2.25 h (1.5 h + CKA 0.75 h) · CKA S11</p>

**1 · Primary objective.** Update LinkedIn from the verified claim map: headline, About, skills, and the capstone project entry with repository link — no production claims, no unsupported numbers. Run CKA S11.

**2 · Technical tasks.**

1. Headline: Cloud/DevOps direction using only real skills (e.g., Kubernetes, Helm, GitOps with Argo CD, AWS OIDC, Terraform — adjust to what the evidence supports).
2. About: three short paragraphs — what you build, the capstone's verified specifics (Flask + PostgreSQL on kind, Helm, Argo CD manual-sync adoption with rollback evidence, fail-closed DevSecOps CI), and what you are looking for. No "production-grade" claims; say "local engineering lab".
3. Skills: add/confirm only skills you can defend (Kubernetes, Helm, Argo CD, GitOps, Docker, GitHub Actions, AWS OIDC/ECR, Terraform, Trivy, Cosign, Vault, Linux).
4. Projects/Featured: add the capstone with repository link and a description that matches the README; mention the December evidence and the January GitOps evidence honestly (in progress until the acceptance report exists; do not claim it before Day 26).
5. Write `docs/january-2027/profile/linkedin-update-record.md`: each change, and the evidence behind each claim (no personal identifiers).
6. CKA S11 (30–45 min): timed mixed lab (6–8 short tasks in 30–40 min); log mistakes and timings.

**3 · Repository files and paths.** Write: `profile/linkedin-update-record.md`.

**4 · Commands and tools.** LinkedIn UI; `git`, `gh`.

**5 · Expected deliverables.** LinkedIn updated; update record with claim-to-evidence mapping; CKA S11 logged.

**6 · Verification.** Every claim in the new copy maps to an evidence file or repo file; links open the right place; no unsupported metric.

**7 · Acceptance criteria.** PASS: profile updated and record written. PARTIAL: some field couldn't be changed (record). BLOCKED: login/2FA prevents access — record and hand to Tanay; not a blocker for the month.

**8 · Risks and safety checks.** Do not overstate; do not claim the capstone is production; don't post the acceptance result before Day 26.

**9 · Estimated time.** 2.25 h (1.5 h engineering + 0.75 h CKA).

**10 · End-of-day status.** Completed: LinkedIn update, record. Pending: GitHub. Blocked: as found. Evidence: record file. Commit/PR: branch. Next-day dependency: none for GitHub.

### Day 24 — Thu 28 Jan — GitHub presentation: README accuracy, discoverability, pins {#day-24}

<p class="dm">Phase 4 · 1.5 h · CKA none · Branch <code>docs/jan-readme-profile</code> → main</p>

**1 · Primary objective.** Bring the repository presentation in line with reality: correct the README roadmap to show the actual January scope and results, link the January evidence index, check description/topics, keep the honest-limitations section true, and update the profile repo and pinned repositories.

**2 · Technical tasks.**

1. Branch `docs/jan-readme-profile` from `main`. Edit `README.md`: add a January evidence index link (`docs/january-2027/README.md`); replace the "Roadmap (January)" list with what January actually delivered (Helm fidelity verification, safe Argo CD adoption of `dev`, measured GitOps change and revert, evidence package) and a clearly labelled "Next (not started)" list for the deferred items (Terraform module, digest deployment, admission verification, ECR pull credentials, pytest) — nothing implied as done. Confirm the "Scope & honest limitations" section still matches reality (update the CI-to-cluster boundary sentence only to the extent January evidence supports it; still say the lab is not production-deployed and images are not yet ECR-digest deployments unless a change did that — it didn't).
2. Review the repository description on GitHub: it already says "Local engineering lab; not production-deployed" — change only if inaccurate; check topics (add `gitops`, `argocd` only if actually used — yes from Day 12).
3. Profile repo `tanayjdev/tanayjdev`: check bio/repo list consistency (same project descriptions as README), no overclaim; update if needed.
4. Pin the three strongest repositories on the GitHub profile (UI step): `k8s-flask-devops-capstone`, `terraform-lab`, `flask-docker-app` — record which and why.
5. Verify every link added; commit with `docs: align README with January scope and link evidence index [skip ci]`; PR; CI green; merge; record PR and SHA; write `profile/github-update-record.md`; register row.

**3 · Repository files and paths.** Modify: `README.md`. Write: `profile/github-update-record.md`.

**4 · Commands and tools.** `git`, `gh`; GitHub web UI for topics/pins/profile.

**5 · Expected deliverables.** README accurate and linked; profile and pins updated; record with exact changes and merge SHA.

**6 · Verification.** README roadmap matches the acceptance report status at the time; no statement claims an unverified result; every link resolves; PR CI green.

**7 · Acceptance criteria.** PASS: README merged, profile/pins updated, record written. PARTIAL: UI action not possible (record). BLOCKED: none likely.

**8 · Risks and safety checks.** Do not describe the project as a production platform; do not claim ECR-digest deployment or admission verification (not done); don't rewrite December evidence; `[skip ci]` on docs-only change.

**9 · Estimated time.** 1.5 h.

**10 · End-of-day status.** Completed: README PR, record. Pending: final consolidation. Blocked: as found. Evidence: update record, PR SHA. Commit/PR: merge SHA. Next-day dependency: final evidence consolidation.

### Day 25 — Fri 29 Jan — Final evidence consolidation, staleness re-checks, G4 review; CKA S12 {#day-25}

<p class="dm">Phase 4 · 2.5 h (1.75 h + CKA 0.75 h) · CKA S12 · Branch <code>docs/jan-final-acceptance</code></p>

**1 · Primary objective.** Consolidate the January evidence package index, re-check anything stale against current `main`, run the G4 review, and draft the final acceptance report and scorecard. Run CKA S12.

**2 · Technical tasks.**

1. Complete `docs/january-2027/README.md`: every MUST 10 deliverable mapped to its file or an explicit status; one-line description per file; note the evidence commit for each major file.
2. Staleness re-check at current `main` SHA: `git status` clean; fresh `helm template` vs `docs/helm/rendered/dev.yaml` (diff empty); `python scripts/validate_helm_render.py` on fresh renders; `scripts/check-docs.py` if it runs in this context (record if not); secret-pattern scan over files added since Day 1 (`scripts/scan-for-secrets.sh` — read its usage first; record result); verify the register lists every merge SHA present in `git log` since the baseline.
3. G4 review: table of every MUST acceptance gate from the scorecard; verdict per gate; because the final acceptance report and audit are still open, the honest expected verdict is "not yet authorized — pending G5"; if everything is indeed PASS by this point, record "eligible, deferred: no remaining January window without compressing closure; implementation February at earliest". Either way, Stretch 1 is not started.
4. Draft `docs/january-2027/final-acceptance-report.md`: summary, what was done, deliverables table (applies to MUST 10 list), scorecard with statuses, test summary, known limitations reference, deferred items list, evidence register pointer. Mark draft status until Day 26 audit.
5. CKA S12 (30–45 min): mini mock; review the error log from S1–S11; list two weak areas for February.
6. Commit; PR; register.

**3 · Repository files and paths.** Write: `docs/january-2027/README.md` (complete), `final-acceptance-report.md` (draft), register.

**4 · Commands and tools.** `PowerShell`/`Bash`: `helm`, `python`, `git`, `gh`, secret scan script.

**5 · Expected deliverables.** Complete index; re-check results; G4 verdict; draft acceptance report; CKA S12 logged.

**6 · Verification.** Every MUST 10 deliverable has a file or a stated status; re-check results recorded with the commit they ran at; G4 verdict consistent with scorecard.

**7 · Acceptance criteria.** PASS: index + draft + checks complete. PARTIAL: a re-check item cannot run — say why. BLOCKED: a re-check fails (stale evidence or a secrets finding) — record; fix only by truthful update/re-run, not by editing evidence.

**8 · Risks and safety checks.** Do not mark anything PASS that wasn't re-verified at current main; do not delete stale evidence — mark stale and re-run; keep secret scan findings out of public text except the pass/fail summary.

**9 · Estimated time.** 2.5 h (1.75 h engineering + 0.75 h CKA).

**10 · End-of-day status.** Completed: index, re-checks, G4 note, report draft, CKA S12. Pending: final audit. Blocked: as found. Evidence: checks outputs. Commit/PR: branch. Next-day dependency: audit inputs ready.

### Day 26 — Sat 30 Jan — Final audit and January closure {#day-26}

<p class="dm">Phase 4 · G5 closes · 2.0 h · CKA none · Branch <code>docs/jan-final-acceptance</code> · No implementation today</p>

**1 · Primary objective.** Audit the finished month as a sceptical reviewer would, populate the scorecard strictly from what is verifiable at the final commit, publish the final acceptance report, merge, and tag `january-2027-final`. Nothing new is built today; any gap found is recorded, not patched.

**2 · Technical tasks.**

1. Fresh-clone check (or clean checkout at `main`): confirm final SHA; replay `helm lint` + fresh `helm template` diff against committed snapshots (empty); `python scripts/validate_helm_render.py`; documentation checks; verify each evidence link in the index resolves to a file; verify test summary counts match individual rows; verify register covers every merge since baseline (compare with `git log --oneline`).
2. Evidence integrity: write `docs/january-2027/SHA256SUMS` over the January evidence files (mirroring December convention); verify `sha256sum -c` passes; record.
3. Populate the 34-row scorecard in `final-acceptance-report.md` with the allowed vocabulary (PASS / PARTIAL / BLOCKED / NOT VERIFIED / NOT STARTED) and an evidence pointer per row. Rules: no PASS from intention or from a document describing an action; a PARTIAL/BLOCKED is stated as such; Stretch 1 = deferred; CKA = sessions tracked (12/12 done → PASS as "tracked", not a certification claim); GitHub/LinkedIn rows cite the update records; "Production safety" cites no prod changes.
4. Set the report status to final; merge PR after self-review; check CI; record register row.
5. Tag: annotated tag `january-2027-final` on the final commit (`git tag -a january-2027-final -m "January 2027 final acceptance"`), push tag, verify with `git ls-remote --tags`, record tag target SHA in the register and report. If any post-merge commit changes the SHA, tag the true final commit and say so.
6. Close with the day's status block and a plain list of what remains open (deferred items, known limitations).

**3 · Repository files and paths.** Write: `final-acceptance-report.md` final, `SHA256SUMS`, register final rows.

**4 · Commands and tools.** `Bash`/`PowerShell`: `git`, `gh`, `helm`, `python`, `sha256sum`/`Get-FileHash`, `git tag`, `git ls-remote`.

**5 · Expected deliverables.** Final acceptance report with populated scorecard; `SHA256SUMS`; merged PR; `january-2027-final` tag; register complete through the tag.

**6 · Verification.** `sha256sum -c` passes; tag resolves to the final commit; register has every merge; scorecard counts reconcile with test results and evidence files; no row claims more than the evidence shows.

**7 · Acceptance criteria.** PASS: report + tag published with an honest scorecard. PARTIAL/BLOCKED items in the scorecard are allowed — the report is still PASS as an audit if it reports truthfully. Do not award the month a clean sweep by lowering the bar.

**8 · Risks and safety checks.** No new implementation today; do not edit old evidence to fit the report; don't create the tag before the report is merged and the SHA is final.

**9 · Estimated time.** 2.0 h.

**10 · End-of-day status.** Completed: report, tag, register. Pending: deferred items list. Blocked: as recorded in the scorecard. Evidence: report + tag SHA. Commit/PR: final SHA and tag. Next-day dependency: Jan 31 is strict rest — nothing.

### Day 27 — Sun 31 Jan — Strict rest {#day-27}

<p class="dm">Rest day · no mandatory engineering, CKA, resume or profile tasks · no status block required</p>

No work is scheduled. The month closed on Day 26 (Jan 30). If anything is still open, it is listed in the final acceptance report as blocked, deferred or not started — not quietly worked on today.
## Test matrix — 19 cases

Every case gets its own record in `docs/january-2027/testing/test-results.md` with these fields: **Test ID · Objective · Preconditions · Procedure · Expected result · Actual result · Evidence location · Status · Failure details · Follow-up action.** A test is PASS only when its expected result was observed and an evidence file exists at the commit recorded. Negative tests never run against the live cluster in a destructive way: NEG-01, NEG-03 and NEG-04 are client-side renders or static checks, NEG-02 is an API server dry-run that stores nothing.

| ID | Category | Test and procedure (condensed) | Expected result | Day | Evidence path |
| --- | --- | --- | --- | --- | --- |
| POS-01 | Positive | `helm template flask-dev helm/flask-devops-app -n dev -f values-dev.yaml`; run `validate_helm_render.py` against dev + prod renders | 9-object inventory (SA, ConfigMap, PVC, 2 Services, 2 Deployments, Ingress, HPA); validator exit 0; no Secret | D5, D18 | `evidence/d04-dev-rendered.yaml`, `evidence/d18-pos01.txt` |
| POS-02 | Positive | Compare `argocd app manifests flask-dev` with the Day 4 render after stripping Argo-added metadata; confirm source, revision, path, value files, release name, destination | Identical rendered configuration; correct source and values; 9 objects | D13, D18 | `verification/gitops-render-parity.md` |
| POS-03 | Positive | Reviewed manual sync of the adoption diff (Day 11–12) with safety settings off | Existing nine resources remain intact (identical UIDs); only expected metadata applied; app healthy | D12 | `argocd/pre-sync-review.md`, `argocd/sync-evidence.md` |
| POS-04 | Positive | Controlled safe Git change (HPA `maxReplicas` 3→4 via PR, snapshot regenerated) → Argo diff → manual sync | One HPA change synced; nothing else differs; no pod rollout; app healthy | D16 | `gitops/git-change-record.md` |
| NEG-01 | Negative | Isolated render with an invalid Helm value: `--set image.tag=` | Chart `required` fails ("image.tag must be set"); no cluster contact; live objects unchanged | D18 | `evidence/d18-neg01.txt` |
| NEG-02 | Negative | Isolated invalid manifest validated by `kubectl apply --dry-run=server` (missing selector Deployment, temp file outside repo) | API validation rejects; nothing persisted; live unchanged | D18 | `evidence/d18-neg02.txt` |
| NEG-03 | Negative | Simulated removal in a reviewed diff **without executing**: temp render with `--set hpa.enabled=false` → 8-object desired set vs 9 live; run pre-sync gate rule | Gate blocks the sync (a resource would disappear from the desired set); note `Prune=false` would strand the HPA rather than delete it — still unacceptable; nothing applied | D19 | `evidence/d19-neg03-*.txt` |
| NEG-04 | Negative | Isolated render with wrong Secret reference: `--set existingSecret=flask-app-secret-typo`; static compare against live Secret names | Mismatch identified (`flask-app-secret-typo` not present); no Secret values read or exposed | D18 | `evidence/d18-neg04.txt` |
| REG-01 | Regression | Pre- vs post-adoption resource inventory: UID, generation, object list | Same nine objects, identical UIDs; no loss or recreation | D13, D18 | `verification/resource-inventory.md` |
| REG-02 | Regression | Service selectors and EndpointSlices (flask-app-svc, postgres-svc) | Selectors unchanged (`app: flask-app`, `app: postgres`); endpoints non-empty; EndpointSlices match | D13, D18 | `verification/app-health.md` |
| REG-03 | Regression | PVC identity, storage class, binding: uid, volumeName, PV uid, capacity, access mode (before adoption, after adoption, after revert) | Unchanged throughout; `postgres-pvc` Bound to the same PV; 500Mi, `standard` | D13, D17 | `verification/pvc-preservation.md` |
| REG-04 | Regression | Secret reference integrity: `flask-app-secret` (DB_USER, DB_PASSWORD), `postgres-secret` (POSTGRES_PASSWORD), `flask-tls-cert` — names and keys only | References intact; secrets exist; keys exist; no values recorded | D13, D18 | `verification/secret-reference-integrity.md` |
| REG-05 | Regression | Flask `/health` via port-forward and Ingress; PostgreSQL `pg_isready`, `SELECT version()`, per-table row counts, db size vs baseline | Health 200; DB reachable; row counts and size equal the Day 2 baseline | D13, D17 | `verification/app-health.md`, `verification/postgres-health.md` |
| REG-06 | Regression | Argo tracking metadata on all nine; `helm list -n dev`, `helm get metadata flask-dev -n dev`; `argocd app diff` | Tracking present per recorded method; Helm release metadata still present, revision unchanged; no unexplained diff; no ownership conflict | D13, D17 | `verification/post-adoption-verification.md` |
| REC-01 | Recovery | `git revert` of the Day 16 commit, PR merged to `main` | Desired configuration returns to previous revision (values + snapshot at `maxReplicas: 3`) | D17 | `gitops/rollback-verification.md` |
| REC-02 | Recovery | Manual sync of the reverted state | Live HPA returns to `maxReplicas: 3`; no other object changes | D17 | `gitops/rollback-verification.md` |
| REC-03 | Recovery | PVC check after revert | Identity, volumeName, PV uid and binding unchanged | D17 | `gitops/rollback-verification.md` |
| REC-04 | Recovery | Application and database after revert | `/health` 200, `pg_isready`, row counts and db size equal baseline | D17 | `gitops/rollback-verification.md` |
| REC-05 | Recovery | Secret references after recovery; secret-pattern scan of evidence | References valid; no secret values present anywhere in evidence | D17, D25 | `verification/secret-reference-integrity.md`, scan output |

Summary of planned status at the start of the month: 19 `NOT RUN`. The only allowed end-of-month outcomes per row are `PASS`, `PARTIAL`, `BLOCKED` or `NOT RUN` (with reason recorded in the report).

## Git change control

**Branch and PR plan.** Every January change lands through its own branch and PR; nothing is committed to `main` directly. One branch = one logical change; docs-only commits carry `[skip ci]` as December did; any change under `helm/` must run Helm validation and keep `docs/helm/rendered/*.yaml` current.

| # | Branch | PR / commit intent | Day | Gate / tests served |
| --- | --- | --- | --- | --- |
| 1 | `docs/jan-2027-plan` | Plan, scope decision record, evidence skeleton | D1 | G0 |
| 2 | `docs/jan-2027-baseline` | Baseline report + evidence | D2 | G0 |
| 3 | `docs/jan-compat-matrix` | Environment compatibility matrix (draft Day 3 → final Day 7) | D3–D7 | G1 |
| 4 | `docs/jan-helm-fidelity` | Helm fidelity report, ownership analysis, Argo pin record, headroom | D4–D7 | G1, POS-01 |
| 5 | `feat/jan-argocd-adoption` | Application manifest `gitops/argocd/flask-dev-application.yaml` | D11 | G2, Step 6 |
| 6 | `docs/jan-argocd-adoption-evidence` | Installation evidence, decision record, pre-sync review, sync evidence, post-adoption verification, gate G2 | D9–D14 | G2, POS-02/03, REG-01..06 |
| 7 | `chore/jan-gitops-change-hpa` | `chore: raise dev HPA maxReplicas to 4 for GitOps change-control test` (+ snapshot) | D16 | POS-04 |
| 8 | `revert/jan-gitops-change-hpa` | `revert: restore dev HPA maxReplicas to 3 after GitOps change-control test` (+ snapshot) | D17 | REC-01..05 |
| 9 | `docs/jan-gitops-evidence` | Verification record, rollback procedure, change record, test matrix/results, known limitations, gate G3 | D15–D20 | G3 |
| 10 | `docs/jan-readme-profile` | README accuracy and January evidence index | D24 | MUST 9 |
| 11 | `docs/jan-final-acceptance` | Evidence index complete, final acceptance report, `SHA256SUMS`, register final | D25–D26 | G4, G5, tag |

**Commit message style (Conventional Commits, real examples from this plan):** `docs: add January 2027 execution plan and scope decision record [skip ci]` · `docs: record January baseline and cluster inventory [skip ci]` · `docs: add environment compatibility matrix [skip ci]` · `feat: add development Argo CD application (manual sync, prune disabled)` · `docs: record Argo CD adoption decision and pre-sync review [skip ci]` · `docs: add GitOps rollback procedure and recovery verification [skip ci]` · `chore: raise dev HPA maxReplicas to 4 for GitOps change-control test` · `revert: restore dev HPA maxReplicas to 3 after GitOps change-control test` · `docs: align README with January scope and link evidence index [skip ci]` · `docs: publish January final acceptance report [skip ci]`. Vague messages (`update`, `changes`, `final`) are not used.

**PR review recorded in each PR (or in `gitops/git-change-record.md` for the two Helm PRs):** complete diff reviewed; CI checks listed with status; no unintended files; no secret exposure (pattern scan run); accepted against named gate/test IDs; reviewer line — "self-reviewed; independent human review unavailable", never an invented approval.

**Commit-to-evidence register** — `docs/january-2027/commit-evidence-register.md`, updated at every merge. One row per significant change:

| Date | Branch | PR | Commit SHA | Message | Files changed | Gate | Test IDs | Evidence file paths | Verification result | Merge status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2027-01-01 | docs/jan-2027-plan | #… | `<sha>` | `docs: add January 2027 execution plan and scope decision record [skip ci]` | `docs/january-2027/…` | G0 | — | `scope-decision-record.md` | PASS | merged |

Rules: evidence identifies the exact commit it verifies; if a later change invalidates earlier evidence, the evidence file is marked stale (line at the top) and the check re-run; a test never claims to validate a commit it did not run against; the final row records the `january-2027-final` tag target SHA.

## January evidence package layout

`docs/january-2027/` — new directory; the name and structure mirror `docs/december-2026/`. Paths marked † are proposals to confirm against repo conventions on Day 1; everything else is named by your prompt.

```text
docs/january-2027/
  README.md                          # index: every deliverable → file → status
  execution-plan.md                  # this plan (optional commit; say so in README)
  scope-decision-record.md           # C3: v2.0 plan of record; deferred README/handoff items
  baseline/
    january-baseline.md              # Day 2: repo, cluster, release, values, inventory, storage, health, secrets, headroom
  environment-compatibility-matrix.md # MUST 3, named by your prompt
  helm-fidelity/
    helm-fidelity-report.md          # MUST 2: identity, values, render, diff classification, verdict
    ownership-analysis.md †          # field managers, Helm metadata, tracking-method prediction
  argocd/
    pin-record.md †                  # Argo CD version, URL, sha256, source citations
    installation-plan.md †           # Day 8 prep (what is applied, rollback scope)
    installation-evidence.md †       # Day 9: pods, version, CRD/API, tracking method
    adoption-decision-record.md †    # Step 5: Option A / B / BLOCKED with all nine required items
    pre-sync-review.md †             # Step 7: argocd app diff, resource actions, STOP checklist, sign-off
    sync-evidence.md †               # Step 8: sync output, what changed, UID table
    architecture.md †                # Argo CD in kind, Application spec, safety settings, boundaries
  verification/
    post-adoption-verification.md †  # Step 9 checklist results
    resource-inventory.md †          # REG-01
    app-health.md †                  # REG-02, REG-05 (Flask, endpoints, EndpointSlices, ingress)
    postgres-health.md †             # REG-05 (pg checks, row counts, db size)
    pvc-preservation.md †            # REG-03
    secret-reference-integrity.md †  # REG-04
    gitops-render-parity.md †        # POS-02
  gitops/
    verification.md †                # MUST 5: config + steady state
    git-change-record.md †           # JAN-GITOPS-CHG-01: ticket, commits, diff, sync, result
    rollback-procedure.md †          # MUST 6: nine-point procedure + recovery boundary
    rollback-verification.md †       # REC-01..05: post-revert evidence
  testing/
    test-matrix.md                   # 19 cases (Day 8)
    test-results.md                  # actual results, ten fields per test
  profile/
    resume-validation.md †           # validation checklist + claim→evidence map (no PII)
    linkedin-update-record.md †      # claims ↔ evidence
    github-update-record.md †        # README/profile/pin changes with SHA
  gate-g1-decision.md †              # G1
  gate-g2-decision.md †              # G2
  gate-g3-decision.md †              # G3
  known-limitations.md †             # limitations + recovery boundaries summary
  commit-evidence-register.md †      # the register
  final-acceptance-report.md †       # must 10: report + 34-row scorecard + deferred list
  SHA256SUMS †                       # checksums of January evidence files (December convention)
  evidence/                          # raw sanitized command outputs: d02-…, d03-…, … d26-…
```

Sanitization rules for everything under `evidence/`: no Secret values (names/keys only), no admin passwords, tokens, kubeconfig content, private keys, e-mail addresses or account IDs; redact anything sensitive-looking before committing; run the repository's secret-pattern scan over new docs before each merge. Screenshots do not replace machine-readable outputs; use them only where a console shows something text cannot (for example the Argo UI health view), and say what they add.

## Final acceptance scorecard

Status vocabulary, and only this: **PASS · PARTIAL · BLOCKED · NOT VERIFIED · NOT STARTED**. All rows start at `NOT STARTED`; Day 25 drafts them, Day 26 fills them from evidence at the final commit. No PASS from intention or from a document describing an action that was never executed.

| Category | Required result | January status (start) | Evidence pointer (fill at audit) |
| --- | --- | --- | --- |
| January baseline | Evidence-backed | NOT STARTED | `baseline/january-baseline.md` |
| Repository integrity | Verified | NOT STARTED | baseline + tag/SHA record |
| Environment compatibility matrix | Verified | NOT STARTED | `environment-compatibility-matrix.md` |
| Kubernetes version | Recorded | NOT STARTED | matrix + d03 evidence |
| kind version | Recorded | NOT STARTED | matrix + d03 evidence |
| Helm version | Recorded | NOT STARTED | matrix + d03 evidence |
| Argo CD version | Recorded or absence documented | NOT STARTED | matrix + `argocd/installation-evidence.md` |
| Argo CD resource tracking | Actual behavior identified | NOT STARTED | matrix + `argocd/installation-evidence.md` + d11 diff |
| Helm fidelity | Verified or explicitly BLOCKED | NOT STARTED | `helm-fidelity/helm-fidelity-report.md` |
| Existing release identity | Verified | NOT STARTED | report identity section |
| Argo CD adoption | Safe and verified, or explicitly BLOCKED | NOT STARTED | `argocd/adoption-decision-record.md`, `sync-evidence.md`, `gate-g2-decision.md` |
| Argo CD resource tracking after adoption | Verified | NOT STARTED | `verification/post-adoption-verification.md` |
| Manual GitOps sync | Verified | NOT STARTED | `argocd/sync-evidence.md` |
| Resource inventory | Verified | NOT STARTED | `verification/resource-inventory.md` |
| Flask application health | Verified | NOT STARTED | `verification/app-health.md` |
| PostgreSQL health | Verified | NOT STARTED | `verification/postgres-health.md` |
| PVC identity and preservation | Verified | NOT STARTED | `verification/pvc-preservation.md` |
| Secret reference integrity | Verified | NOT STARTED | `verification/secret-reference-integrity.md` |
| Positive test cases | Recorded | NOT STARTED | `testing/test-results.md` POS-01–04 |
| Negative test cases | Recorded | NOT STARTED | `testing/test-results.md` NEG-01–04 |
| Regression test cases | Recorded | NOT STARTED | `testing/test-results.md` REG-01–06 |
| Recovery test cases | Recorded | NOT STARTED | `testing/test-results.md` REC-01–05 |
| GitOps rollback | Verified | NOT STARTED | `gitops/rollback-verification.md` |
| Application recovery | Verified | NOT STARTED | `gitops/rollback-verification.md` |
| Data integrity | Verified within documented scope | NOT STARTED | `verification/postgres-health.md` + `known-limitations.md` |
| Git change control | Verified | NOT STARTED | `gitops/git-change-record.md` + PRs |
| Commit-to-evidence traceability | Verified | NOT STARTED | `commit-evidence-register.md` |
| Documentation | Complete | NOT STARTED | `docs/january-2027/README.md` |
| Resume | One page and validated | NOT STARTED | `profile/resume-validation.md` |
| LinkedIn | Updated with defensible claims | NOT STARTED | `profile/linkedin-update-record.md` |
| GitHub | Updated with accurate presentation | NOT STARTED | `profile/github-update-record.md` + README PR |
| CKA | Sessions tracked | NOT STARTED | CKA error log (local), session dates in register |
| Security hygiene | No exposed credentials | NOT STARTED | secret-pattern scan output + review |
| Production safety | No unintended production modification | NOT STARTED | baseline vs final prod check (read-only) |

## Deferred work, limitations and unknowns

**Deferred with a recorded decision (not failures).** Argo Rollouts (Stretch 1) — G4 timing makes it impossible in January (C4). OSS contribution (Stretch 2) — shortlisted December issue closed upstream; re-vet before any future PR. Production adoption research (Stretch 3) — remains documentation-only; no production sync. Out-of-scope December handoff items — P01 (digest-based deployment), P02 (admission-time Cosign verification), P03 (ECR pull credentials), P05, P06, P07, X01–X07, X09, X10, X12, and README roadmap items 1–4 (Terraform module, digest reconciliation, ECR pull/admission, pytest) — all deferred to February with reasons in the scope decision record. P04 partially adopted; P08 and P09 kept.

**Standing limitations to state in the final report.** No independent human review for any PR or the evidence pack (record the request for an independent reader, as December's X12 did). Local kind lab; dev-mode Vault untouched and out of the plan; monitoring stack unchanged and not in scope; no database backup/restore rehearsal (the local `pg_dump` is a safety net, untested as a restore path); no HPA load test — configuration verified only; negative tests are render/validation-level, not fault injection; GitOps rollback restores desired configuration only — it is not a data recovery mechanism (recovery boundary); evidence is reproducible only on the same tool versions, which are recorded.

**Unknowns that must be confirmed on Day 1–2, never assumed.** Which kubeconfig context and kind cluster host `flask-dev`/`dev` (and whether `vault-lab` is running); actual live release name, namespace, revision and effective values (CI renders `flask-dev`/`dev` but that is a render, not live state); whether any live-vs-render drift exists; Windows host tool versions (Helm, kind, kubectl, Docker; December's record is from a Linux reproduction); whether existing live objects carry Helm's `meta.helm.sh/*` annotations on all nine objects; the actual `resource.tracking.method` once Argo CD is installed (and the effective default for the pinned version if unset); cluster headroom for Argo CD's control plane; whether `www.foliov.com/u/tanayjain` loads; the LinkedIn URL and education details for the resume; the availability of any independent reviewer; whether `scripts/build-evidence-pack.py` reads any path January will touch (confirm before relying on P09).

**Assumptions marked as such.** Shell labels: `PowerShell` on your Windows host, `Bash` where noted; if you work from WSL/Git Bash throughout, use the Bash form everywhere. The repository's public GitHub API state matches your local clone after `git fetch`; if your local `main` differs from `bcdb1385`, record the difference on Day 1 and treat the live repository as the source of truth. The `docs/january-2027/` structure is a proposal following the December convention; adjust names on Day 1 if an established convention differs, and keep the mapping in the README index.

## Quality rating

**8/10 as a control document — not a 10, and here is why.**

What earns the score: every prompt requirement is mapped to a day, a gate and an evidence path; the prompt's internal contradictions (C1, C2, C4, C7) are resolved openly rather than papered over; the repository's own competing January roadmap is dispositioned on Day 1 instead of ignored (C3); the sharpest technical risk (C5, Helm/Argo label and annotation ownership on a chart that bakes `app.kubernetes.io/instance` into every object) is handled with a prediction-then-diff procedure and an explicit `BLOCKED` exit; the nine-step adoption order is enforced in order; every test has an evidence field; the rollback procedure separates desired-configuration recovery from data recovery; only commands that exist in the repo's real workflows are relied on.

What keeps it short of 10:

1. **Nothing cluster-side is verified yet.** I could read the public repository and nothing else. The live release name, revision, drift state, annotations, tracking method and headroom are all Day 1–2 unknowns — a plan can be plausible and still wrong about the environment, and this one says where it might be.
2. **Two behaviours are predicted, not proven.** Argo CD's diff outcome for Helm's `meta.helm.sh/*` annotations and the exact effect of label-vs-annotation tracking on this chart are settled only on Days 9–11. The plan gives decision rules and a stop condition, not a guaranteed outcome.
3. **The time estimate is a correction, not a comfort.** ~60 h across 26 days at ~2.3 h average is honest for this MUST list, but it leaves zero month-level slack if a week is lost; the prompt's own 12–16 h figure could not survive contact with its own requirements (C2).
4. **Stretch is effectively dead in January** by the prompt's own gate ordering (C4). That is the right rule, but it means the plan delivers zero Rollouts and zero OSS work — state it plainly in the acceptance report rather than implying "optional" means "likely".
5. **Commands are planning-level by design.** Exact runnable commands arrive at each `Start Day N` after the day's live inspection, as your prompt requires. A reader who wants copy-paste commands for the whole month will not find them here, and that is the correct trade for this task.
6. **Exact date-dependent facts (Argo CD version, Helm-library parity, supported Kubernetes range) must be looked up on the day.** This document intentionally does not pin a version number I could not verify today; Day 6 pins it with a sha256.

**The honest bottom line:** as a plan this is an 8; the month's real score is whatever the scorecard says on Day 26 once commands have run. If Phase 1 finds genuine drift or an ownership conflict that cannot be bounded, the plan's correct output is a truthful `BLOCKED` — not a lower bar. That is exactly the behaviour it was written to enforce.

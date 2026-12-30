# January 2027 Baseline

| Field | Value |
| --- | --- |
| Status | IN PROGRESS — Section 1 captured on Day 1 (2026-12-30); Sections 2–9 pending Day 2 |
| Captured from | Fresh clone of `origin` at `bcdb1385` (clean working tree) |
| Plan of record | [`../execution-plan.md`](../execution-plan.md) |

Nothing in this file is carried over from memory or assumed: every value below was produced by a command run on 2026-12-30 (UTC) against the remote repository at the baseline commit. Cluster facts (Sections 2–9) require the local kind cluster and are captured on Day 2 — until then they are `NOT VERIFIED`.

## 1. Repository and Git state (Day 1)

| Item | Verified value | How verified |
| --- | --- | --- |
| Repository | `tanayjdev/k8s-flask-devops-capstone` (public, default branch `main`, license MIT; description states local engineering lab, not production-deployed) | GitHub API / clone |
| `main` HEAD | `bcdb13857a0bc0477cc89b380c888f91ba17251b` — 2026-12-27T12:50:20+05:30 (07:20:20Z), "Revise LinkedIn post for December DevSecOps project" | `git rev-parse HEAD`, `git log -1` |
| Branches | `main` only (local and `origin`); working tree clean at clone | `git branch -a`, `git status --porcelain` |
| Tracked files | 316 (`git ls-files`) | `git ls-files | wc -l` |
| Tag `december-2026-final` | Annotated tag object `2eeff0089544821891039f2cbd6b113cad264b76` → commit `c6f68632fd577c99538a95b7b87a1a243585b9ac` (PR #55, "docs: December exit gate (Day 27) [skip ci]") | `git for-each-ref refs/tags` |
| Evaluated commit in exit gate | `6a03333d23e7dcbc04468861f186bd1c8a1c228b` (PR #54) = parent of `c6f68632`; the prompt's `6a033033` is a short-SHA typo of this commit, not the tag target | `git log`, `docs/december-2026/exit-gate-results.json` |
| Work after the tag | PR #56 `cb746df3` (r2 fixes), #57 `e27e4034` (G10.1 + r2 notes), #58 `3ebffc11` (README rewrite), #59 `80785bb2` (LICENSE, SECURITY); then direct commit `bcdb1385` (0 associated PRs) | `gh pr list --state all`, commits API |

Last ten commits on `main` at baseline:

| Commit | Date (+05:30) | Subject |
| --- | --- | --- |
| `bcdb13857a0bc0477cc89b380c888f91ba17251b` | 2026-12-27T12:50:20 | Revise LinkedIn post for December DevSecOps project |
| `80785bb20d3615f2da68ec399f1a316acf17c87d` | 2026-12-27T12:30:14 | docs: add LICENSE and SECURITY.md (Phase 2) [skip ci] |
| `3ebffc11595c667360014367252fcc4985c17e80` | 2026-12-27T12:29:20 | docs: rewrite root README (Phase 2) [skip ci] |
| `e27e40348c3d53ed49f626d45231e9c69906f6cc` | 2026-12-27T12:19:55 | fix: G10.1 regex and honest r2 verification notes [skip ci] |
| `cb746df395e94f38917a01c3f2163894e95a214e` | 2026-12-27T12:00:41 | fix: exit-gate parsers, U1 fixture, and account ID redaction [skip ci] |
| `c6f68632fd577c99538a95b7b87a1a243585b9ac` | 2026-12-26T17:01:10 | docs: December exit gate (Day 27) [skip ci] |
| `6a03333d23e7dcbc04468861f186bd1c8a1c228b` | 2026-12-26T16:35:00 | chore: exit-gate tooling (Day 27) [skip ci] |
| `d434428f78d6cfb6f0852443ea4feeaffcdc9edd` | 2026-12-26T16:25:16 | docs: write-up and claim ledger (Day 26) [skip ci] |
| `e9c95583a0f6b020a978ed38e1e614531c9ff5a2` | 2026-12-26T15:36:55 | docs: rebuild evidence pack (Day 25) [skip ci] |
| `a96c2783afaa487fa87ca8ae8f5711b3ec0ebe81` | 2026-12-26T15:35:24 | docs: lab reproduction record (Day 25) [skip ci] |

December historical results — frozen, not re-run in January (source: `docs/december-2026/exit-gate.md`, `exit-gate-notes-r2.md`, `exit-gate-results.json`):

- Day 27 snapshot at tag `december-2026-final`: 10 PASS, 1 PARTIAL, 4 BLOCKED gates; hygiene 6/8.
- Repaired r2 (PR #56/#57 on `main`): 12/15 gates PASS, 7/8 hygiene PASS. Still failing: G09.1 (shortlisted upstream issue closed — real drift, left failing) and G13.2 (differs from the frozen `e9c9558` evidence pack).

Conventions observed at baseline (used by January work):

- Evidence under `docs/<month>-<year>/`; December evidence is frozen and never edited.
- One branch and PR per logical change; Conventional Commit subjects; docs-only commits use `[skip ci]`; PR titles match the squash-merge subject on `main` (each December PR landed as one commit).
- Annotated release tag at month close (`december-2026-final`).
- Evidence pack checksums and sanitization conventions under `docs/december-2026/evidence-pack/` (`SHA256SUMS`, `PACK.json`, `SANITIZATION.md`).

January-facing asks found in the repository at baseline (all dispositioned in [`../scope-decision-record.md`](../scope-decision-record.md)):

- `README.md` → "Roadmap (January)" — 4 items (Terraform module; Argo CD digest reconciliation; ECR pull credentials + admission verification; pytest/bandit/CodeQL/Dependabot).
- `docs/december-2026/january-handoff.tsv` — P01–P09 and X01–X12 rows.

## 2. Cluster context

NOT VERIFIED — captured on Day 2 (read-only): `kind get clusters`, kubeconfig contexts, active context.

## 3. Helm release identity and values

NOT VERIFIED — captured on Day 2: release name, namespace, revision, chart/app version, effective values, installed manifest.

## 4. Kubernetes resource inventory

NOT VERIFIED — captured on Day 2: all `dev` objects with UIDs, generations, selectors, labels, annotations.

## 5. Storage identity (PVC/PV)

NOT VERIFIED — captured on Day 2.

## 6. Application and PostgreSQL health baseline

NOT VERIFIED — captured on Day 2 (Flask `/health`, `pg_isready`, row counts, database size).

## 7. Secret references (names and keys only)

NOT VERIFIED — captured on Day 2; no Secret values are ever recorded.

## 8. Cluster headroom

NOT VERIFIED — captured on Day 2.

## 9. Gate G0 status

G0 (January baseline) is open until Day 2 completes Sections 2–9. Day 1 repository and Git state were merged in PR #60 (`06ff404abc13bc17b885cce859892433b404ee52`): repository state recorded (done), Git state recorded (done), project structure inspected (done), December evidence preserved (verified: no December file changed in Day 1 PR), cluster access status documented (pending Day 2).

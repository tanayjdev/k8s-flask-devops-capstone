# December 2026 Execution Log

Repository: github.com/tanayjdev/k8s-flask-devops-capstone
Plan: LOCKED December 2026 DevSecOps checklist (Dec 1-31)

## Day 1 - Baseline Report

Logged at (UTC): 2026-12-07T12:24Z

### Git
- Branch: main
- Baseline commit (full SHA): f5c6d571a7988aed21e8b332945aebaf603877d2
- Working tree at baseline: clean (confirmed before creating these docs)

### Docker
- Docker server version: 28.5.1-1
- Dockerfile path: NONE in this repo at baseline (exists in upstream app repo tanayjdev/flask-docker-app; will be imported on Day 5)
- Current FROM line: N/A in this repo at baseline
- python:3.x-slim already in use: no (no Dockerfile in this repo yet)
- Non-root USER present: no (no Dockerfile in this repo yet)
- Current K8s manifest image reference: tanayjain29/flask-devops-app:sha-a8f36ea
- Baseline local image (NOT pushed): N/A (no Dockerfile at baseline)

### GitHub Actions (pre-December state)
- Workflow files: .github/workflows/helm-validation.yml
- Triggers: push / pull_request (helm validation only)
- Explicit permissions block: no
- Mutable-tag or unverified uses: lines found: 3 (actions/checkout@v4, azure/setup-helm@v4, actions/setup-python@v5 in helm-validation.yml)
- Static AWS key references found: no
- Pushes to ECR today: no

### AWS (sanitized)
- Region: ap-south-1
- ECR repository name: not yet created/verified (local IAM user tanay-boto3-user lacks ecr:DescribeRepositories; will create/verify before Day 7)
- Account ID: <AWS_ACCOUNT_ID redacted>
- Static credentials in CI: no

### Findings carried forward
- Import Flask app + Dockerfile (python:3.x-slim) from tanayjdev/flask-docker-app on Day 5
- Pin mutable action tags in helm-validation.yml (checkout@v4, setup-helm@v4, setup-python@v5) alongside new workflow actions on Day 4
- Add explicit permissions: {} block on Day 3 / Day 9
- Create ECR repository and configure OIDC IAM role on Day 6

## Daily Entries

| Day | Date (UTC) | Status | Commit | Notes |
|-----|------------|--------|--------|-------|
| 1   | 2026-12-07T12:24Z | DONE  | f5c6d571a7988aed21e8b332945aebaf603877d2 | Baseline captured |
| 2   | 2026-12-07T12:30Z | DONE  | b365a577c8cecc54dedfe174d1f98d15e9cc55c2 | CI design written (base commit shown) |
| 3   | 2026-12-07T12:42Z | DONE  | 46514f7be43424f6e0382ffcd04a805eb3581abf | Skeleton pushed; OSS session 1 notes |
| 4   | 2026-12-07T12:48Z | DONE  | 2ec80d183067459ee1777c6f09089680ec2fb3b5 | Six actions verified; checkout pinned |
| 5   | 2026-12-08T12:44Z | DONE  | 9a9580112111c0cfae05e372a863ee54a45c74aa | Build + fail-closed Trivy stage; local gate test |
| 6   | 2026-12-08T13:15Z | DONE  | 96befc13e16cfe08406aaf87f709e58e1a66a749 | OIDC provider, role, ECR-push policy created; live verifier 17/17 |
| 7   | 2026-12-08T13:33Z | DONE  | 19aaf82fa7b8237d6c4a2fbb92cb740eaef783b4 | publish job live; sha tag pushed via OIDC (immutable sub); ECR immutable |
| 8   | 2026-12-08T13:44Z | DONE  | cbc5b532cb943285fc25b8a6fa5b69206803dd4e | sub mismatch blocked OIDC, login, push; fixed; rerun pushed |
| 9   | 2026-12-09T17:03Z | DONE  | e51450b0abf99e336e5102d22e2c7a99469ed2a5 | Workflows audited and hardened; legacy static-key paths clean; OSS session 2 |
| 10  | 2026-12-09T17:13Z | DONE  | e3a3f4b61c7f9dc95b781f8985bbb1a2ff9c50ad | Vulnerable image failed Trivy; publish never started; ECR digest set unchanged; control run isolated the cause |
| 11  | 2026-12-09T17:35Z \vert{} DONE  \vert{}9099663fa74490d27e11f0ac93d8ebab2a733532 | kind vault-lab + dev Vault deployed; verifier 13/13 under empty env |
| 12  | 2026-12-09T17:41Z | DONE  | 5ccc46aba0526775211e3cf608fe5e153b9d2cc8 | Vault Kubernetes Auth, flask-app SA, policy and role; verifier 33/33 |
| 13  | 2026-12-09T18:15Z | DONE  | e56aefe0cfba23eba7db9d8bd45db6ac2b3047b3 | App reads Vault secret at runtime via k8s auth; no value in logs/env/spec/git; verifier 20/20 |
| 14  | 2026-12-13T10:20Z | DONE  | 5b3244191c3c714a6ab4e7d89eddcb0e2a6d7695 | Vault runtime validated: unauthorized denied, invalid secrets rejected, outage fails closed; client hardened; 30/30 |
| 15  | 2026-12-13T10:30Z | DONE  | add903768bb67c6b1c959dc673878ef774bff8b8 | OSS session 3; one good-first-issue shortlisted and vetted; no comment or claim made |
| 16  | 2026-12-13T10:43Z | DONE  | b3838590c042f947e765838b334cf53d2fc81729 | CI leg (14/15; A3 flagged 4 new HIGH vendored pip CVEs) and Vault leg 7/7 independently (tripwires empty); bridge 20/20 on digest sha256:f21a6cac2d52cd43b9bc9928f03fe4703414997387cb6c4cdfa60ea0c948bbdd; hygiene scan clean |
| 17  | 2026-12-13T11:20Z | DONE  | 65c058573c71445de15b5e1429c5eb591252412f | O failed at S4, V failed at S3, H pushed one image; ECR digests baseline+1; must gates 29/29; legs 14-15/15 and 7/7 |
| 18  | 2026-12-19T11:01Z | DONE  | 33886c051d43b17e5bbf3d05dceb68a2817a5186 | Syft SBOM (SPDX JSON) generated offline by a digest-pinned container in a credential-free job; bound to the scanned image; 18/18 and 20/20 checks; 4 negative tests |
| 19  | 2026-12-19T11:16Z | DONE  | b4823f57d466b504fcddc94fdb57a05693a2eb6d | Keyless Cosign signing of the pushed digest in publish; read-only ECR access added; digest cross-check; smoke verify with workflow identity; no key material anywhere |
| 20  | 2026-12-19T11:25Z | DONE  | b4823f57d466b504fcddc94fdb57a05693a2eb6d | cosign verify OK for the exact pushed digest with identity + 5 workflow constraints; 8 single-constraint negatives and 7 unsigned images rejected; ECR unchanged |
| 21  | 2026-12-21T15:27Z | DONE  | ff544930c5e05f1d03753ad201e783d021c1bd86 | OSS session 4: shortlisted issue re-checked live, activity and rules reviewed, sandbox build/test, decision CONTINUE; four dated session notes complete; no claim made |
| 22  | 2026-12-21T15:56Z | DONE  | e1d891bb433a69aa0c4ad72895a9f668a968b6a7 | Stretch stages integrated: S6c binding, in-CI signature verification, evidence job; main run 4/4 jobs, order proof 14/14, ECR +2; vulnerable run skipped sbom/publish/evidence; IAM DEFERRED |
| 23  | 2026-12-22T09:50Z | DONE  | a5734da7c8ace00e53e9bfd4273d13b995db8462 | Clean regression run: 4/4 jobs, order proof, cross-reference, fresh clone, three signed images verified |
| 24  | 2026-12-24T07:40Z | DONE  | 5cf7d138d5ef3ecb3d47e375fbed86beb12717d1 | Evidence pack assembled from committed sources; offline verifier 15/15, online verified, rebuild identical; reviewed by tanayjdev |
| 25  | 2026-12-26T10:05Z | DONE  | 4ff8ba2da6b7e8769b5f60e2f6045e4bf10eb495 | Final Vault guide and CI architecture; docs checks 17/17 (self-test 8/8); lab rebuilt from a fresh clone with an empty environment |
| 26  | 2026-12-26T10:55Z | DONE  | e9c95583a0f6b020a978ed38e1e614531c9ff5a2 | Article published on Dev.to; post prepared; every block cites the claim ledger; checker 22/22, self-test 16/16, published text checked |
| 27  | 2026-12-26T11:30Z | DONE  | 6a03333d23e7dcbc04468861f186bd1c8a1c228b | Exit gate evaluated at the commit shown: NOT READY: 4 gate(s) BLOCKED. Tag december-2026-final goes on the merge commit of this change. |

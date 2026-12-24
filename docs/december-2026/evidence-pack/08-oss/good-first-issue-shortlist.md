# Good-First-Issue Shortlist

Created (UTC): 2026-12-13
Rule: one issue is shortlisted. It must be open, unassigned, free of open linked pull requests, have maintainer involvement, and fit my current skills. Re-checked on Day 21 and before any contribution starts.

## Primary (shortlisted)
- Issue URL: https://github.com/kubernetes-sigs/kind/issues/4204
- Repository: kubernetes-sigs/kind
- Title: WSL2 session affinity docs mentioning `xt_recent` may be outdated
- Labels when vetted: kind/documentation

### Vetting evidence (scripts/vet-issue.sh, read-only)
```text
== kubernetes-sigs/kind#4204: WSL2 session affinity docs mentioning `xt_recent` may be outdated
   https://github.com/kubernetes-sigs/kind/issues/4204
--- hard requirements ---
PASS  is an issue, not a pull request
PASS  state is open
PASS  not locked
PASS  no assignee
PASS  no open pull request references it
PASS  repository not archived
--- activity (WARN means judge it yourself) ---
PASS  issue updated 169 days ago
PASS  repository pushed 2 days ago
PASS  contribution guide: https://github.com/kubernetes-sigs/kind/blob/main/CONTRIBUTING.md
WARN  no maintainer comment and the author is not a maintainer: scope may not be agreed
PASS  no claim-style comments
   labels: kind/documentation
   comments: 3, reactions: 0
RESULT: 10 PASS / 1 WARN / 0 FAIL
SNAPSHOT url=https://github.com/kubernetes-sigs/kind/issues/4204 state=open assignees=none open_linked_prs=none labels="kind/documentation" updated=2026-06-26 comments=3 checked=2026-12-13T10:29Z
```

### Why it is suitable
- Scope in one sentence: Verify whether released WSL2 kernels now enable `xt_recent` by default and update the session affinity section in `site/content/docs/user/using-wsl2.md` accordingly.
- Skills I already have that apply: Linux kernel module inspection (`/proc/config.gz`, `modprobe`), Markdown documentation editing, Git fork/PR workflow, and hands-on experience running `kind` clusters.
- Skills I would need to learn: Checking Microsoft's WSL2-Linux-Kernel release tags/configs across supported versions and previewing the Hugo documentation site locally.
- Estimated size (hours) and why: 2-3 hours (1-1.5 hours verifying WSL2 kernel release configs and version thresholds, 1 hour updating `using-wsl2.md` and verifying the Netlify docs preview).
- Why a maintainer would want this (link or quote the maintainer comment by author and date, no long quotes): In https://github.com/kubernetes-sigs/kind/issues/4204#issuecomment-4808422185 (2026-06-26), maintainer `aojea` noted to check all supported/released WSL2 kernels since users do not always run the latest version, and `stmcginnis` linked the target section in https://github.com/kubernetes-sigs/kind/issues/4204#issuecomment-4810479709 (2026-06-26).

### Definition of done
Update `site/content/docs/user/using-wsl2.md` under `#kubernetes-service-with-session-affinity` (lines 99-120) with accurate version guidance on `xt_recent` support in released WSL2 kernels (citing the exact WSL2 kernel release version where `CONFIG_NETFILTER_XT_MATCH_RECENT` was enabled while preserving instructions for older kernels), pass EasyCLA and the Netlify deploy-preview check, and verify rendered formatting.

### Proposed first contribution steps
1. Re-run scripts/vet-issue.sh and re-read the newest comments.
2. Read the contribution guide sections on setup, tests, sign-off and commit style (see oss-week-3.md).
3. Inspect `microsoft/WSL2-Linux-Kernel` release configs (`Microsoft/config-wsl`) to confirm the exact release version where `CONFIG_NETFILTER_XT_MATCH_RECENT` became enabled by default, and verify Hugo docs build locally if needed.
4. Locate lines 99-120 of `site/content/docs/user/using-wsl2.md` and draft clear, version-scoped wording distinguishing modern WSL2 kernels from older kernels requiring a custom build.
5. If the guide asks for it, comment on the issue with my understanding and proposed approach before writing code.
6. Fork, create a branch, make the smallest change that satisfies the definition of done, run the project's tests and linters.
7. Open the pull request following the project's template and sign-off rule, link the issue, and respond to review.

### Risks and unknowns
- Different Windows 10 vs Windows 11 WSL2 kernel release tracks may differ in when `xt_recent` was enabled, requiring careful version distinction as `aojea` pointed out.
- EasyCLA must be signed before a PR can be merged.

## Backup candidate (not shortlisted)
- Issue URL: https://github.com/anchore/syft/issues/4162
- Why it ranked second: Open, active repository (`anchore/syft`, pushed 2026-12-11) with a clear CycloneDX metadata scope, but requires Go code changes in `dotnet-deps-binary-cataloger` rather than a self-contained documentation fix.

## Re-check log
| Date (UTC) | Issue state | Assignees | Open linked PRs | Notes |
|------------|-------------|-----------|-----------------|-------|
| 2026-12-13 | see vetting evidence | see vetting evidence | see vetting evidence | initial shortlist (Day 15) |
| 2026-12-21 | open | none | none | Day 21 re-check; see oss-week-4.md |

## Decision (Day 21)
Decision: CONTINUE
- Reason (reference the vetting, activity and sandbox results): `kubernetes-sigs/kind#4204` passed live vetting (`10 PASS / 1 WARN / 0 FAIL`), had zero new events or claims since 2026-12-13 (`FLAGS: none`), contribution rules did not change (`files_changed=0`), and kind's Go dev loop works cleanly inside a locked-down sandbox container.
- What would change this decision before I start (new assignee or linked PR, a rule change, maintainers asking for a different approach): someone getting assigned or opening a linked PR, maintainers closing the issue as outdated/wontfix, or a change to EasyCLA/contribution requirements.
- Definition of done, refined after the code reading: update `site/content/docs/user/using-wsl2.md` (`#kubernetes-service-with-session-affinity`) with verified `CONFIG_NETFILTER_XT_MATCH_RECENT` status across released WSL2 kernels (keeping guidance for older kernels), pass EasyCLA and Netlify docs preview.
- Not started: no comment, claim, fork or pull request exists. Re-run `scripts/vet-issue.sh` immediately before any of those.

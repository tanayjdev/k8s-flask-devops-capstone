# Commit-to-Evidence Register — January 2027

Every significant January change is recorded here at merge time. One row per PR.

| Date (UTC) | Branch | PR | Commit SHA (on `main`) | Conventional Commit message | Files changed | Gate | Test IDs | Evidence file paths | Verification result | Merge status |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2026-12-30 | `docs/jan-2027-plan` | PR #60 | `06ff404abc13bc17b885cce859892433b404ee52` | `docs: add January 2027 execution plan and scope decision record [skip ci]` | `docs/january-2027/execution-plan.md`, `scope-decision-record.md`, `README.md`, `commit-evidence-register.md`, `baseline/january-baseline.md` | G0 (in progress) | — | `baseline/january-baseline.md` §1 | PASS (self-reviewed; independent review unavailable) | MERGED (squash) |
| 2026-12-30 | `docs/jan-2027-plan-register` | PR # (filled after PR creation) | (recorded by the next register update, per rule 2) | `docs: record Day 1 merge commit in the evidence register [skip ci]` | `docs/january-2027/commit-evidence-register.md`, `baseline/january-baseline.md` | G0 (in progress) | — | `commit-evidence-register.md` | PASS (self-reviewed; independent review unavailable) | MERGED (squash) |

## Rules

1. Every row names the exact commit on `main` that the evidence supports. Evidence never claims to validate a commit it was not captured against.
2. A register-update commit cannot contain its own merge SHA. Its own row is added by the next register update, or by Day 2's PR; the last update of the month points at tag `january-2027-final`.
3. If a later change invalidates earlier evidence, mark that evidence file stale (top line) and re-run the check — never edit the old result.
4. Every PR records the review honestly: "self-reviewed; independent human review unavailable" until an independent reviewer exists.
5. Gate and test IDs use the identifiers from `execution-plan.md` (G0–G5; POS/NEG/REG/REC-xx).

# Exit Gate r2 Verification Notes

Tag `december-2026-final` (PR #55) is preserved unchanged as the Day 27 snapshot. This r2 run records the repaired evaluation on `main` after PR #56:

- **PASS (12/15 gates + 7/8 hygiene):** G01–G08 (including full 7-minute Vault outage suite G08.7), G11, G12 (epoch timestamp parsing fixed), G14, G15, and H02–H08 (account ID redacted in `docs/october-sessions-20-30-evidence.md`, G13.5 U1 fixture fixed).
- **G10.1 (SBOM):** Script printed `RESULT: 18 PASS / 0 FAIL`; evaluator regex updated from `17` to `1[78] PASS / 0 FAIL`.
- **G09.1 / H01 (9.2):** Real upstream change — the shortlisted OSS GitHub issue is now closed (`9 PASS / 1 WARN / 1 FAIL`). Left failing intentionally rather than weakening the check.
- **G13.2:** `build-evidence-pack.py --check` runs with `SCREENSHOT_DIR=""`, so `SANITIZATION.md`, `SHA256SUMS`, and `source-map.tsv` differ from the frozen `e9c9558` pack (which included 3 screenshots). The frozen pack is left untouched to preserve published Dev.to permalinks.
- **H01 (8.1 / 8.2):** Dev-mode `vault-0` passed all 7 checks in `G08` earlier in the same run, then reset its in-memory secret before `H01` ran at the end.

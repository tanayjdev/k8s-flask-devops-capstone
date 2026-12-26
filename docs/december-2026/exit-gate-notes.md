# Exit Gate Reviewer Notes

- Gates that needed more than one attempt, and why: G08 and H01 failed because vault-0 restarted mid-session (in-memory dev-mode Vault cleared the seeded secret). G10.1 returned 18 PASS / 0 FAIL while the evaluator regex expected 17 PASS / 0 FAIL. G12.3 failed on a timestamp parsing error (epoch seconds instead of ISO format). G09.1 (19/2), G13.2, G13.5 (16/1) and H07 reported minor check mismatches.
- Anything accepted as PARTIAL or lowered by an override, and the reason: G08, G09, G10, G12 and G13 are left at their computed statuses with no overrides applied; all core CI/CD, Trivy, OIDC, ECR, Cosign signing, docs and Dev.to write-up gates (10/15) passed live.
- What I would check first if a gate regressed in January: re-seed the dev-mode Vault lab if vault-0 restarted, and fix the G10.1 regex and G12.3 timestamp parser in scripts/exit-gate.py before running the January evaluation.

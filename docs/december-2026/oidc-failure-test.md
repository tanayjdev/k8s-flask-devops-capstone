# OIDC Fail-Closed Test (Day 8) - IN PROGRESS

## Hypothesis (written before the run)
With the trust policy sub set to a wrong exact value, a run on main will:
1. pass build-scan (healthy image, Trivy gate unchanged),
2. fail at S4 (OIDC authentication) with a not-authorized AssumeRoleWithWebIdentity error,
3. skip S4b, S5 (ECR login) and S6 (push),
4. leave ECR unchanged: no tag for that commit, same image count.

After restoring the trust policy, re-running the failed job succeeds with no code change.

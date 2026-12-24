# Reproducing the checks

Headline release: commit a5734da7c8ace00e53e9bfd4273d13b995db8462, digest sha256:13fa625a25c423bdd9d71c845f6a99865c8a2a55d0b34a9b1c87b87171e7a197, run https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/51025746541.

## Tier A: the pack alone (offline)

    python3 tools/verify-pack.py .

Checks 15 properties: the manifest, layout, sanitization, link and screenshot structure, the evidence record, the SBOM bound to it, cross-document identifiers and the review attestation. Findings name files and categories, never matched text.

## Tier B: public sources (no credentials)

    python3 tools/verify-pack.py . --online

Reads the workflow run and commit from the GitHub API and the transparency-log entry from Rekor (needs the repository to be public and the openssl command). A check that cannot reach its service is reported as SKIP, not as a pass.

## Tier C: the repository owner (needs AWS read access and the Vault lab)

From a clone of https://github.com/tanayjdev/k8s-flask-devops-capstone at the commit above (or later; the scripts are listed with their blob hashes in tools.tsv):

    ROLE_NAME=... ECR_REPO=... GH_REPO=... scripts/verify-oidc-trust.sh       # live IAM trust: exact aud and sub
    COMMIT_SHA=a5734da7c8ace00e53e9bfd4273d13b995db8462 scripts/verify-cosign-digest.sh   # cosign verify of the exact digest, with negatives
    ECR_REPO=... GH_REPO=... scripts/review-ecr.py                                  # every image explained by a successful run
    GH_REPO=... scripts/ci-order-proof.sh 51025746541                       # gate order from platform timestamps
    APP_PORT=... VMOD=... VAULT_ADMIN_TOKEN=... scripts/must-validation.sh         # the full gate script
    ACCOUNT_ID=... SCAN_LITERAL=... scripts/build-evidence-pack.py --check          # rebuild this pack from its commit and compare

## Independent manual checks anyone can do for a public repository

1. Open the run URL above and confirm the commit, the four green jobs and the step order.
2. Compare the commit with the ECR tag recorded in headline-run/release-evidence.json.
3. Look up the transparency log entry by index and confirm the certificate identity matches the workflow identity in this pack.

## What the checks do not cover

The image itself is in a private registry, so a reader without access cannot pull or re-verify the digest; Tier C covers that for the owner. Nothing here proves the code is safe or that a rebuild would be bit-identical.

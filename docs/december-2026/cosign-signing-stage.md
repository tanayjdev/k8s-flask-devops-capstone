# Cosign Keyless Signing Stage (Day 19)

Status: COMPLETE
Date (UTC): 2026-12-19
Repository: tanayjdev/k8s-flask-devops-capstone
Signed run: https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/50480077472 (commitb4823f57d466b504fcddc94fdb57a05693a2eb6d)
Signed digest: sha256:434a2a9b83429c7f725c687be95f90bdc3e107b7717a57878d5a3551dbfe3931
Account ID: <AWS_ACCOUNT_ID redacted>

## Design
| Decision | Choice |
|----------|--------|
| Where | inside the publish job after the push; no new job; publish remains the only job with id-token write |
| What is signed | the image digest, never a tag |
| Digest source | push output and registry answer (docker buildx imagetools inspect) must be identical before signing |
| Key | none: ephemeral in-memory key, short-lived Fulcio certificate bound to the workflow identity, event recorded in the public Rekor log |
| Cosign | release v2.6.6, installed bysigstore/cosign-installer@881c63bd87e38389154debd8331404ce7ca8a3ab (pinned and recorded in action-pins.md); version asserted after install |
| Order | S6 push, S6b digest cross-check, S7 install, S7b version assertion, S8 sign (last step) |

Transparency log note: the signing event is public and permanent and discloses the repository name, workflow path, ref and commit SHA. Repository visibility at signing time: PUBLIC.

## Keyless flow
1. Cosign creates an ephemeral key pair in memory.
2. It requests a GitHub OIDC token with audience sigstore (distinct from the sts.amazonaws.com token used for AWS; the IAM trust requires the exact AWS audience).
3. Fulcio validates the token against GitHub's issuer and issues a certificate of about ten minutes whose subject is the workflow identity and whose extensions carry issuer, repository, ref, commit SHA and trigger.
4. Cosign signs the digest, uploads the signature next to the image in ECR and records the event in Rekor.
5. The private key is discarded.

## Expected signer identity (what Day 20 constrains verification to)
| Field | Value |
|-------|-------|
| Certificate identity (SAN) | https://github.com/tanayjdev/k8s-flask-devops-capstone/.github/workflows/devsecops-ci.yml@refs/heads/main |
| OIDC issuer | https://token.actions.githubusercontent.com |

## Workflow stage (as committed)
```yaml
      - name: S6 tag and push (commit SHA tag only)
        id: push
        env:
          REGISTRY: ${{ steps.ecr.outputs.registry }}
        run: |
          set -euo pipefail
          [[ "${IMAGE_TAG}" =~ ^[0-9a-f]{40}$ ]] || { echo "tag is not a 40-char commit SHA"; exit 1; }
          remote="${REGISTRY}/${ECR_REPOSITORY}:${IMAGE_TAG}"
          docker tag "${IMAGE_NAME}:${IMAGE_TAG}" "${remote}"
          docker push "${remote}" | tee push.log
          digest=$(grep -oE 'digest: sha256:[0-9a-f]{64}' push.log | tail -1 | sed 's/^digest: //')
          [[ "${digest}" =~ ^sha256:[0-9a-f]{64}$ ]] || { echo "could not read the pushed digest from the push output"; exit 1; }
          echo "digest=${digest}" >> "${GITHUB_OUTPUT}"
          echo "pushed tag: ${IMAGE_TAG}"
          echo "pushed digest: ${digest}"
          {
            echo "### ECR push"
            echo "- tag: ${IMAGE_TAG}"
            echo "- digest: ${digest}"
          } >> "${GITHUB_STEP_SUMMARY}"

      - name: S6b cross-check the pushed digest against the registry
        id: digest
        env:
          REGISTRY: ${{ steps.ecr.outputs.registry }}
          PUSHED_DIGEST: ${{ steps.push.outputs.digest }}
        run: |
          set -euo pipefail
          ref="${REGISTRY}/${ECR_REPOSITORY}:${IMAGE_TAG}"
          resolved=$(docker buildx imagetools inspect "${ref}" | awk '/^Digest:/ {print $2; exit}')
          [[ "${resolved}" =~ ^sha256:[0-9a-f]{64}$ ]] || { echo "could not resolve a digest for the pushed tag"; exit 1; }
          if [ "${resolved}" != "${PUSHED_DIGEST}" ]; then
            echo "digest mismatch between the push output and the registry: refusing to sign"
            exit 1
          fi
          echo "digest=${resolved}" >> "${GITHUB_OUTPUT}"
          echo "registry digest equals the pushed digest: ${resolved}"

      - name: S7 install Cosign (pinned action, exact release)
        uses: sigstore/cosign-installer@881c63bd87e38389154debd8331404ce7ca8a3ab # v4.1.4
        with:
          cosign-release: ${{ env.COSIGN_VERSION }}

      - name: S7b assert the installed Cosign version
        run: |
          set -euo pipefail
          got=$(cosign version 2>&1 | awk '/^GitVersion:/ {print $2; exit}')
          if [ "${got}" != "${COSIGN_VERSION}" ]; then
            echo "unexpected cosign version: ${got}"
            exit 1
          fi
          echo "cosign ${got}"

      - name: S8 sign the pushed digest (keyless, GitHub OIDC identity)
        env:
          REGISTRY: ${{ steps.ecr.outputs.registry }}
          DIGEST: ${{ steps.digest.outputs.digest }}
        run: |
          set -euo pipefail
          [[ "${DIGEST}" =~ ^sha256:[0-9a-f]{64}$ ]] || { echo "refusing to sign: not a sha256 digest"; exit 1; }
          cosign sign --yes "${REGISTRY}/${ECR_REPOSITORY}@${DIGEST}" 2>&1 | tee sign.log
          idx=$(grep -oE 'tlog entry created with index: [0-9]+' sign.log | grep -oE '[0-9]+$' || true)
          {
            echo "### Cosign signature"
            echo "- signed digest: ${DIGEST}"
            echo "- transparency log index: ${idx:-not reported}"
          } >> "${GITHUB_STEP_SUMMARY}"
```

## IAM change (read access for signing)
Statement EcrReadSingleRepoForSigning added to the role's inline policy: ecr:BatchGetImage and ecr:GetDownloadUrlForLayer on the one repository. Reason: signing and the registry-digest cross-check read from the repository before writing. No delete, policy-change or listing action; the trust policy is unchanged. Live verification:
```text
PASS  policy: exactly three statements
PASS  policy: statements are auth, push, read-for-signing
PASS  policy: allowed actions are exactly the expected eight
PASS  policy: read statement is scoped to the one repository
PASS  trust: audience is still only sts.amazonaws.com
PASS  sim: both read actions allowed on the repository
PASS  sim: both read actions denied on any other repository
PASS  sim: delete and policy-change actions denied
PASS  sim: image listing denied (CI cannot enumerate the registry)
RESULT: 9 PASS / 0 FAIL
RESULT: 17 PASS / 0 FAIL
```
Pruning decision: keep both read actions until Day 20 decides where verification runs.

## Evidence from the signed run
```text
build-scan: success
sbom: success
publish: success

4 success  S4a assert required configuration is present
5 success  S4 OIDC authentication (assume role, no static keys)
6 success  S4b confirm the assumed role name (no account ID printed)
7 success  S5 ECR login
8 success  S6 tag and push (commit SHA tag only)
9 success  S6b cross-check the pushed digest against the registry
10 success  S7 install Cosign (pinned action, exact release)
11 success  S7b assert the installed Cosign version
12 success  S8 sign the pushed digest (keyless, GitHub OIDC identity)
```
Sanitized log excerpt (wording varies by Cosign version):
```text
2026-12-19T11:10:23.2812049Z Download action repository 'sigstore/cosign-installer@881c63bd87e38389154debd8331404ce7ca8a3ab' (SHA:881c63bd87e38389154debd8331404ce7ca8a3ab)
2026-12-19T11:10:23.6922732Z   COSIGN_VERSION: v2.6.6
2026-12-19T11:10:31.2566723Z   COSIGN_VERSION: v2.6.6
2026-12-19T11:10:36.7834438Z   COSIGN_VERSION: v2.6.6
2026-12-19T11:10:36.7980858Z   COSIGN_VERSION: v2.6.6
2026-12-19T11:10:38.7076340Z   COSIGN_VERSION: v2.6.6
2026-12-19T11:10:43.5028655Z   COSIGN_VERSION: v2.6.6
2026-12-19T11:10:46.3803493Z [36;1m[[ "${digest}" =~ ^sha256:[0-9a-f]{64}$ ]] || { echo "could not read the pushed digest from the push output"; exit 1; }[0m
2026-12-19T11:10:46.3804465Z [36;1mecho "pushed digest: ${digest}"[0m
2026-12-19T11:10:46.3844452Z   COSIGN_VERSION: v2.6.6
2026-12-19T11:11:13.3347274Z pushed digest: sha256:434a2a9b83429c7f725c687be95f90bdc3e107b7717a57878d5a3551dbfe3931
﻿2026-12-19T11:11:13.3387560Z ##[group]Run set -euo pipefail
2026-12-19T11:11:13.3387841Z [36;1mset -euo pipefail[0m
2026-12-19T11:11:13.3388109Z [36;1mref="${REGISTRY}/${ECR_REPOSITORY}:${IMAGE_TAG}"[0m
2026-12-19T11:11:13.3388541Z [36;1mresolved=$(docker buildx imagetools inspect "${ref}" | awk '/^Digest:/ {print $2; exit}')[0m
2026-12-19T11:11:13.3389090Z [36;1m[[ "${resolved}" =~ ^sha256:[0-9a-f]{64}$ ]] || { echo "could not resolve a digest for the pushed tag"; exit 1; }[0m
2026-12-19T11:11:13.3390037Z [36;1mif [ "${resolved}" != "${PUSHED_DIGEST}" ]; then[0m
2026-12-19T11:11:13.3390446Z [36;1m  echo "digest mismatch between the push output and the registry: refusing to sign"[0m
2026-12-19T11:11:13.3390813Z [36;1m  exit 1[0m
2026-12-19T11:11:13.3391005Z [36;1mfi[0m
```
- Account ID occurrences in the full log: 0; JWT-shaped strings: 0 (checked).
- ECR API digest equals the digest printed by the workflow: sha256:434a2a9b83429c7f725c687be95f90bdc3e107b7717a57878d5a3551dbfe3931.
- Digests added to the repository by this run: exactly two (the commit image and its signature artifact).
```json
[
    {
        "tags": [
            "33886c051d43b17e5bbf3d05dceb68a2817a5186"
        ],
        "digest": "sha256:5c26c7fd05db0d3a213d8a64b4c489fce29c911fbc42052b12a5cc2350002098",
        "artifact": "application/vnd.docker.container.image.v1+json",
        "manifest": "application/vnd.docker.distribution.manifest.v2+json"
    },
    {
        "tags": [
            "b4823f57d466b504fcddc94fdb57a05693a2eb6d"
        ],
        "digest": "sha256:434a2a9b83429c7f725c687be95f90bdc3e107b7717a57878d5a3551dbfe3931",
        "artifact": "application/vnd.docker.container.image.v1+json",
        "manifest": "application/vnd.docker.distribution.manifest.v2+json"
    },
    {
        "tags": [
            "sha256-434a2a9b83429c7f725c687be95f90bdc3e107b7717a57878d5a3551dbfe3931.sig"
        ],
        "digest": "sha256:503217ea2187e6be72da5b8603e6f2e44d119fba1289ae9d7b31b18a8cf9fc5e",
        "artifact": "application/vnd.oci.image.config.v1+json",
        "manifest": "application/vnd.oci.image.manifest.v1+json"
    }
]
```
ECR review (scripts/review-ecr.py, signature-aware):
```text
PASS  repository tag mutability is IMMUTABLE
PASS  job records readable for every successful run on main
PASS  at least one pipeline push is recorded and present in ECR
INFO  images in ECR: 9 total, 0 before the first pipeline push, 8 in the pipeline era
PASS  every pipeline-era image has exactly one tag
PASS  every pipeline-era tag is a 40-character lowercase hex commit SHA
PASS  every pipeline-era tag is explained by a successful publish run on main
PASS  every successful publish run has its image in ECR
PASS  every tagged signature artifact refers to a pipeline image digest
INFO  signature artifacts: 1 tagged, 0 untagged (referrer-style: link those with cosign verify)
PASS  every commit that must be signed has a signature artifact
PASS  every pipeline-era tag is a commit on origin/main
PASS  2 commit(s) that must have no image have none
PASS  digest set is the baseline plus exactly two new items: the commit image and its signature artifact
RESULT: 12 PASS / 0 FAIL
```

## Smoke verification with the workflow identity
Verification used no public key: only the Fulcio trust root and the certificate identity.
```json
{
  "Issuer": "https://token.actions.githubusercontent.com",
  "Subject": "https://github.com/tanayjdev/k8s-flask-devops-capstone/.github/workflows/devsecops-ci.yml@refs/heads/main",
  "githubWorkflowTrigger": "push",
  "githubWorkflowName": "devsecops-ci",
  "githubWorkflowRepository": "tanayjdev/k8s-flask-devops-capstone",
  "githubWorkflowRef": "refs/heads/main",
  "githubWorkflowSha": "b4823f57d466b504fcddc94fdb57a05693a2eb6d"
}
```
```text
wrong-issuer exit=12  (expected non-zero)
```

## No long-lived signing key
```text
PASS  no key blocks in the tree (docs included)
PASS  no key blocks in any history
PASS  no key-related names in workflows or scripts
PASS  no --key flag on any cosign command in workflows
PASS  no key files tracked (cosign.key, cosign.pub, *.key)
PASS  no key files lying in the working directory
PASS  no signing-related GitHub secrets
PASS  no signing-related GitHub variables
RESULT: 8 PASS / 0 FAIL

RESULT: 18 PASS / 0 FAIL
```

## Syft image signature (follow-up from Day 18)
Result: NOT-FOUND. See tool-pins.md for the identity or the error that was recorded.

## Limits (what this does not prove)
- Signing is not atomic with the push: if signing fails after a push, an unsigned image exists in ECR. The compensating control is verification at deploy time (Day 20 and January Argo CD): an unsigned or wrongly signed digest must be rejected.
- A signature proves which workflow signed which digest. It does not prove the code is safe.
- Anyone who can run code in the publish job on main can obtain a certificate under this identity, so every action in that job is part of the signing trust boundary. All of them are pinned to verified SHAs.
- The signing path was exercised once (one run) and not for failures such as Sigstore outages.
- Only the smoke verification is recorded here; digest-versus-tag behavior, additional identity constraints and negative cases are Day 20.
- Public log entries are permanent.

## Reproduce
1. Merge a commit to main; the publish job signs the pushed digest.
2. cosign verify --certificate-identity <identity above> --certificate-oidc-issuer https://token.actions.githubusercontent.com <registry>/<repo>@<digest>
3. scripts/check-signing-stage.py and scripts/check-no-signing-keys.sh for the static properties.

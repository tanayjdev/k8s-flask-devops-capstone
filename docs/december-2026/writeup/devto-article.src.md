---
title: A fail-closed CI pipeline for a Flask app: scan first, OIDC, Vault, signed digests (and what I did not show)
published: false
description: What I built and tested in one month, with each factual claim linked to a sanitized evidence pack and a list of what the tests do not show.
tags: devops, kubernetes, aws, security
---

I spent December 2026 building and testing a CI/CD pipeline for a small Flask app: GitHub Actions, AWS ECR, and a local Kubernetes (kind) lab with HashiCorp Vault. I am learning Cloud and DevOps, so I tried to test each security claim instead of only configuring it. I link each factual statement below to a file in a sanitized evidence pack, and the later sections say what the tests do not show. <!-- R -->

## The pipeline in one picture

```plaintext
build-scan  (no cloud credentials)  build the image, Trivy gate, save the scanned image
  |-- sbom      (no cloud credentials)  SPDX SBOM of the saved image
  |-- publish   (main only; the only job with OIDC permission)  push, sign, verify
        \-- evidence  (needs sbom and publish; no cloud credentials)  one record tying them together
```
<!-- C01 -->

## Decision 1: scan before any cloud credential exists

The Trivy scan runs in a job that holds no cloud credentials, and every later job needs that job, so nothing downstream starts when the scan fails. <!-- C01 -->

OIDC permission exists in exactly one job (publish), so the scan step and the other third-party steps in the scan job cannot request a cloud token. <!-- C02 -->

In the final run, the platform's own step timestamps show the Trivy step finishing before AWS authentication started (14 of 14 order checks passed). <!-- C03 -->

To test the gate I built a deliberately vulnerable image on a throwaway branch. The Trivy step failed, the publish job never started, and the set of image digests in ECR was identical before and after. <!-- C04 -->

## Decision 2: OIDC with an exact subject, and breaking it on purpose

CI gets AWS access through GitHub OIDC. The role's trust policy matches one audience and one subject exactly (this repository, the main branch) with no wildcard, and a live verifier passed 17 of 17 checks. <!-- C05 -->

Then I broke it on purpose. A near-miss subject was rejected at authentication, nothing was pushed, and restoring the exact policy let the pipeline push again. <!-- C06 -->

The workflow files contain no static AWS credential names, and every action is pinned to a verified 40-character commit SHA. <!-- C07 C08 -->

## Decision 3: one immutable tag

Only the commit SHA is pushed as a tag, into a repository configured for immutable tags. <!-- C09 -->

The first gated push created one image carrying one tag. <!-- C10 -->

## Decision 4: runtime secrets with Vault (a lab)

In a local kind cluster, a Flask pod logs in to Vault with its Kubernetes ServiceAccount token (audience vault) and reads a test secret at runtime. No Vault token is stored in the image, a manifest or a Kubernetes Secret. <!-- C11 -->

Wrong identities fail: the default ServiceAccount, the same ServiceAccount name in another namespace, a wrong audience and a missing token were each rejected with a distinct error category. <!-- C12 -->

The secret value did not appear in any captured log or in Git, nor in the container env or the deployment spec. <!-- C13 C14 -->

When Vault was unreachable, the app failed closed, stayed Ready without a restart, and recovered when Vault returned without a redeploy. <!-- C15 -->

## Decision 5: an SBOM, a signature, and verification by digest

After the Trivy gate, an SPDX JSON SBOM is generated offline from the exact image tarball that was scanned, by a digest-pinned Syft container, and checked against the image ID recorded before the scan. <!-- C16 -->

After the push, the pipeline signs the image digest (not the tag) keylessly with the workflow's GitHub OIDC identity, and no long-lived signing key exists. <!-- C17 -->

The signature is verified by digest under a constrained workflow identity, in CI and again from a workstation. Images pushed before signing existed fail verification, so one signature does not vouch for other digests. <!-- C18 -->

## Testing the whole thing

I examined one clean end-to-end run step by step: every declared step ran and succeeded, and 36 of 36 checks of the step-matrix script passed. <!-- C19 -->

I reviewed the run log, the SBOM and evidence artifacts, and the image for credential shapes; the scanner self-tests catch ten planted canaries. <!-- C20 -->

One image digest agreed across the workflow log (twice), the ECR API, registry resolution and the evidence record. <!-- C21 -->

I wrote down what each test should show before I ran it, and kept the failed runs as evidence. <!-- C24 -->

## What went wrong, and what I changed

When I first ran the validation suite against my own Vault client, it came back 12 PASS / 2 FAIL because two checks caught gaps before hardening. Keeping that failed run in the log made it clear what needed fixing before re-running the suite. <!-- C25 -->

## What this does not show

- The Vault part is a lab: dev-mode Vault with in-memory storage, a known root token and no TLS. It is not a production configuration. <!-- L01 -->
- Signing is not atomic with the push, so an unsigned image can exist in ECR, and checking signatures at deploy time is still needed. <!-- L02 -->
- The SBOM is tied to the digest by an unsigned workflow record, not by a signed attestation. <!-- L03 -->
- A signature shows which workflow signed which digest, not that the code is safe, and every step in the signing job is part of the trust boundary. <!-- L04 -->
- Image digests differ on every run, so none of this shows reproducible builds. <!-- L05 -->
- Pattern scans only find known credential shapes, so the secret review also relied on me reading the output. <!-- L06 -->
- This is a small sample: one healthy run, one run per negative test, and no tests of Sigstore, GitHub or AWS outages. <!-- L07 -->
- I also completed four dated open-source exploration sessions and shortlisted one vetted good-first-issue. Shortlisting is not contributing, and no pull request exists. <!-- C23 L08 -->

## Check it yourself

The evidence pack is a sanitized folder with a manifest and a verifier that runs offline (python3 tools/verify-pack.py .). It can be rebuilt byte for byte from its source commit. <!-- C22 -->

![Workflow graph of the final healthy run]({{RAW_PACK}}/screenshots/01-healthy-run-graph.png)
<!-- R -->

- Repository: {{REPO_URL}} <!-- R -->
- Evidence pack (pinned to the commit I checked): {{PACK_URL}} <!-- R -->

If you try something similar, the habit I would copy first is the one above: decide what a test should show, run it, and keep the result even when it is awkward. <!-- R -->

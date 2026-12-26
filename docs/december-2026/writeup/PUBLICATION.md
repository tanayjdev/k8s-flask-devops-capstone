# Publication Record (Day 26)

Status: COMPLETE
Date (UTC): 2026-12-26
Article (Dev.to): https://dev.to/tanayjdev/i-built-a-fail-closed-cicd-pipeline-trivy-aws-oidc-vault-sboms-and-signed-image-digests-14pn
LinkedIn post: prepared in docs/december-2026/writeup/linkedin-post.md; posted: not posted
Repository: https://github.com/tanayjdev/k8s-flask-devops-capstone
Evidence pack permalink commit: e9c95583a0f6b020a978ed38e1e614531c9ff5a2
Rendered article SHA-256: 0cd32edaed018fb3921940e3c60496a391fe2d253ca19338b4e41e6d5e436e3b
Rendered post SHA-256: ade5265fb0d0f4dfca1b5857008738d7f0c014a1f0ba8f9e1030bac0eea07a1b

## How the text was controlled
- Every block of the article and the post cites a claim from claims.tsv or is marked as narrative with no figures or assertive words.
- Each claim names a file in the sanitized evidence pack and a string that must be in that file at the permalink commit.
- Public text is rendered from the sources; scripts/check-writeup.py checks sources, rendered files, links, forbidden phrases and private identifiers; its self-test plants 15 faults.
- The published Dev.to text was compared with the checked rendering (online check below).
- Links are permalinks to the pack commit.

## Check results
```text
RESULT: 33 PASS / 0 FAIL
PASS  K11 each cited claim's evidence string is in its pack file at the pack commit(post)
PASS  K12 rendered files equal the rendering of their sources
RESULT: 22 PASS / 0 FAIL
RESULT: 16 PASS / 0 FAIL
```
Online check after publication:
```text
PASS  reachable: https://dev.to/tanayjdev/i-built-a-fail-closed-cicd-pipeline-trivy-aws-oidc-vault-sboms-and-signed-i
PASS  reachable: https://github.com/tanayjdev/k8s-flask-devops-capstone
PASS  reachable: https://github.com/tanayjdev/k8s-flask-devops-capstone/tree/e9c95583a0f6b020a978ed38e1e614531c9ff5a2
PASS  reachable: https://raw.githubusercontent.com/tanayjdev/k8s-flask-devops-capstone/e9c95583a0f6b020a978ed38e1e614
PASS  the published article text equals the checked, rendered file
RESULT: 5 PASS / 0 FAIL / 0 SKIP
```

## Manual review
- Read the rendered article and post as a stranger would; compared each claim block with its meaning in claims.tsv.
- Findings and changes: changed the diagram fence from ~~~text to ```plaintext in devto-article.src.md to match Dev.to's normalized Markdown.

## What this does and does not establish
- It establishes that each factual statement in the public text cites evidence that exists in the sanitized pack, that the figures come from recorded results, and that the text uses none of the blocked phrases or private identifiers.
- It does not establish that the evidence itself is complete or that the claims' meanings were matched perfectly by the wording.

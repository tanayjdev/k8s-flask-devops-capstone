A security gate is only useful if it fails when it should — and if you keep the evidence showing what it stopped.

That was the focus of my December DevSecOps project for a Flask app using GitHub Actions, Docker, Trivy, AWS OIDC, Amazon ECR, Syft, HashiCorp Vault, and Cosign.

What the recorded tests showed:
- Trivy: A deliberately vulnerable image failed the scan, the publish job never started, and ECR's digest set remained unchanged in that test.
- AWS OIDC: A near-miss subject claim was rejected at authentication and nothing was pushed.
- Cosign: The pushed image digest was signed keylessly and verified by digest against the expected workflow identity.
- Vault: In a local Kubernetes Auth lab, a Flask pod read a secret at runtime, wrong identities were rejected, and the value stayed out of logs and Git (re-verified live including the outage suite).

What they do not show:
- It is a local engineering lab, not a production deployment.
- Signing is not atomic with pushing, so an unsigned image can still exist in ECR.
- A valid signature does not prove code is vulnerability-free, and none of this shows reproducible builds.
- Admission-time enforcement (Argo CD + Cosign) is next for January.

Write-up and claim-to-evidence trail:
https://dev.to/tanayjdev/i-built-a-fail-closed-cicd-pipeline-trivy-aws-oidc-vault-sboms-and-signed-image-digests-14pn

GitHub repository:
https://github.com/tanayjdev/k8s-flask-devops-capstone

Sanitized December evidence pack (frozen):
https://github.com/tanayjdev/k8s-flask-devops-capstone/tree/e9c95583a0f6b020a978ed38e1e614531c9ff5a2/docs/december-2026/evidence-pack

#DevSecOps #Kubernetes #AWS #GitHubActions

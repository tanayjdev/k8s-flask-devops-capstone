I spent December building and testing a DevSecOps pipeline for a small Flask app. I wrote down what each test should show before I ran it, and kept the failed runs as evidence.

What the tests showed:

- A deliberately vulnerable image failed the Trivy gate, the publish job never started, and ECR was unchanged.
- A near-miss OIDC subject was rejected at authentication and nothing was pushed.
- In a local Vault lab, a Flask pod read a secret at runtime, wrong identities were rejected, and the value did not appear in logs or Git.
- The pipeline signs the pushed image digest keylessly and verifies it by digest under the workflow identity.

What they do not show: it is a lab, an unsigned image can still exist in ECR because signing is not atomic with the push, a signature does not show that code is safe, and none of this shows reproducible builds.

Write-up with a claim-to-evidence trail: https://dev.to/tanayjdev/i-built-a-fail-closed-cicd-pipeline-trivy-aws-oidc-vault-sboms-and-signed-image-digests-14pn
Repository and sanitized evidence pack: https://github.com/tanayjdev/k8s-flask-devops-capstone

#DevSecOps #Kubernetes #AWS #GitHubActions

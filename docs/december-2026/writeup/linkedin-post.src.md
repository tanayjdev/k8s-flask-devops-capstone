I spent December building and testing a DevSecOps pipeline for a small Flask app. I wrote down what each test should show before I ran it, and kept the failed runs as evidence. <!-- C24 -->

What the tests showed: <!-- R -->

- A deliberately vulnerable image failed the Trivy gate, the publish job never started, and ECR was unchanged. <!-- C04 -->
- A near-miss OIDC subject was rejected at authentication and nothing was pushed. <!-- C06 -->
- In a local Vault lab, a Flask pod read a secret at runtime, wrong identities were rejected, and the value did not appear in logs or Git. <!-- C11 C12 C13 -->
- The pipeline signs the pushed image digest keylessly and verifies it by digest under the workflow identity. <!-- C17 C18 -->

What they do not show: it is a lab, an unsigned image can still exist in ECR because signing is not atomic with the push, a signature does not show that code is safe, and none of this shows reproducible builds. <!-- L01 L02 L04 L05 -->

Write-up with a claim-to-evidence trail: {{ARTICLE_URL}} <!-- R -->
Repository and sanitized evidence pack: {{REPO_URL}} <!-- R -->

#DevSecOps #Kubernetes #AWS #GitHubActions <!-- R -->

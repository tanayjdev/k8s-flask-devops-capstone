# Screenshots in the Evidence Pack

Captured (UTC): 2026-12-24
Method: element screenshots of the workflow graph (no browser chrome); metadata stripped and size-limited by the pack builder (see SANITIZATION.md); OCR skipped (ALLOW_NO_OCR=yes because tesseract-ocr apt repo GPG key failed); each image viewed at full size before the last column was set to yes.

| File | Shows | Run | Captured | Checked for private data |
|------|-------|-----|----------|--------------------------|
| 01-healthy-run-graph.png | the four-job graph of the final healthy run: build-scan, sbom, publish and evidence all green | https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/51025746541 \vert{}2026-12-24 | yes |
| 02-vulnerable-run-graph.png | the vulnerable-image run: build-scan failed at the Trivy gate and the three downstream jobs were skipped | https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/50839627824 \vert{}2026-12-24 | yes |
| 03-oidc-mismatch-run-graph.png | the OIDC subject-mismatch run: build-scan green, publish failed at the authentication step | https://github.com/tanayjdev/k8s-flask-devops-capstone/actions/runs/49100248438 \vert{}2026-12-24 | yes |

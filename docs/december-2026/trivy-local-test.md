# Local Trivy Gate Test (Day 5)

Date (UTC): 2026-12-08T12:44Z
Trivy CLI container tag: v0.76.2
Policy: --severity CRITICAL,HIGH --ignore-unfixed --exit-code 1 (documented exceptions in ci-design.md section 5)

| Image | Trivy exit code | Meaning |
|-------|-----------------|---------|
| flask-capstone:day5-local (real image) | 0 | 0 = passes gate |
| trivy-gate-test:vulnerable (test image) | 1 | non-zero = blocked by gate |

Excerpt of vulnerable-image output (first 40 lines):
```text
2026-12-08T12:43:59Z	INFO	[vuln] Vulnerability scanning is enabled
2026-12-08T12:43:59Z	INFO	[secret] Secret scanning is enabled
2026-12-08T12:43:59Z	INFO	[secret] If your scanning is slow, please try '--scanners vuln' to disable secret scanning
2026-12-08T12:43:59Z	INFO	[secret] Please see https://trivy.dev/docs/v0.76/guide/scanner/secret#recommendation for faster secret detection
2026-12-08T12:43:59Z	INFO	Detected OS	family="debian" version="12.7"
2026-12-08T12:43:59Z	INFO	[debian] Detecting vulnerabilities...	os_version="12" pkg_num=106
2026-12-08T12:43:59Z	INFO	Number of language-specific files	num=1
2026-12-08T12:43:59Z	INFO	[python-pkg] Detecting vulnerabilities...
2026-12-08T12:43:59Z	WARN	Using severities from other vendors for some vulnerabilities. Read https://trivy.dev/docs/v0.76/guide/scanner/vulnerability#severity-selection for details.
2026-12-08T12:43:59Z	INFO	Table result includes only package filenames. Use '--format json' option to get the full path to the package file.
2026-12-08T12:43:59Z	INFO	Some vulnerabilities have been ignored/suppressed. Use the "--show-suppressed" flag to display them.

Report Summary

┌─────────────────────────────────────────────────────────────────────────────┬────────────┬─────────────────┬─────────┐
│                                   Target                                    │    Type    │ Vulnerabilities │ Secrets │
├─────────────────────────────────────────────────────────────────────────────┼────────────┼─────────────────┼─────────┤
│ /work/image.tar (debian 12.7)                                               │   debian   │       68        │    -    │
├─────────────────────────────────────────────────────────────────────────────┼────────────┼─────────────────┼─────────┤
│ usr/local/lib/python3.8/site-packages/Flask-0.12.2.dist-info/METADATA       │ python-pkg │        3        │    -    │
├─────────────────────────────────────────────────────────────────────────────┼────────────┼─────────────────┼─────────┤
│ usr/local/lib/python3.8/site-packages/Jinja2-2.10.dist-info/METADATA        │ python-pkg │        1        │    -    │
├─────────────────────────────────────────────────────────────────────────────┼────────────┼─────────────────┼─────────┤
│ usr/local/lib/python3.8/site-packages/MarkupSafe-2.1.5.dist-info/METADATA   │ python-pkg │        0        │    -    │
├─────────────────────────────────────────────────────────────────────────────┼────────────┼─────────────────┼─────────┤
│ usr/local/lib/python3.8/site-packages/click-8.1.8.dist-info/METADATA        │ python-pkg │        0        │    -    │
├─────────────────────────────────────────────────────────────────────────────┼────────────┼─────────────────┼─────────┤
│ usr/local/lib/python3.8/site-packages/itsdangerous-2.2.0.dist-info/METADATA │ python-pkg │        0        │    -    │
├─────────────────────────────────────────────────────────────────────────────┼────────────┼─────────────────┼─────────┤
│ usr/local/lib/python3.8/site-packages/pip-23.0.1.dist-info/METADATA         │ python-pkg │        0        │    -    │
├─────────────────────────────────────────────────────────────────────────────┼────────────┼─────────────────┼─────────┤
│ usr/local/lib/python3.8/site-packages/setuptools-57.5.0.dist-info/METADATA  │ python-pkg │        2        │    -    │
├─────────────────────────────────────────────────────────────────────────────┼────────────┼─────────────────┼─────────┤
│ usr/local/lib/python3.8/site-packages/werkzeug-3.0.6.dist-info/METADATA     │ python-pkg │        0        │    -    │
├─────────────────────────────────────────────────────────────────────────────┼────────────┼─────────────────┼─────────┤
│ usr/local/lib/python3.8/site-packages/wheel-0.44.0.dist-info/METADATA       │ python-pkg │        1        │    -    │
└─────────────────────────────────────────────────────────────────────────────┴────────────┴─────────────────┴─────────┘
Legend:
- '-': Not scanned
- '0': Clean (no security findings detected)
```

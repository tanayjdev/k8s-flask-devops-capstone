#!/usr/bin/env python3
"""Shared helpers for the evidence-pack builder, verifier and tests (standard library only).

Findings are reported as category names and line numbers only; matched text is never returned or printed."""
import gzip, hashlib, os, re, shutil, struct, subprocess, zlib

CREDENTIAL_PATTERNS = (
    ("aws-access-key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("vault-token", re.compile(r"\bhv[sbr]\.[A-Za-z0-9_-]{20,}")),
    ("github-token", re.compile(r"\bgh[opusr]_[A-Za-z0-9]{30,}|\bgithub_pat_[A-Za-z0-9_]{20,}")),
    ("slack-token", re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}")),
    ("jwt", re.compile(r"\beyJ[A-Za-z0-9_-]{15,}\.eyJ[A-Za-z0-9_-]{10,}\.")),
    ("private-key-block", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("dev-token-literal", re.compile(r"VAULT_(?:DEV_)?TOKEN=root\b")),
)
REGISTRY = re.compile(r"\b[0-9]{12}\.dkr\.ecr(?:-fips)?\.[a-z0-9-]+\.amazonaws\.com\b")
REGISTRY_FRAGMENT = re.compile(r"dkr\.ecr")
ACCOUNT_SHAPED = re.compile(r"(?<![0-9A-Za-z])[0-9]{12}(?![0-9A-Za-z])")
EMAIL = re.compile(r"(?<![A-Za-z0-9._%+/-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}\b")
IPV4 = re.compile(r"(?<![0-9A-Za-z.])(?:(?:25[0-5]|2[0-4][0-9]|1[0-9]{2}|[1-9]?[0-9])\.){3}(?:25[0-5]|2[0-4][0-9]|1[0-9]{2}|[1-9]?[0-9])(?![0-9A-Za-z])")
LOCAL_PATH = re.compile(r"/(?:home|Users)/(?!runner/)[A-Za-z0-9._-]+/")
SAFE_IPS = frozenset(("127.0.0.1", "0.0.0.0"))
SAFE_EMAILS = frozenset(("git@github.com",))

def never_allowed(category):
    return category.startswith("credential:") or category in ("lab-secret-literal", "account-id", "account-id-shaped-number", "registry-host")

FORBIDDEN_NAME = re.compile(r"^(?:\.env(?:\..*)?|id_rsa.*|id_ed25519.*|.*\.pem|.*\.p12|.*\.pfx|.*\.key|kubeconfig.*|cosign\.(?:key|pub)|terraform\.tfstate.*|\.netrc|\.pypirc|\.npmrc|.*\.tar|.*\.zip|.*\.log|.*\.raw)$")
FORBIDDEN_DIRS = frozenset((".git", ".ssh", ".aws"))
MENTION = re.compile(r"(?<![A-Za-z0-9_./-])((?:docs/december-2026|scripts|secrets|\.github/workflows)/[A-Za-z0-9_./*<>$-]*)")
TEXT_SUFFIXES = (".md", ".json", ".yaml", ".yml", ".hcl", ".tsv", ".txt", ".py", ".sh", ".map", ".allow")

SECTIONS = ("01-pipeline-design", "02-oidc", "03-trivy", "04-ecr", "05-vault", "06-supply-chain",
            "07-validation", "08-oss", "09-logs", "screenshots", "tools")
EXPECTED_FILES = (
    "README.md", "SANITIZATION.md", "REPRODUCE.md", "PACK.json", "SHA256SUMS", "repo-tree.txt", "tools.tsv",
    "source-map.tsv", "allow.tsv", "tools/verify-pack.py", "tools/packlib.py", "screenshots/README.md",
    "01-pipeline-design/ci-design.md", "01-pipeline-design/action-pins.md", "01-pipeline-design/tool-pins.md",
    "01-pipeline-design/ci-hardening-review.md", "01-pipeline-design/ci-architecture.md",
    "02-oidc/iam-oidc-trust.md", "02-oidc/oidc-failure-test.md",
    "02-oidc/iam/oidc-trust-policy.sanitized.json", "02-oidc/iam/ecr-push-policy.sanitized.json",
    "03-trivy/trivy-local-test.md", "03-trivy/trivy-no-push-test.md",
    "04-ecr/ecr-push-evidence.md",
    "05-vault/vault-setup.md", "05-vault/kubernetes-auth.md", "05-vault/README.md", "05-vault/vault-runtime-validation.md",
    "05-vault/policy/flask-app-read.hcl", "05-vault/manifests/flask-namespace-sa.yaml",
    "05-vault/manifests/flask-deployment.yaml", "05-vault/manifests/kind-vault-lab.yaml", "05-vault/manifests/vault-values-dev.yaml",
    "06-supply-chain/sbom-generation.md", "06-supply-chain/cosign-signing-stage.md", "06-supply-chain/cosign-verification.md",
    "06-supply-chain/ci-stretch-integration.md",
    "06-supply-chain/headline-run/release-evidence.json", "06-supply-chain/headline-run/SHA256SUMS",
    "06-supply-chain/headline-run/sbom/sbom-binding.json", "06-supply-chain/headline-run/sbom/SHA256SUMS",
    "06-supply-chain/day18-sbom/sbom-binding.json", "06-supply-chain/day18-sbom/SHA256SUMS",
    "06-supply-chain/day22-release-evidence/release-evidence.json", "06-supply-chain/day22-release-evidence/SHA256SUMS",
    "07-validation/must-validation-checklist.md", "07-validation/integration-test-record.md", "07-validation/end-to-end-regression.md",
    "07-validation/regression-evidence/step-matrix.md", "07-validation/regression-evidence/cross-reference.md",
    "08-oss/oss-week-1.md", "08-oss/oss-week-2.md", "08-oss/oss-week-3.md", "08-oss/oss-week-4.md",
    "08-oss/good-first-issue-shortlist.md", "08-oss/oss-notes-summary.md",
    "09-logs/execution-log.md", "09-logs/evidence-index.md",
)

def sha256_bytes(data): return hashlib.sha256(data).hexdigest()

def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()

def parse_sums(text):
    out = []
    for line in text.splitlines():
        if not line.strip(): continue
        m = re.fullmatch(r"([0-9a-f]{64}) [ *](.+)", line)
        if not m: raise ValueError("malformed checksum line")
        out.append((m.group(1), m.group(2)))
    return out

def sums_text(entries): return "".join("%s  %s\n" % (h, n) for h, n in sorted(entries, key=lambda e: e[1]))

def data_to_text(name, data):
    if name.endswith(".gz"): data = gzip.decompress(data)
    return data.decode("utf-8", errors="replace")

def read_text(path):
    with open(path, "rb") as fh: return data_to_text(path, fh.read())

def is_scannable(name):
    base = name[:-3] if name.endswith(".gz") else name
    return base.endswith(TEXT_SUFFIXES) or os.path.basename(base) == "SHA256SUMS"

def find_issues(text, account_id=None, literal=None):
    found = {}
    def add(cat, n): found.setdefault(cat, []).append(n)
    for n, line in enumerate(text.splitlines(), 1):
        for name, rx in CREDENTIAL_PATTERNS:
            if rx.search(line): add("credential:" + name, n)
        if literal and literal in line: add("lab-secret-literal", n)
        if account_id and account_id in line: add("account-id", n)
        if REGISTRY.search(line) or REGISTRY_FRAGMENT.search(line): add("registry-host", n)
        if ACCOUNT_SHAPED.search(line): add("account-id-shaped-number", n)
        if any(m.group(0).lower() not in SAFE_EMAILS for m in EMAIL.finditer(line)): add("email", n)
        if any(m.group(0) not in SAFE_IPS for m in IPV4.finditer(line)): add("ipv4", n)
        if LOCAL_PATH.search(line): add("local-path", n)
    return found

def _sub(rx, fn, text, counts, key):
    changed = 0
    def inner(m):
        nonlocal changed
        new = fn(m)
        if new != m.group(0): changed += 1
        return new
    out = rx.sub(inner, text)
    if changed: counts[key] = counts.get(key, 0) + changed
    return out

def sanitize(text, account_id=None):
    counts = {}
    text = _sub(REGISTRY, lambda m: "<registry>", text, counts, "registry-host")
    if account_id and account_id in text:
        counts["account-id"] = text.count(account_id)
        text = text.replace(account_id, "<AWS_ACCOUNT_ID>")
    text = _sub(ACCOUNT_SHAPED, lambda m: "<AWS_ACCOUNT_ID>", text, counts, "account-id-shaped-number")
    text = _sub(EMAIL, lambda m: m.group(0) if m.group(0).lower() in SAFE_EMAILS else "<email>", text, counts, "email")
    text = _sub(IPV4, lambda m: m.group(0) if m.group(0) in SAFE_IPS else "<ip>", text, counts, "ipv4")
    text = _sub(LOCAL_PATH, lambda m: "~/", text, counts, "local-path")
    return text, counts

def path_resolves(path, tree):
    path = path.rstrip(".,;:)'\"`")
    if not path or any(c in path for c in "*<>$"): return True
    if path.startswith("docs/december-2026/evidence-pack"): return True
    if path.endswith("/"): return any(t.startswith(path) for t in tree)
    return path in tree or path + ".gz" in tree or any(t.startswith(path + "/") for t in tree)

PNG_SIG = b"\x89PNG\r\n\x1a\n"
PNG_KEEP = frozenset((b"IHDR", b"PLTE", b"IDAT", b"IEND", b"tRNS", b"sRGB", b"gAMA", b"cHRM", b"sBIT", b"bKGD"))

def png_chunks(data):
    if data[:8] != PNG_SIG: raise ValueError("not a PNG")
    pos, chunks = 8, []
    while True:
        if pos + 8 > len(data): raise ValueError("truncated before IEND")
        length, ctype = struct.unpack(">I4s", data[pos:pos + 8])
        body, crc = data[pos + 8:pos + 8 + length], data[pos + 8 + length:pos + 12 + length]
        if len(body) != length or len(crc) != 4: raise ValueError("truncated chunk")
        if struct.unpack(">I", crc)[0] != (zlib.crc32(ctype + body) & 0xFFFFFFFF): raise ValueError("bad CRC in chunk " + ctype.decode("latin1"))
        chunks.append((ctype, body))
        pos += 12 + length
        if ctype == b"IEND": break
    if chunks[0][0] != b"IHDR": raise ValueError("IHDR is not the first chunk")
    return chunks, pos

def png_size(chunks): return struct.unpack(">II", chunks[0][1][:8])

def png_strip(data):
    chunks, _ = png_chunks(data)
    out = [PNG_SIG]
    for ctype, body in chunks:
        if ctype in PNG_KEEP:
            out.append(struct.pack(">I", len(body)) + ctype + body + struct.pack(">I", zlib.crc32(ctype + body) & 0xFFFFFFFF))
    return b"".join(out)

def ocr_text(path):
    exe = shutil.which("tesseract")
    if not exe: return None
    p = subprocess.run([exe, path, "stdout"], capture_output=True, text=True)
    return p.stdout if p.returncode == 0 else None

"""Runtime secret retrieval from HashiCorp Vault via Kubernetes Auth (standard library only).

Rules enforced here:
  * Values are wrapped in SecretStr; str(), repr() and format() never reveal them.
  * Nothing in this module logs a secret value, a JWT or a client token.
  * Errors carry only a short category and an HTTP status, never a response body.
  * No static credential: the pod's projected ServiceAccount JWT (audience "vault") is exchanged
    for a short-lived client token that lives in memory only.
  * Redirects are never followed, so credentials are never forwarded to another host.
"""
from __future__ import annotations

import hashlib
import hmac
import json
import logging
import os
import re
import ssl
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from typing import Dict, NamedTuple, Optional, Tuple

log = logging.getLogger("vault_secrets")

_MAX_BODY = 1_048_576
_NAME_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]*$")
_PATH_RE = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_./-]*$")
_LEVELS = {"DEBUG": 10, "INFO": 20, "WARNING": 30, "ERROR": 40}


class SecretStr:
    """Holds a secret value. str(), repr() and format() return a marker; use reveal() at the point of use."""

    __slots__ = ("_value",)

    def __init__(self, value: str) -> None:
        self._value = value

    def reveal(self) -> str:
        return self._value

    def __repr__(self) -> str:
        return "SecretStr('<redacted>')"

    def __str__(self) -> str:
        return "<redacted>"

    def __format__(self, spec: str) -> str:
        return "<redacted>"

    def __reduce__(self):
        raise TypeError("SecretStr cannot be pickled")


class VaultError(Exception):
    """A short category plus optional HTTP status. Never a response body, token or secret."""

    def __init__(self, category: str, status: Optional[int] = None) -> None:
        super().__init__(category)
        self.category = category
        self.status = status


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):  # noqa: D401
        return None  # urllib then raises HTTPError for the 3xx response


class _Entry(NamedTuple):
    values: Dict[str, SecretStr]
    version: int
    loaded_at: float
    fresh_until: float
    stale_until: float


def _classify(code: int, phase: str) -> str:
    if 300 <= code < 400:
        return "vault_redirect"
    if code == 429 or code >= 500:
        return "vault_unavailable"
    if phase == "login":
        return "auth_denied"
    if code == 403:
        return "permission_denied"
    if code == 404:
        return "secret_missing"
    return "vault_http_error"


class VaultSecrets:
    def __init__(
        self,
        addr: str,
        role: str,
        jwt_path: str,
        *,
        kv_mount: str = "secret",
        auth_mount: str = "kubernetes",
        timeout: float = 3.0,
        cache_ttl: float = 60.0,
        stale_grace: float = 0.0,
        failure_backoff: float = 5.0,
        allow_insecure_http: bool = False,
        cafile: Optional[str] = None,
    ) -> None:
        try:
            parts = urllib.parse.urlsplit(addr)
            _ = parts.port
        except ValueError:
            raise VaultError("config_invalid_addr") from None
        if (
            parts.scheme not in ("http", "https")
            or not parts.hostname
            or parts.username
            or parts.password
            or parts.query
            or parts.fragment
        ):
            raise VaultError("config_invalid_addr")
        if parts.scheme == "http" and not allow_insecure_http:
            raise VaultError("config_insecure_transport")
        for label, value in (("role", role), ("kv_mount", kv_mount), ("auth_mount", auth_mount)):
            if not _NAME_RE.match(value or ""):
                raise VaultError("config_invalid_" + label)
        if not timeout > 0:
            raise VaultError("config_invalid_timeout")
        if not failure_backoff >= 0:
            raise VaultError("config_invalid_failure_backoff")

        self.base = addr.rstrip("/")
        self.role = role
        self.jwt_path = jwt_path
        self.kv_mount = kv_mount
        self.auth_mount = auth_mount
        self.timeout = timeout
        self.cache_ttl = cache_ttl
        self.stale_grace = stale_grace
        self.failure_backoff = failure_backoff
        self._fail: Dict[str, Tuple[float, str, Optional[int]]] = {}
        self._lock = threading.Lock()
        self._cache: Dict[str, _Entry] = {}
        self._token: Optional[str] = None
        self._token_expiry = 0.0

        handlers = [urllib.request.ProxyHandler({}), _NoRedirect()]
        if parts.scheme == "https":
            ctx = ssl.create_default_context(cafile=cafile)
            handlers.append(urllib.request.HTTPSHandler(context=ctx))
        self._opener = urllib.request.build_opener(*handlers)

    # ---- configuration -------------------------------------------------
    @classmethod
    def from_env(cls, env=None) -> "VaultSecrets":
        e = os.environ if env is None else env

        def need(name: str) -> str:
            value = (e.get(name) or "").strip()
            if not value:
                raise VaultError("config_missing_" + name.lower())
            return value

        def num(name: str, default: float) -> float:
            try:
                value = float(e.get(name, default))
            except ValueError:
                raise VaultError("config_invalid_" + name.lower()) from None
            if not value >= 0:
                raise VaultError("config_invalid_" + name.lower())
            return value

        return cls(
            addr=need("VAULT_ADDR"),
            role=need("VAULT_ROLE"),
            jwt_path=e.get("VAULT_JWT_PATH", "/var/run/secrets/vault/token"),
            kv_mount=e.get("VAULT_KV_MOUNT", "secret"),
            auth_mount=e.get("VAULT_AUTH_MOUNT", "kubernetes"),
            timeout=num("VAULT_TIMEOUT_SECONDS", 3),
            cache_ttl=num("VAULT_CACHE_TTL_SECONDS", 60),
            stale_grace=num("VAULT_STALE_GRACE_SECONDS", 0),
            failure_backoff=num("VAULT_FAILURE_BACKOFF_SECONDS", 5),
            allow_insecure_http=(e.get("VAULT_ALLOW_INSECURE_HTTP", "").lower() == "true"),
            cafile=e.get("VAULT_CACERT") or None,
        )

    # ---- public API ----------------------------------------------------
    def get(self, path: str) -> Dict[str, SecretStr]:
        if not _PATH_RE.match(path or "") or ".." in path or "//" in path:
            raise VaultError("config_invalid_path")
        with self._lock:
            now = time.monotonic()
            entry = self._cache.get(path)
            if entry is not None and now < entry.fresh_until:
                return entry.values
            failed = self._fail.get(path)
            if failed is not None and now < failed[0]:
                # A read failed moments ago: do not call Vault again until the backoff ends.
                if entry is not None and now < entry.stale_until:
                    return entry.values
                raise VaultError(failed[1], failed[2])
            try:
                values, version = self._fetch(path)
            except VaultError as exc:
                log.warning("vault read failed category=%s status=%s", exc.category, exc.status)
                self._fail[path] = (time.monotonic() + self.failure_backoff, exc.category, exc.status)
                if entry is not None and now < entry.stale_until:
                    log.warning("serving cached secret within the stale grace window path=%s", path)
                    return entry.values
                raise
            self._fail.pop(path, None)
            loaded = time.monotonic()
            self._cache[path] = _Entry(
                values, version, loaded, loaded + self.cache_ttl, loaded + self.cache_ttl + self.stale_grace
            )
            log.info("secret loaded path=%s version=%d keys=%d", path, version, len(values))
            return values

    def get_value(self, path: str, key: str) -> SecretStr:
        """One key from a secret. key_missing if absent, secret_invalid if empty."""
        values = self.get(path)
        if key not in values:
            raise VaultError("key_missing")
        if not values[key].reveal():
            raise VaultError("secret_invalid")
        return values[key]

    def status(self, path: str) -> dict:
        """Metadata only. Never contains values."""
        try:
            values = self.get(path)
        except VaultError as exc:
            return {"ok": False, "error": exc.category}
        with self._lock:
            entry = self._cache[path]
            return {
                "ok": True,
                "version": entry.version,
                "keys_loaded": len(values),
                "loaded_age_seconds": int(time.monotonic() - entry.loaded_at),
            }

    # ---- internals -----------------------------------------------------
    def _fetch(self, path: str) -> Tuple[Dict[str, SecretStr], int]:
        for attempt in (1, 2):
            token = self._ensure_token()
            try:
                return self._read_kv(path, token)
            except VaultError as exc:
                if exc.category == "permission_denied" and attempt == 1:
                    self._token = None  # token may be revoked or expired: log in again once
                    continue
                raise
        raise VaultError("permission_denied")

    def _ensure_token(self) -> str:
        if self._token is None or time.monotonic() >= self._token_expiry - 30:
            self._login()
        return self._token  # type: ignore[return-value]

    def _read_jwt(self) -> str:
        try:
            with open(self.jwt_path, "r", encoding="utf-8") as fh:
                jwt = fh.read().strip()
        except OSError:
            raise VaultError("jwt_unavailable") from None
        if not jwt:
            raise VaultError("jwt_unavailable")
        return jwt

    def _login(self) -> None:
        body = {"role": self.role, "jwt": self._read_jwt()}
        data = self._request("POST", f"{self.base}/v1/auth/{self.auth_mount}/login", body=body, phase="login")
        try:
            auth = data["auth"]
            token = auth["client_token"]
            ttl = float(auth["lease_duration"])
        except (KeyError, TypeError, ValueError):
            raise VaultError("bad_response") from None
        if not isinstance(token, str) or not token:
            raise VaultError("bad_response")
        self._token = token
        self._token_expiry = time.monotonic() + ttl
        log.info("vault login ok role=%s token_ttl_seconds=%d", self.role, int(ttl))

    def _read_kv(self, path: str, token: str) -> Tuple[Dict[str, SecretStr], int]:
        url = f"{self.base}/v1/{self.kv_mount}/data/{urllib.parse.quote(path, safe='/')}"
        data = self._request("GET", url, token=token, phase="read")
        try:
            payload = data["data"]["data"]
            version = int(data["data"]["metadata"]["version"])
        except (KeyError, TypeError, ValueError):
            raise VaultError("bad_response") from None
        if not isinstance(payload, dict):
            raise VaultError("bad_response")
        if not payload or any(not isinstance(v, str) for v in payload.values()):
            raise VaultError("secret_invalid")
        return {str(k): SecretStr(v) for k, v in payload.items()}, version

    def _request(self, method: str, url: str, *, body=None, token: Optional[str] = None, phase: str):
        headers = {"Accept": "application/json"}
        data = None
        if body is not None:
            data = json.dumps(body).encode("utf-8")
            headers["Content-Type"] = "application/json"
        if token:
            headers["X-Vault-Token"] = token
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with self._opener.open(req, timeout=self.timeout) as resp:
                raw = resp.read(_MAX_BODY + 1)
        except urllib.error.HTTPError as exc:
            code = exc.code
            exc.close()
            raise VaultError(_classify(code, phase), code) from None
        except (urllib.error.URLError, OSError):
            raise VaultError("vault_unreachable") from None
        if len(raw) > _MAX_BODY:
            raise VaultError("bad_response")
        try:
            return json.loads(raw)
        except ValueError:
            raise VaultError("bad_response") from None


def setup_logging(level: str = "INFO") -> None:
    """Give this module's logger its own stderr handler (idempotent). Messages never contain secret values."""
    if not log.handlers:
        handler = logging.StreamHandler()
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s"))
        log.addHandler(handler)
    log.setLevel(_LEVELS.get(level.upper(), 20))
    log.propagate = False


def _main(argv=None) -> int:
    """Check that a stored value matches an expected SHA-256 WITHOUT printing it. Used by the lab verifier."""
    import argparse

    parser = argparse.ArgumentParser(description="Compare a Vault secret's SHA-256 with an expected digest.")
    parser.add_argument("--key", required=True)
    parser.add_argument("--expect-sha256", required=True)
    parser.add_argument("--path", default=None)
    args = parser.parse_args(argv)
    try:
        client = VaultSecrets.from_env()
        secret = client.get_value(args.path or os.environ.get("VAULT_SECRET_PATH", ""), args.key)
    except VaultError as exc:
        print("ERROR:" + exc.category)
        return 2
    digest = hashlib.sha256(secret.reveal().encode("utf-8")).hexdigest()
    if hmac.compare_digest(digest, args.expect_sha256.lower()):
        print("MATCH")
        return 0
    print("MISMATCH")
    return 1


if __name__ == "__main__":
    raise SystemExit(_main())

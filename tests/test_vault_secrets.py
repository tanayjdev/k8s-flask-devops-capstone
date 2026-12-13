"""Unit tests for vault_secrets against a local fake Vault (standard library only).
Run from the repo root:  PYTHONPATH=. python3 -m unittest -v tests.test_vault_secrets
"""
import io
import json
import logging
import os
import pickle
import tempfile
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import vault_secrets as vs

SECRET_VALUE = "s3cr3t-VALUE-for-tests"
CLIENT_TOKEN = "test-client-token-not-real"
JWT_VALUE = "jwt-header.jwt-payload.jwt-signature"
ALL_SENSITIVE = (SECRET_VALUE, CLIENT_TOKEN, JWT_VALUE)


class FakeVault(BaseHTTPRequestHandler):
    state = {}

    def log_message(self, *args):
        pass

    def _send(self, code, obj=None, headers=None):
        body = json.dumps({} if obj is None else obj).encode()
        self.send_response(code)
        for key, value in (headers or {}).items():
            self.send_header(key, value)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length) or b"{}")
        st = self.state
        st["login_hits"] += 1
        if self.path != "/v1/auth/kubernetes/login":
            return self._send(404)
        if st["login"] == "denied":
            return self._send(403, {"errors": ["permission denied: " + SECRET_VALUE]})
        if st["login"] == "redirect":
            return self._send(307, {}, {"Location": "http://127.0.0.1:1/elsewhere"})
        if body.get("jwt") != JWT_VALUE or body.get("role") != "flask-app":
            return self._send(403, {"errors": ["bad credentials"]})
        return self._send(200, {"auth": {"client_token": CLIENT_TOKEN, "lease_duration": 900}})

    def do_GET(self):
        st = self.state
        st["read_hits"] += 1
        if self.headers.get("X-Vault-Token") != CLIENT_TOKEN:
            return self._send(403, {"errors": ["denied"]})
        if self.path != "/v1/secret/data/flask-app/config":
            return self._send(404, {"errors": []})
        if st["read"] == "down":
            return self._send(503, {"errors": ["sealed " + SECRET_VALUE]})
        if st["read"] == "forbidden":
            return self._send(403, {"errors": ["denied"]})
        if st["read"] == "forbidden_once" and st["forbidden_left"] > 0:
            st["forbidden_left"] -= 1
            return self._send(403, {"errors": ["denied"]})
        return self._send(200, {"data": {"data": st["payload"], "metadata": {"version": 3}}})


class VaultSecretsTests(unittest.TestCase):
    def setUp(self):
        self.state = {"login": "ok", "read": "ok", "login_hits": 0, "read_hits": 0, "forbidden_left": 1,
                      "payload": {"demo_token": SECRET_VALUE}}
        handler = type("H", (FakeVault,), {"state": self.state})
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        fd, self.jwt_path = tempfile.mkstemp()
        with os.fdopen(fd, "w") as fh:
            fh.write(JWT_VALUE + "\n")
        self.stream = io.StringIO()
        self.log_handler = logging.StreamHandler(self.stream)
        vs.log.addHandler(self.log_handler)
        vs.log.setLevel(logging.DEBUG)

    def tearDown(self):
        vs.log.removeHandler(self.log_handler)
        self.server.shutdown()
        self.server.server_close()
        os.unlink(self.jwt_path)

    def client(self, port=None, **kw):
        kw.setdefault("allow_insecure_http", True)
        kw.setdefault("timeout", 2.0)
        return vs.VaultSecrets(f"http://127.0.0.1:{port or self.port}", "flask-app", self.jwt_path, **kw)

    def test_reads_secret_and_never_renders_it(self):
        values = self.client().get("flask-app/config")
        secret = values["demo_token"]
        self.assertEqual(secret.reveal(), SECRET_VALUE)
        for rendered in (repr(secret), str(secret), "%s" % secret, f"{secret}", "{}".format(secret), repr(values)):
            self.assertNotIn(SECRET_VALUE, rendered)
        with self.assertRaises(TypeError):
            pickle.dumps(secret)

    def test_logs_contain_no_secret_material(self):
        self.client().get("flask-app/config")
        self.state["login"] = "denied"
        with self.assertRaises(vs.VaultError):
            self.client().get("flask-app/config")
        out = self.stream.getvalue()
        self.assertIn("secret loaded", out)
        self.assertIn("vault read failed", out)
        for item in ALL_SENSITIVE:
            self.assertNotIn(item, out)

    def test_errors_carry_only_a_category(self):
        self.state["login"] = "denied"
        with self.assertRaises(vs.VaultError) as ctx:
            self.client().get("flask-app/config")
        self.assertEqual(ctx.exception.category, "auth_denied")
        self.assertEqual(ctx.exception.status, 403)
        self.assertNotIn(SECRET_VALUE, str(ctx.exception))
        self.assertNotIn(SECRET_VALUE, repr(ctx.exception))

    def test_missing_secret_and_unreachable_vault(self):
        with self.assertRaises(vs.VaultError) as ctx:
            self.client().get("flask-app/does-not-exist")
        self.assertEqual(ctx.exception.category, "secret_missing")
        with self.assertRaises(vs.VaultError) as ctx:
            self.client(port=1).get("flask-app/config")
        self.assertEqual(ctx.exception.category, "vault_unreachable")

    def test_redirects_are_not_followed(self):
        self.state["login"] = "redirect"
        with self.assertRaises(vs.VaultError) as ctx:
            self.client().get("flask-app/config")
        self.assertEqual(ctx.exception.category, "vault_redirect")

    def test_plain_http_requires_explicit_opt_in(self):
        with self.assertRaises(vs.VaultError) as ctx:
            vs.VaultSecrets(f"http://127.0.0.1:{self.port}", "flask-app", self.jwt_path)
        self.assertEqual(ctx.exception.category, "config_insecure_transport")

    def test_cache_avoids_repeat_calls(self):
        c = self.client(cache_ttl=60)
        c.get("flask-app/config")
        c.get("flask-app/config")
        self.assertEqual(self.state["login_hits"], 1)
        self.assertEqual(self.state["read_hits"], 1)

    def test_relogin_when_token_is_rejected_once(self):
        self.state["read"] = "forbidden_once"
        values = self.client().get("flask-app/config")
        self.assertEqual(values["demo_token"].reveal(), SECRET_VALUE)
        self.assertEqual(self.state["login_hits"], 2)

    def test_persistent_denial_is_reported(self):
        self.state["read"] = "forbidden"
        with self.assertRaises(vs.VaultError) as ctx:
            self.client().get("flask-app/config")
        self.assertEqual(ctx.exception.category, "permission_denied")

    def test_fail_closed_by_default_when_vault_goes_down(self):
        c = self.client(cache_ttl=0.0, stale_grace=0.0)
        c.get("flask-app/config")
        self.state["read"] = "down"
        with self.assertRaises(vs.VaultError) as ctx:
            c.get("flask-app/config")
        self.assertEqual(ctx.exception.category, "vault_unavailable")

    def test_bounded_stale_grace_serves_cached_value(self):
        c = self.client(cache_ttl=0.0, stale_grace=60.0)
        c.get("flask-app/config")
        self.state["read"] = "down"
        self.assertEqual(c.get("flask-app/config")["demo_token"].reveal(), SECRET_VALUE)

    def test_rejects_unsafe_paths(self):
        c = self.client()
        for bad in ("../x", "/abs", "a/../b", "a//b", "a b", ""):
            with self.assertRaises(vs.VaultError):
                c.get(bad)

    def test_get_value_reports_missing_key_and_empty_value(self):
        c = self.client()
        self.assertEqual(c.get_value("flask-app/config", "demo_token").reveal(), SECRET_VALUE)
        with self.assertRaises(vs.VaultError) as ctx:
            c.get_value("flask-app/config", "no_such_key")
        self.assertEqual(ctx.exception.category, "key_missing")
        self.state["payload"] = {"demo_token": ""}
        with self.assertRaises(vs.VaultError) as ctx:
            self.client().get_value("flask-app/config", "demo_token")
        self.assertEqual(ctx.exception.category, "secret_invalid")

    def test_non_string_or_empty_payloads_are_rejected(self):
        for payload in ({"demo_token": {"nested": "x"}}, {"demo_token": 5}, {"demo_token": None}, {}):
            self.state["payload"] = payload
            with self.assertRaises(vs.VaultError) as ctx:
                self.client().get("flask-app/config")
            self.assertEqual(ctx.exception.category, "secret_invalid")

    def test_failure_backoff_stops_hammering_then_recovers(self):
        c = self.client(cache_ttl=0.0, failure_backoff=0.3)
        c.get("flask-app/config")
        self.state["read"] = "down"
        with self.assertRaises(vs.VaultError) as first:
            c.get("flask-app/config")
        hits = self.state["read_hits"]
        with self.assertRaises(vs.VaultError) as second:
            c.get("flask-app/config")
        self.assertEqual(second.exception.category, first.exception.category)
        self.assertEqual(self.state["read_hits"], hits)
        time.sleep(0.4)
        self.state["read"] = "ok"
        self.assertEqual(c.get("flask-app/config")["demo_token"].reveal(), SECRET_VALUE)
        self.assertGreater(self.state["read_hits"], hits)

    def test_stale_value_inside_backoff_and_error_after_the_window(self):
        c = self.client(cache_ttl=0.0, stale_grace=0.5, failure_backoff=5.0)
        c.get("flask-app/config")
        self.state["read"] = "down"
        self.assertEqual(c.get("flask-app/config")["demo_token"].reveal(), SECRET_VALUE)
        hits = self.state["read_hits"]
        self.assertEqual(c.get("flask-app/config")["demo_token"].reveal(), SECRET_VALUE)
        self.assertEqual(self.state["read_hits"], hits)
        time.sleep(0.6)
        with self.assertRaises(vs.VaultError):
            c.get("flask-app/config")

    def test_negative_failure_backoff_is_rejected(self):
        with self.assertRaises(vs.VaultError) as ctx:
            self.client(failure_backoff=-1)
        self.assertEqual(ctx.exception.category, "config_invalid_failure_backoff")


if __name__ == "__main__":
    unittest.main()

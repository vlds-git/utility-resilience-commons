#!/usr/bin/env python3
"""Offline tests for iac/shared/probe/probe.py (1.0.0).

What is exercised: AWS SigV4 against the published S3 example vector, each
storage adapter against a local HTTP stand-in that speaks the subset of the
provider REST dialect the probe uses, the full probe run in local mode and the
negative path of the egress check. What is NOT exercised: real cloud endpoints,
IAM/RBAC, private endpoints, provider DNS or the boot sequence of an image.
"""
import hashlib
import http.server
import importlib.util
import json
import socket
import tempfile
import threading
import unittest
import urllib.parse
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("probe", ROOT / "iac/shared/probe/probe.py")
probe = importlib.util.module_from_spec(spec)
spec.loader.exec_module(probe)

class FakeObjectServer(http.server.ThreadingHTTPServer):
    """Versioned object store speaking minimal S3 / Azure Blob / GCS JSON dialects."""

    def __init__(self, dialect):
        self.dialect, self.objects, self.counter, self.seen = dialect, {}, 0, []
        super().__init__(("127.0.0.1", 0), Handler)

    def store(self, key, data):
        self.counter += 1
        self.objects.setdefault(key, []).append((str(self.counter), data))
        return str(self.counter)

    def fetch(self, key, version):
        versions = self.objects.get(key, [])
        if version:
            versions = [v for v in versions if v[0] == version]
        return versions[-1][1] if versions else None

class Handler(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _auth_ok(self):
        h = self.headers.get("Authorization", "")
        d = self.server.dialect
        if d == "s3":
            return h.startswith("AWS4-HMAC-SHA256 Credential=AKIDTEST/") and \
                "x-amz-security-token" in h and self.headers.get("x-amz-content-sha256")
        return h == "Bearer test-token"

    def _send(self, code, body=b"", headers=None):
        self.send_response(code)
        for k, v in (headers or {}).items():
            self.send_header(k, v)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _parse(self):
        u = urllib.parse.urlparse(self.path)
        return u.path, dict(urllib.parse.parse_qsl(u.query))

    def do_PUT(self):
        path, _ = self._parse()
        self.server.seen.append(("PUT", path, dict(self.headers)))
        if not self._auth_ok():
            return self._send(403)
        data = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        if self.server.dialect == "s3":
            v = self.server.store(urllib.parse.unquote(path.lstrip("/")), data)
            return self._send(200, headers={"x-amz-version-id": v})
        if self.server.dialect == "azure":
            if self.headers.get("x-ms-blob-type") != "BlockBlob" or not self.headers.get("x-ms-version"):
                return self._send(400)
            v = self.server.store(urllib.parse.unquote(path.split("/", 2)[2]), data)
            return self._send(201, headers={"x-ms-version-id": v})
        return self._send(405)

    def do_POST(self):
        path, q = self._parse()
        if self.server.dialect != "gcs" or not path.startswith("/upload/storage/v1/b/"):
            return self._send(404)
        if not self._auth_ok():
            return self._send(401)
        data = self.rfile.read(int(self.headers.get("Content-Length", 0)))
        g = self.server.store(q["name"], data)
        return self._send(200, json.dumps({"name": q["name"], "generation": g}).encode())

    def do_GET(self):
        path, q = self._parse()
        if not self._auth_ok():
            return self._send(401 if self.server.dialect == "gcs" else 403)
        d = self.server.dialect
        if d == "s3":
            key, version = urllib.parse.unquote(path.lstrip("/")), q.get("versionId")
        elif d == "azure":
            key, version = urllib.parse.unquote(path.split("/", 2)[2]), q.get("versionid")
        else:
            key, version = urllib.parse.unquote(path.rsplit("/o/", 1)[1]), q.get("generation")
        data = self.server.fetch(key, version)
        return self._send(200, data) if data is not None else self._send(404)

def serve(dialect):
    s = FakeObjectServer(dialect)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, f"http://127.0.0.1:{s.server_address[1]}"

def local_cfg(**over):
    cfg = {"cloud": "local", "run_id": "test-run", "zone": "invalid",
           "expect_name": "localhost", "expect_ip": "127.0.0.1", "public_name": "localhost",
           "egress_targets": [("192.0.2.1", 443)], "egress_timeout": 0.5,
           "storage_attempts": 2, "storage_delay": 0.01}
    cfg.update(over)
    return cfg

class SigV4Vector(unittest.TestCase):
    def test_published_s3_get_object_example(self):
        h = probe.sigv4_headers(
            "GET", "examplebucket.s3.amazonaws.com", "/test.txt", {},
            {"Range": "bytes=0-9"}, b"", "AKIAIOSFODNN7EXAMPLE",
            "wJalrXUtnFEMI/K7MDENG/bPxRfiCYEXAMPLEKEY", "us-east-1", "s3", "20130524T000000Z")
        self.assertIn("SignedHeaders=host;range;x-amz-content-sha256;x-amz-date", h["authorization"])
        self.assertTrue(h["authorization"].endswith(
            "Signature=f0e8bdb87c964420e857bd35b5d6ed310bd44f0170aba48dd91039c6036bdb41"))

    def test_signature_changes_with_query(self):
        args = ("GET", "b.s3.us-east-2.amazonaws.com", "/k", {}, {}, b"", "A", "S",
                "us-east-2", "s3", "20260101T000000Z")
        a = probe.sigv4_headers(*args)["authorization"]
        args2 = args[:3] + ({"versionId": "v1"},) + args[4:]
        self.assertNotEqual(a, probe.sigv4_headers(*args2)["authorization"])

class Adapters(unittest.TestCase):
    def roundtrip(self, store, server):
        v1 = store.put("probe/r/payload.json", b"one")
        store.put("probe/r/payload.json", b"two")
        self.assertEqual(store.get("probe/r/payload.json"), b"two")
        self.assertEqual(store.get("probe/r/payload.json", v1), b"one")
        self.assertIn(store.anonymous_get("probe/r/payload.json"), (401, 403))
        server.shutdown()
        server.server_close()

    def test_aws_adapter(self):
        server, url = serve("s3")
        s = probe.AwsS3("bkt", "us-east-2", endpoint=url)
        s._creds = {"ak": "AKIDTEST", "sk": "secret", "tok": "session", "exp": 4e9}
        self.roundtrip(s, server)

    def test_azure_adapter(self):
        server, url = serve("azure")
        s = probe.AzureBlob("acct", "probe", endpoint=url)
        s._tok = ("test-token", 4e9)
        self.roundtrip(s, server)

    def test_gcs_adapter(self):
        server, url = serve("gcs")
        s = probe.GcpStorage("bkt", endpoint=url)
        s._tok = ("test-token", 4e9)
        self.roundtrip(s, server)

class FullRun(unittest.TestCase):
    def test_local_probe_passes(self):
        with tempfile.TemporaryDirectory() as d:
            cfg = local_cfg()
            report = probe.Probe(cfg, probe.LocalStore(d)).run()
        by_id = {r["id"]: r["status"] for r in report["results"]}
        self.assertEqual(report["failed"], 0, report)
        self.assertEqual(by_id["C04-public-dns-observed"], "OBSERVED")
        self.assertEqual(by_id["C07-storage-version-restore"], "PASS")

    def test_egress_check_fails_when_reachable(self):
        listener = socket.socket()
        listener.bind(("127.0.0.1", 0))
        listener.listen(1)
        port = listener.getsockname()[1]
        with tempfile.TemporaryDirectory() as d:
            cfg = local_cfg(egress_targets=[("127.0.0.1", port)])
            report = probe.Probe(cfg, probe.LocalStore(d)).run()
        listener.close()
        by_id = {r["id"]: r["status"] for r in report["results"]}
        self.assertEqual(by_id["C03-internet-egress-denied"], "FAIL")

    def test_dns_mismatch_fails(self):
        with tempfile.TemporaryDirectory() as d:
            report = probe.Probe(local_cfg(expect_ip="10.0.0.99"), probe.LocalStore(d)).run()
        by_id = {r["id"]: r["status"] for r in report["results"]}
        self.assertEqual(by_id["C01-dns-private-name"], "FAIL")

    def test_restore_fails_without_versions(self):
        class NoVersions(probe.LocalStore):
            def put(self, key, data):
                super().put(key, data)
                return None
        with tempfile.TemporaryDirectory() as d:
            report = probe.Probe(local_cfg(), NoVersions(d)).run()
        by_id = {r["id"]: r["status"] for r in report["results"]}
        self.assertEqual(by_id["C07-storage-version-restore"], "FAIL")

    def test_emit_markers(self):
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / "serial.log"
            probe.emit({"failed": 0}, [str(out)])
            text = out.read_text()
        self.assertTrue(text.startswith(probe.BEGIN) and text.strip().endswith(probe.END))

class Packaging(unittest.TestCase):
    def test_probe_is_template_safe_and_small(self):
        src = (ROOT / "iac/shared/probe/probe.py").read_bytes()
        import gzip, base64
        packed = base64.b64encode(gzip.compress(src))
        tpl = (ROOT / "iac/shared/probe/boot.sh.tftpl").read_text()
        rendered_estimate = len(tpl) + len(packed) + 400
        self.assertLess(rendered_estimate, 16 * 1024, "AWS user_data limit is 16 KB")
        self.assertNotIn(b"AR01ENV", src)
        names = set(__import__("re").findall(r"\$\{([a-z_0-9]+)\}", tpl))
        self.assertEqual(names, {"probe_gz_b64", "cloud", "zone", "expect_name", "expect_ip",
                                 "bucket", "account", "container", "region", "client_id",
                                 "egress_targets"})
        self.assertNotIn("%{", tpl)
        print(f"\n  rendered boot script estimate: {rendered_estimate} bytes; "
              f"probe sha256 {hashlib.sha256(src).hexdigest()[:16]}")

if __name__ == "__main__":
    unittest.main(verbosity=2)

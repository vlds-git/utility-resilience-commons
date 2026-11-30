#!/usr/bin/env python3
"""AR-01 1.0.0 synthetic in-cloud probe.

Runs once at first boot of the optional lab VM (deploy_probe = true) and checks
behaviour that a plan cannot prove: private DNS answers, denied internet egress,
authenticated storage access over the private path, anonymous access denial and
restore of a previous object version.

Scope limits:
- Synthetic payload only. No real utility data, no OT protocol, no control logic.
- Uses only the Python standard library so the image needs no package download.
- Results are printed between markers to stdout and the first serial port, so the
  operator retrieves them through the provider control plane (console output),
  without opening any inbound administration path.
- A PASS describes this lab VM at this moment. It is not evidence of isolation,
  of an air gap or of recovery of a production service.
"""
import argparse
import datetime
import hashlib
import hmac
import json
import os
import socket
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path

VERSION = "1.0.0"
BEGIN = "AR01-PROBE-RESULT-BEGIN"
END = "AR01-PROBE-RESULT-END"

class HttpResult:
    def __init__(self, status, headers, body):
        self.status = status
        self.headers = {k.lower(): v for k, v in headers.items()}
        self.body = body

def http(method, url, headers=None, body=None, timeout=10):
    """Plain urllib request that returns status codes instead of raising."""
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(req, timeout=timeout) as r:
            return HttpResult(r.status, dict(r.headers), r.read())
    except urllib.error.HTTPError as e:
        return HttpResult(e.code, dict(e.headers or {}), e.read() if e.fp else b"")

# ---------------------------------------------------------------- AWS SigV4
def _sha256_hex(data):
    return hashlib.sha256(data).hexdigest()

def _hmac(key, msg):
    return hmac.new(key, msg.encode(), hashlib.sha256).digest()

def canonical_query_string(query):
    return "&".join(
        f"{urllib.parse.quote(k, safe='-_.~')}={urllib.parse.quote(v, safe='-_.~')}"
        for k, v in sorted(query.items()))

def sigv4_headers(method, host, path, query, headers, payload, access_key, secret_key,
                  region, service, amz_date, session_token=None):
    """Return headers including Authorization for an AWS Signature Version 4 request.

    Verified offline against the published S3 'GET Object' example vector
    (tests/test_probe.py). Path must already be URI-encoded except '/'.
    """
    payload_hash = _sha256_hex(payload)
    all_headers = {k.lower(): str(v).strip() for k, v in headers.items()}
    all_headers["host"] = host
    all_headers["x-amz-date"] = amz_date
    all_headers.setdefault("x-amz-content-sha256", payload_hash)
    if session_token:
        all_headers["x-amz-security-token"] = session_token
    signed = sorted(all_headers)
    canonical_headers = "".join(f"{k}:{all_headers[k]}\n" for k in signed)
    signed_headers = ";".join(signed)
    canonical_query = canonical_query_string(query)
    canonical_request = "\n".join([method, path, canonical_query, canonical_headers,
                                   signed_headers, all_headers["x-amz-content-sha256"]])
    date = amz_date[:8]
    scope = f"{date}/{region}/{service}/aws4_request"
    string_to_sign = "\n".join(["AWS4-HMAC-SHA256", amz_date, scope,
                                _sha256_hex(canonical_request.encode())])
    k = _hmac(("AWS4" + secret_key).encode(), date)
    k = _hmac(k, region)
    k = _hmac(k, service)
    k = _hmac(k, "aws4_request")
    signature = hmac.new(k, string_to_sign.encode(), hashlib.sha256).hexdigest()
    all_headers["authorization"] = (
        f"AWS4-HMAC-SHA256 Credential={access_key}/{scope}, "
        f"SignedHeaders={signed_headers}, Signature={signature}")
    return all_headers

# ---------------------------------------------------------------- storage adapters
class Store:
    """Interface: put -> version id, get(version) -> bytes, anonymous_get -> status."""
    name = "abstract"

    def put(self, key, data):
        raise NotImplementedError

    def get(self, key, version=None):
        raise NotImplementedError

    def anonymous_get(self, key):
        raise NotImplementedError

class AwsS3(Store):
    name = "aws-s3"

    def __init__(self, bucket, region, endpoint=None, imds="http://169.254.169.254"):
        self.bucket, self.region, self.imds = bucket, region, imds
        self.endpoint = endpoint or f"https://{bucket}.s3.{region}.amazonaws.com"
        self.host = urllib.parse.urlparse(self.endpoint).netloc
        self._creds = None

    def creds(self):
        if self._creds and self._creds["exp"] > time.time() + 300:
            return self._creds
        tok = http("PUT", self.imds + "/latest/api/token",
                   {"X-aws-ec2-metadata-token-ttl-seconds": "3600"}, b"").body.decode()
        h = {"X-aws-ec2-metadata-token": tok}
        base = self.imds + "/latest/meta-data/iam/security-credentials/"
        role = http("GET", base, h).body.decode().split("\n")[0].strip()
        if not role:
            raise RuntimeError("no instance profile role visible in IMDS")
        c = json.loads(http("GET", base + role, h).body)
        exp = datetime.datetime.strptime(c["Expiration"], "%Y-%m-%dT%H:%M:%SZ")
        self._creds = {"ak": c["AccessKeyId"], "sk": c["SecretAccessKey"], "tok": c["Token"],
                       "exp": exp.replace(tzinfo=datetime.timezone.utc).timestamp()}
        return self._creds

    def _req(self, method, key, query=None, body=b"", sign=True):
        query = query or {}
        path = "/" + urllib.parse.quote(key, safe="/-_.~")
        url = self.endpoint + path + ("?" + canonical_query_string(query) if query else "")
        headers = {}
        if sign:
            c = self.creds()
            amz_date = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            headers = sigv4_headers(method, self.host, path, query, {}, body, c["ak"], c["sk"],
                                    self.region, "s3", amz_date, c["tok"])
            headers.pop("host", None)
        return http(method, url, headers, body if method == "PUT" else None)

    def put(self, key, data):
        r = self._req("PUT", key, body=data)
        if r.status != 200:
            raise RuntimeError(f"S3 PUT {r.status}: {r.body[:200]!r}")
        return r.headers.get("x-amz-version-id")

    def get(self, key, version=None):
        r = self._req("GET", key, {"versionId": version} if version else None)
        if r.status != 200:
            raise RuntimeError(f"S3 GET {r.status}: {r.body[:200]!r}")
        return r.body

    def anonymous_get(self, key):
        return self._req("GET", key, sign=False).status

class AzureBlob(Store):
    name = "azure-blob"
    API = "2021-08-06"

    def __init__(self, account, container, endpoint=None, imds="http://169.254.169.254", client_id=""):
        self.container, self.imds, self.client_id = container, imds, client_id
        self.endpoint = endpoint or f"https://{account}.blob.core.windows.net"
        self._tok = None

    def token(self):
        if self._tok and self._tok[1] > time.time() + 300:
            return self._tok[0]
        params = {"api-version": "2018-02-01", "resource": "https://storage.azure.com/"}
        if self.client_id:
            params["client_id"] = self.client_id
        q = urllib.parse.urlencode(params)
        r = http("GET", f"{self.imds}/metadata/identity/oauth2/token?{q}", {"Metadata": "true"})
        if r.status != 200:
            raise RuntimeError(f"managed identity token {r.status}")
        d = json.loads(r.body)
        self._tok = (d["access_token"], float(d.get("expires_on", time.time() + 600)))
        return self._tok[0]

    def _url(self, key, version=None):
        u = f"{self.endpoint}/{self.container}/{urllib.parse.quote(key)}"
        return u + ("?versionid=" + urllib.parse.quote(version) if version else "")

    def _h(self, extra=None):
        h = {"Authorization": "Bearer " + self.token(), "x-ms-version": self.API}
        h.update(extra or {})
        return h

    def put(self, key, data):
        r = http("PUT", self._url(key), self._h({"x-ms-blob-type": "BlockBlob"}), data)
        if r.status != 201:
            raise RuntimeError(f"Blob PUT {r.status}: {r.body[:200]!r}")
        return r.headers.get("x-ms-version-id")

    def get(self, key, version=None):
        r = http("GET", self._url(key, version), self._h())
        if r.status != 200:
            raise RuntimeError(f"Blob GET {r.status}: {r.body[:200]!r}")
        return r.body

    def list_versions(self, prefix):
        q = urllib.parse.urlencode({"restype": "container", "comp": "list",
                                    "prefix": prefix, "include": "versions"})
        r = http("GET", f"{self.endpoint}/{self.container}?{q}", self._h())
        root = ET.fromstring(r.body)
        return [b.findtext("VersionId") for b in root.iter("Blob")]

    def anonymous_get(self, key):
        return http("GET", self._url(key), {"x-ms-version": self.API}).status

class GcpStorage(Store):
    name = "gcp-storage"

    def __init__(self, bucket, endpoint="https://storage.googleapis.com",
                 metadata="http://metadata.google.internal"):
        self.bucket, self.endpoint, self.metadata = bucket, endpoint, metadata
        self._tok = None

    def token(self):
        if self._tok and self._tok[1] > time.time() + 300:
            return self._tok[0]
        r = http("GET", self.metadata +
                 "/computeMetadata/v1/instance/service-accounts/default/token",
                 {"Metadata-Flavor": "Google"})
        if r.status != 200:
            raise RuntimeError(f"metadata token {r.status}")
        d = json.loads(r.body)
        self._tok = (d["access_token"], time.time() + int(d.get("expires_in", 300)))
        return self._tok[0]

    def put(self, key, data):
        q = urllib.parse.urlencode({"uploadType": "media", "name": key})
        r = http("POST", f"{self.endpoint}/upload/storage/v1/b/{self.bucket}/o?{q}",
                 {"Authorization": "Bearer " + self.token(),
                  "Content-Type": "application/octet-stream"}, data)
        if r.status != 200:
            raise RuntimeError(f"GCS upload {r.status}: {r.body[:200]!r}")
        return str(json.loads(r.body)["generation"])

    def _obj(self, key):
        return f"{self.endpoint}/storage/v1/b/{self.bucket}/o/{urllib.parse.quote(key, safe='')}"

    def get(self, key, version=None):
        q = {"alt": "media"}
        if version:
            q["generation"] = version
        r = http("GET", self._obj(key) + "?" + urllib.parse.urlencode(q),
                 {"Authorization": "Bearer " + self.token()})
        if r.status != 200:
            raise RuntimeError(f"GCS GET {r.status}: {r.body[:200]!r}")
        return r.body

    def anonymous_get(self, key):
        return http("GET", self._obj(key) + "?alt=media").status

class LocalStore(Store):
    """Filesystem stand-in with object versions; used only by offline tests."""
    name = "local-versioned-directory"

    def __init__(self, root):
        self.root = Path(root)

    def put(self, key, data):
        d = self.root / key
        d.mkdir(parents=True, exist_ok=True)
        version = f"{time.time_ns()}-{uuid.uuid4().hex[:6]}"
        (d / version).write_bytes(data)
        return version

    def get(self, key, version=None):
        d = self.root / key
        version = version or sorted(p.name for p in d.iterdir())[-1]
        return (d / version).read_bytes()

    def anonymous_get(self, key):
        return 403

# ---------------------------------------------------------------- checks
def retry(fn, attempts, delay):
    last = None
    for i in range(attempts):
        try:
            return fn()
        except Exception as e:  # noqa: BLE001 - recorded in the result
            last = e
            time.sleep(delay * (i + 1))
    raise last

class Probe:
    def __init__(self, cfg, store):
        self.cfg, self.store, self.results = cfg, store, []

    def record(self, cid, status, detail):
        self.results.append({"id": cid, "status": status, "detail": detail,
                             "at_utc": datetime.datetime.now(datetime.timezone.utc).isoformat()})

    def check(self, cid, fn):
        try:
            status, detail = fn()
        except Exception as e:  # noqa: BLE001
            status, detail = "FAIL", f"{type(e).__name__}: {e}"
        self.record(cid, status, detail)

    def c01_private_name(self):
        ips = sorted({a[4][0] for a in socket.getaddrinfo(self.cfg["expect_name"], None,
                                                          socket.AF_INET)})
        ok = ips == [self.cfg["expect_ip"]]
        return ("PASS" if ok else "FAIL"), f"{self.cfg['expect_name']} -> {ips}"

    def c02_unknown_name(self):
        name = f"absent-{uuid.uuid4().hex[:8]}.{self.cfg['zone']}"
        try:
            socket.getaddrinfo(name, None)
        except socket.gaierror as e:
            return "PASS", f"{name} not resolved ({e.errno})"
        return "FAIL", f"{name} unexpectedly resolved"

    def c03_internet_egress_denied(self):
        reached = []
        for host, port in self.cfg["egress_targets"]:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(self.cfg["egress_timeout"])
            try:
                s.connect((host, port))
                reached.append(f"{host}:{port}")
            except OSError:
                pass
            finally:
                s.close()
        targets = [f"{h}:{p}" for h, p in self.cfg["egress_targets"]]
        if reached:
            return "FAIL", f"TCP connection established to {reached}"
        return "PASS", f"No TCP connection to {targets} within {self.cfg['egress_timeout']}s"

    def c04_public_dns_observed(self):
        # Platform DNS is a documented exception (S06-S08). Recorded, not asserted.
        try:
            ips = sorted({a[4][0] for a in socket.getaddrinfo(self.cfg["public_name"], None,
                                                              socket.AF_INET)})
            return "OBSERVED", f"{self.cfg['public_name']} resolved to {ips} via platform DNS"
        except socket.gaierror as e:
            return "OBSERVED", f"{self.cfg['public_name']} not resolved ({e.errno})"

    def storage_checks(self):
        run = self.cfg["run_id"]
        key = f"probe/{run}/payload.json"
        payload = json.dumps({"dataset": "synthetic", "service": "support-portal",
                              "package": "AR-01", "run": run}, sort_keys=True).encode()
        expected = hashlib.sha256(payload).hexdigest()
        attempts, delay = self.cfg["storage_attempts"], self.cfg["storage_delay"]
        state = {}

        def c05():
            v1 = retry(lambda: self.store.put(key, payload), attempts, delay)
            got = retry(lambda: self.store.get(key), attempts, delay)
            state["v1"] = v1
            ok = hashlib.sha256(got).hexdigest() == expected
            return ("PASS" if ok else "FAIL"), f"write/read over {self.store.name}; version={v1}"
        self.check("C05-storage-authenticated-write-read", c05)

        def c06():
            code = self.store.anonymous_get(key)
            ok = 400 <= code < 500
            return ("PASS" if ok else "FAIL"), f"anonymous GET returned HTTP {code}"
        self.check("C06-storage-anonymous-denied", c06)

        def c07():
            if not state.get("v1"):
                return "FAIL", "no version id from C05; versioning not observable"
            self.store.put(key, payload + b"\n#simulated-corruption")
            current = self.store.get(key)
            if hashlib.sha256(current).hexdigest() == expected:
                return "FAIL", "corruption not detectable by manifest hash"
            previous = self.store.get(key, state["v1"])
            if hashlib.sha256(previous).hexdigest() != expected:
                return "FAIL", "previous version does not match manifest"
            self.store.put(key, previous)
            ok = hashlib.sha256(self.store.get(key)).hexdigest() == expected
            return (("PASS" if ok else "FAIL"),
                    "corrupted current version detected; prior version restored as current")
        self.check("C07-storage-version-restore", c07)

    def run(self):
        self.check("C01-dns-private-name", self.c01_private_name)
        self.check("C02-dns-unknown-name", self.c02_unknown_name)
        self.check("C03-internet-egress-denied", self.c03_internet_egress_denied)
        self.check("C04-public-dns-observed", self.c04_public_dns_observed)
        self.storage_checks()
        failed = sum(r["status"] == "FAIL" for r in self.results)
        report = {
            "probe_version": VERSION, "cloud": self.cfg["cloud"], "run_id": self.cfg["run_id"],
            "hostname": socket.gethostname(), "python": sys.version.split()[0],
            "scope": "synthetic lab probe; not isolation, OT or production recovery evidence",
            "results": self.results, "failed": failed,
            "passed": sum(r["status"] == "PASS" for r in self.results),
            "observed": sum(r["status"] == "OBSERVED" for r in self.results),
        }
        return report

def emit(report, serial_paths):
    text = f"{BEGIN}\n{json.dumps(report, sort_keys=True)}\n{END}\n"
    sys.stdout.write(text)
    sys.stdout.flush()
    for p in serial_paths:
        try:
            with open(p, "w") as f:
                f.write(text)
        except OSError:
            pass

def config_from_env():
    env = os.environ
    targets = env.get("AR01_EGRESS_TARGETS", "1.1.1.1:443,9.9.9.9:443")
    return {
        "cloud": env.get("AR01_CLOUD", "local"),
        "run_id": env.get("AR01_RUN_ID") or datetime.datetime.now(
            datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:6],
        "zone": env.get("AR01_ZONE", "ar01.test"),
        "expect_name": env.get("AR01_EXPECT_NAME", "recovery.ar01.test"),
        "expect_ip": env.get("AR01_EXPECT_IP", "10.77.10.10"),
        "public_name": env.get("AR01_PUBLIC_NAME", "example.com"),
        "egress_targets": [(t.rsplit(":", 1)[0], int(t.rsplit(":", 1)[1]))
                           for t in targets.split(",") if t],
        "egress_timeout": float(env.get("AR01_EGRESS_TIMEOUT", "3")),
        "storage_attempts": int(env.get("AR01_STORAGE_ATTEMPTS", "12")),
        "storage_delay": float(env.get("AR01_STORAGE_DELAY", "10")),
        "bucket": env.get("AR01_BUCKET", ""),
        "account": env.get("AR01_ACCOUNT", ""),
        "container": env.get("AR01_CONTAINER", ""),
        "region": env.get("AR01_REGION", ""),
        "client_id": env.get("AR01_CLIENT_ID", ""),
    }

def build_store(cfg, local_root=None):
    c = cfg["cloud"]
    if c == "aws":
        return AwsS3(cfg["bucket"], cfg["region"])
    if c == "azure":
        return AzureBlob(cfg["account"], cfg["container"], client_id=cfg["client_id"])
    if c == "google":
        return GcpStorage(cfg["bucket"])
    if c == "local":
        return LocalStore(local_root or tempfile.mkdtemp(prefix="ar01-probe-"))
    raise SystemExit(f"unknown AR01_CLOUD={c}")

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--local-root", help="directory for the local versioned store")
    ap.add_argument("--serial", action="append", default=None,
                    help="serial device path(s); default /dev/ttyS0 in cloud mode")
    args = ap.parse_args(argv)
    cfg = config_from_env()
    store = build_store(cfg, args.local_root)
    serial = args.serial if args.serial is not None else (
        ["/dev/ttyS0"] if cfg["cloud"] != "local" else [])
    report = Probe(cfg, store).run()
    emit(report, serial)
    if cfg["cloud"] != "local":
        try:
            store.put(f"probe/{cfg['run_id']}/result.json",
                      json.dumps(report, sort_keys=True).encode())
        except Exception:  # noqa: BLE001 - result is already on the serial console
            pass
    return 1 if report["failed"] else 0

if __name__ == "__main__":
    raise SystemExit(main())

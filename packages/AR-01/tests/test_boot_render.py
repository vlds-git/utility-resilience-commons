#!/usr/bin/env python3
"""Render iac/shared/probe/boot.sh.tftpl the way templatefile() would and run it.

The rendering here is an emulation (simple ${name} substitution plus the same
base64(gzip(file)) encoding used in the Terraform roots). Paths /opt/ar01 and
/var/log are redirected to a temporary directory and AR01_CLOUD=local, so the
script exercises decoding, environment loading, probe execution, the result
markers and the run-once marker without root, cloud APIs or network egress.
"""
import base64
import gzip
import json
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TPL = ROOT / "iac/shared/probe/boot.sh.tftpl"
PROBE = ROOT / "iac/shared/probe/probe.py"

def render(values):
    text = TPL.read_text()
    missing = set(re.findall(r"\$\{([a-z_0-9]+)\}", text)) - set(values)
    if missing:
        raise KeyError(missing)
    return re.sub(r"\$\{([a-z_0-9]+)\}", lambda m: str(values[m.group(1)]), text)

class BootRender(unittest.TestCase):
    def test_render_and_run_local(self):
        values = {
            "probe_gz_b64": base64.b64encode(gzip.compress(PROBE.read_bytes())).decode(),
            "cloud": "local", "zone": "invalid", "expect_name": "localhost",
            "expect_ip": "127.0.0.1", "bucket": "", "account": "", "container": "",
            "region": "local", "client_id": "", "egress_targets": "192.0.2.1:443",
        }
        with tempfile.TemporaryDirectory() as d:
            script = render(values).replace("/opt/ar01", d + "/opt").replace("/var/log", d)
            path = Path(d) / "boot.sh"
            path.write_text(script)
            env = {"PATH": "/usr/bin:/bin:/usr/local/bin", "AR01_EGRESS_TIMEOUT": "0.5",
                   "AR01_PUBLIC_NAME": "localhost"}
            first = subprocess.run(["bash", str(path)], env=env, capture_output=True,
                                   text=True, timeout=120)
            self.assertEqual(first.returncode, 0, first.stderr)
            log = (Path(d) / "ar01-probe.log").read_text()
            body = log.split("AR01-PROBE-RESULT-BEGIN\n", 1)[1].split("\nAR01-PROBE-RESULT-END", 1)[0]
            report = json.loads(body)
            self.assertEqual(report["failed"], 0, report)
            self.assertIn("exit=0", log)
            self.assertTrue((Path(d) / "opt/done").exists())
            # second boot must not re-run the probe
            (Path(d) / "ar01-probe.log").unlink()
            second = subprocess.run(["bash", str(path)], env=env, capture_output=True,
                                    text=True, timeout=60)
            self.assertEqual(second.returncode, 0)
            self.assertFalse((Path(d) / "ar01-probe.log").exists())

if __name__ == "__main__":
    unittest.main(verbosity=2)

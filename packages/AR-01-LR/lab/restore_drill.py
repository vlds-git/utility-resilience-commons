#!/usr/bin/env python3
"""AR-01-LR local restore drill (synthetic, loopback-free, no root).

Exercises the recovery logic proposed for a small team: encrypted copies on two
independent media with a manifest, key held by custodians outside the restored
systems, restore of P1 services in dependency waves, and refusal paths for the
failures that matter most (tampered copy, missing key, stale copy, missing
manifest, out-of-order restore).

Not a backup product, not ransomware detection, not a timing benchmark. Elapsed
times are measured on synthetic files in a temporary directory only.
"""
import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("criticality", ROOT / "tools/criticality.py")
crit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(crit)

def sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()

def openssl(args):
    cp = subprocess.run(["openssl"] + args, capture_output=True, text=True)
    if cp.returncode:
        raise RuntimeError(cp.stderr.strip())

class RestoreRefused(Exception):
    pass

class Drill:
    def __init__(self, base, inventory):
        self.base = Path(base)
        self.inv = inventory
        self.res = crit.classify(inventory)
        self.by_id = {s["id"]: s for s in inventory["services"]}
        self.cls = {r["id"]: r for r in self.res["services"]}
        for d in ("source", "media_onsite", "media_offsite", "custody", "restore"):
            (self.base / d).mkdir(parents=True, exist_ok=True)
        self.key = self.base / "custody" / "backup.key"
        self.key.write_bytes(os.urandom(32).hex().encode())
        os.chmod(self.key, 0o600)
        self.restored = set()
        self.timings = {}

    def local_p1(self):
        return [r["id"] for r in self.res["services"] if r["class"] == "P1" and r["strategy"] == "R1"]

    def make_source(self, sid, files=5):
        d = self.base / "source" / sid
        d.mkdir(parents=True, exist_ok=True)
        for i in range(files):
            (d / f"record-{i}.json").write_text(json.dumps(
                {"service": sid, "record": i, "synthetic": True, "pad": os.urandom(256).hex()}))
        return d

    def backup(self, sid, created_at=None):
        src = self.base / "source" / sid
        tmp = self.base / f"{sid}.tar"
        with tarfile.open(tmp, "w") as t:
            t.add(src, arcname=sid)
        plain = sha(tmp)
        manifest = {"service": sid, "created_at": (created_at or datetime.now(timezone.utc)).isoformat(),
                    "plain_sha256": plain, "files": {p.name: sha(p) for p in sorted(src.iterdir())}}
        for media in ("media_onsite", "media_offsite"):
            enc = self.base / media / f"{sid}.tar.enc"
            openssl(["enc", "-aes-256-cbc", "-pbkdf2", "-salt", "-in", str(tmp), "-out", str(enc),
                     "-pass", f"file:{self.key}"])
            m = dict(manifest, cipher_sha256=sha(enc), media=media)
            (self.base / media / f"{sid}.manifest.json").write_text(json.dumps(m, indent=2))
        tmp.unlink()
        return manifest

    def restore(self, sid, key=None, now=None, allow_stale=False):
        key = Path(key) if key else self.key
        for d in self.by_id[sid].get("deps", []):
            if self.cls[d]["class"] == "P1" and d not in self.restored and self.cls[d]["strategy"] == "R1":
                raise RestoreRefused(f"{sid}: dependency {d} not yet restored (wave order)")
        if not key.exists():
            raise RestoreRefused(f"{sid}: backup key unavailable (custody dependency)")
        start, notes = time.monotonic(), []
        for media in ("media_onsite", "media_offsite"):
            mpath = self.base / media / f"{sid}.manifest.json"
            enc = self.base / media / f"{sid}.tar.enc"
            if not mpath.exists():
                notes.append(f"{media}: manifest missing")
                continue
            m = json.loads(mpath.read_text())
            if not enc.exists() or sha(enc) != m["cipher_sha256"]:
                notes.append(f"{media}: ciphertext hash mismatch")
                continue
            age_h = ((now or datetime.now(timezone.utc)) - datetime.fromisoformat(m["created_at"])).total_seconds() / 3600
            if age_h > self.by_id[sid]["rpo_hours"] and not allow_stale:
                notes.append(f"{media}: copy age {age_h:.1f} h exceeds RPO {self.by_id[sid]['rpo_hours']} h")
                continue
            out = self.base / "restore" / f"{sid}.tar"
            openssl(["enc", "-d", "-aes-256-cbc", "-pbkdf2", "-in", str(enc), "-out", str(out),
                     "-pass", f"file:{key}"])
            if sha(out) != m["plain_sha256"]:
                notes.append(f"{media}: plaintext hash mismatch")
                continue
            dest = self.base / "restore" / sid
            shutil.rmtree(dest, ignore_errors=True)
            with tarfile.open(out) as t:
                t.extractall(self.base / "restore", filter="data")
            got = {p.name: sha(p) for p in sorted(dest.iterdir())}
            if got != m["files"]:
                notes.append(f"{media}: restored files differ from manifest")
                continue
            self.restored.add(sid)
            self.timings[sid] = round(time.monotonic() - start, 4)
            return {"service": sid, "media": media, "notes": notes, "age_hours": round(age_h, 3)}
        raise RestoreRefused(f"{sid}: no acceptable copy ({'; '.join(notes)})")

def run(base, inventory):
    results = []

    def test(tid, fn):
        t0 = time.monotonic()
        try:
            detail = fn()
            results.append({"id": tid, "status": "PASS", "seconds": round(time.monotonic() - t0, 4), "detail": detail})
        except Exception as e:  # noqa: BLE001
            results.append({"id": tid, "status": "FAIL", "seconds": round(time.monotonic() - t0, 4),
                            "detail": f"{type(e).__name__}: {e}"})

    dr = Drill(base, inventory)
    p1 = dr.local_p1()

    def d01():
        for sid in p1:
            dr.make_source(sid)
            dr.backup(sid)
        return f"Encrypted copies + manifests on two media for local P1 {p1}"

    def d02():
        bad = sorted(p1, key=lambda s: -len(inventory_deps(inventory, s)))[0]
        try:
            dr.restore(bad)
        except RestoreRefused as e:
            return f"Out-of-order restore refused: {e}"
        raise AssertionError("restore accepted out of wave order")

    def d03():
        order = [s for w in dr.res["p1_recovery_waves"] for s in w if s in p1]
        out = [dr.restore(s) for s in order]
        return {"order": order, "media": {o["service"]: o["media"] for o in out}, "seconds": dr.timings}

    def d04():
        sid = p1[0]
        enc = dr.base / "media_onsite" / f"{sid}.tar.enc"
        data = bytearray(enc.read_bytes())
        data[-1] ^= 0xFF
        enc.write_bytes(bytes(data))
        dr.restored.discard(sid)
        r = dr.restore(sid)
        if r["media"] != "media_offsite":
            raise AssertionError("tampered onsite copy was used")
        return f"Tampered onsite copy rejected; restored from offsite. Notes: {r['notes']}"

    def d05():
        try:
            dr.restore(p1[0], key=dr.base / "custody" / "absent.key")
        except RestoreRefused as e:
            return f"Restore refused without key: {e}"
        raise AssertionError("restore without key accepted")

    def d06():
        sid = p1[-1]
        dr.backup(sid, created_at=datetime.now(timezone.utc) - timedelta(hours=dr.by_id[sid]["rpo_hours"] + 6))
        try:
            dr.restore(sid)
        except RestoreRefused as e:
            r = dr.restore(sid, allow_stale=True)
            return f"Stale copy refused by default ({e}); accepted only with explicit override (age {r['age_hours']} h)"
        raise AssertionError("stale copy accepted silently")

    def d07():
        sid = p1[1]
        for media in ("media_onsite", "media_offsite"):
            (dr.base / media / f"{sid}.manifest.json").unlink()
        try:
            dr.restore(sid)
        except RestoreRefused as e:
            return f"Copies without manifest refused: {e}"
        raise AssertionError("copy without manifest accepted")

    def d08():
        for sid, r in {r["id"]: r for r in dr.res["services"]}.items():
            if r["class"] == "P1" and r["strategy"] != "R1" and (dr.base / "media_onsite" / f"{sid}.tar.enc").exists():
                raise AssertionError(f"external P1 {sid} has a local copy; strategy mismatch")
        ext = [r["id"] for r in dr.res["services"] if r["class"] == "P1" and r["strategy"] != "R1"]
        return f"External/manual P1 {ext} handled by contract/contingency, not local restore"

    for tid, fn in [("D01-backup-two-media", d01), ("D02-wave-order-negative", d02),
                    ("D03-restore-p1-in-waves", d03), ("D04-tampered-copy-fallback", d04),
                    ("D05-missing-key-negative", d05), ("D06-stale-copy-negative", d06),
                    ("D07-missing-manifest-negative", d07), ("D08-external-p1-not-local", d08)]:
        test(tid, fn)
    return results

def inventory_deps(inv, sid):
    return next(s for s in inv["services"] if s["id"] == sid).get("deps", [])

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--inventory", default=str(ROOT / "inventory/example_inventory.json"))
    ap.add_argument("--out", default=str(ROOT / "validation/lab-results.json"))
    a = ap.parse_args(argv)
    inv = json.loads(Path(a.inventory).read_text())
    with tempfile.TemporaryDirectory(prefix="ar01lr-") as d:
        results = run(d, inv)
    report = {"executed_at_utc": datetime.now(timezone.utc).isoformat(),
              "scope": "synthetic files in a temporary directory; not a backup product or timing benchmark",
              "openssl": subprocess.check_output(["openssl", "version"], text=True).strip(),
              "script_sha256": sha(__file__), "results": results,
              "passed": sum(r["status"] == "PASS" for r in results),
              "failed": sum(r["status"] == "FAIL" for r in results)}
    Path(a.out).parent.mkdir(parents=True, exist_ok=True)
    Path(a.out).write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return 1 if report["failed"] else 0

if __name__ == "__main__":
    raise SystemExit(main())

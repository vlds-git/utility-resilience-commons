#!/usr/bin/env python3
"""Extract and evaluate the AR-01 probe result from a serial/console log.

Usage: extract_probe_result.py <console.log> [--out result.json]
Exit 0 only if exactly one complete result block exists, it parses as JSON and
no check has status FAIL. OBSERVED entries are reported, never counted as PASS.
"""
import argparse
import json
import sys
from pathlib import Path

BEGIN = "AR01-PROBE-RESULT-BEGIN"
END = "AR01-PROBE-RESULT-END"
REQUIRED = {"C01-dns-private-name", "C02-dns-unknown-name", "C03-internet-egress-denied",
            "C04-public-dns-observed", "C05-storage-authenticated-write-read",
            "C06-storage-anonymous-denied", "C07-storage-version-restore"}

def extract(text):
    blocks = []
    rest = text
    while BEGIN in rest:
        rest = rest.split(BEGIN, 1)[1]
        if END not in rest:
            break
        body, rest = rest.split(END, 1)
        # Serial consoles may prefix lines with timestamps or carriage returns.
        line = [x for x in body.replace("\r", "").split("\n") if "{" in x]
        if line:
            blocks.append(line[0][line[0].index("{"):])
    return blocks

def evaluate(text):
    blocks = extract(text)
    if not blocks:
        return None, "no complete result block in console output (probe not finished?)"
    reports = []
    for b in blocks:
        try:
            reports.append(json.loads(b))
        except json.JSONDecodeError as e:
            return None, f"result block is not valid JSON: {e}"
    run_ids = {r.get("run_id") for r in reports}
    if len(run_ids) != 1:
        return None, f"multiple probe runs in log: {sorted(map(str, run_ids))}"
    report = reports[-1]
    ids = {r["id"] for r in report.get("results", [])}
    if ids != REQUIRED:
        return report, f"unexpected check set: missing={sorted(REQUIRED - ids)} extra={sorted(ids - REQUIRED)}"
    if report.get("failed"):
        return report, "probe reported FAIL"
    return report, "ok"

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("log")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    report, msg = evaluate(Path(a.log).read_text(errors="replace"))
    if report and a.out:
        Path(a.out).write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({"verdict": msg, "summary": None if not report else
                      {k: report.get(k) for k in ("cloud", "run_id", "passed", "failed", "observed")}}))
    return 0 if msg == "ok" else 1

if __name__ == "__main__":
    sys.exit(main())

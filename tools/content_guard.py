#!/usr/bin/env python3
"""Content guard for Utility Resilience Commons.

Scans text files for material the editorial policy forbids in a public
repository: credentials, real-looking cloud account identifiers, public IP
addresses and e-mail addresses outside documented placeholders.

Usage: python3 -I tools/content_guard.py [ROOT]
Exit code 1 when a finding is reported. False positives are fixed by
using a documented placeholder, or by extending ALLOW_* below in a reviewed
pull request (CODEOWNERS: maintainer).
"""
from __future__ import annotations

import ipaddress
import re
import sys
from pathlib import Path

SKIP_DIRS = {".git", ".terraform", "__pycache__", ".venv", "node_modules"}
SKIP_SUFFIXES = {".png", ".jpg", ".jpeg", ".gif", ".pdf", ".zip", ".ico"}
SKIP_FILES = {"SHA256SUMS.txt", ".terraform.lock.hcl", "content_guard.py"}

SECRET_PATTERNS = {
    "aws-access-key": re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    "private-key": re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"),
    "github-token": re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{36}\b|\bgithub_pat_[A-Za-z0-9_]{40,}\b"),
    "slack-token": re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}\b"),
    "google-api-key": re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"),
    "azure-storage-key": re.compile(r"AccountKey=[A-Za-z0-9+/=]{20,}"),
    "azure-sas": re.compile(r"[?&]sig=[A-Za-z0-9%+/=]{20,}"),
}
# AWS documentation example credentials (used in a SigV4 unit test).
ALLOW_SECRETS = {"AKIAIOSFODNN7EXAMPLE"}

AWS_ACCOUNT = re.compile(r"(?<![\w.-])\d{12}(?![\w.-])")
GUID = re.compile(r"\b[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}\b")
IPV4 = re.compile(r"(?<![\w.])(?:\d{1,3}\.){3}\d{1,3}(?![\w.])")
EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")

ALLOW_GUIDS = {"11111111-2222-3333-4444-555555555555"}
# Documented public endpoints and section numbers that look like IPv4.
ALLOW_IPS = {
    "168.63.129.16",  # Azure platform (WireServer) - documented
    "34.126.0.0",     # Google Private Service Connect range - documented
    "1.1.1.1", "9.9.9.9",  # public DNS resolvers - documented
    "6.2.1.3", "6.2.4.3",  # section numbers in references
}
DOC_NETS = [ipaddress.ip_network(n) for n in (
    "192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24",  # RFC 5737
    "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",      # RFC 1918
    "127.0.0.0/8", "169.254.0.0/16", "0.0.0.0/8", "100.64.0.0/10",
    "199.36.153.8/30",  # Google private.googleapis.com VIPs - documented
)]
ALLOW_EMAIL = re.compile(
    r"@(?:example\.(?:org|com|net)"
    r"|(?:replace[\w-]*|projeto|example[\w-]*)\.iam\.gserviceaccount\.com"
    r"|users\.noreply\.github\.com)$",
    re.IGNORECASE,
)


def is_placeholder_digits(s: str) -> bool:
    digits = s.replace("-", "")
    return len(set(digits)) == 1


def ip_allowed(text: str) -> bool:
    if text in ALLOW_IPS:
        return True
    try:
        ip = ipaddress.ip_address(text)
    except ValueError:
        return True  # not a real address (e.g. 999.1.1.1)
    return any(ip in n for n in DOC_NETS)


def scan_file(path: Path, rel: str) -> list[str]:
    try:
        text = path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return []
    findings: list[str] = []
    for n, line in enumerate(text.splitlines(), 1):
        for kind, rx in SECRET_PATTERNS.items():
            for m in rx.finditer(line):
                if m.group(0) not in ALLOW_SECRETS:
                    findings.append(f"{rel}:{n}: {kind}")
        for m in AWS_ACCOUNT.finditer(line):
            if not is_placeholder_digits(m.group(0)):
                findings.append(f"{rel}:{n}: 12-digit identifier {m.group(0)} (use 000000000000)")
        for m in GUID.finditer(line):
            g = m.group(0).lower()
            if not is_placeholder_digits(g) and g not in ALLOW_GUIDS:
                findings.append(f"{rel}:{n}: GUID {g} (use all-zero GUID)")
        for m in IPV4.finditer(line):
            if not ip_allowed(m.group(0)):
                findings.append(f"{rel}:{n}: public IPv4 {m.group(0)} (use RFC 5737 range)")
        for m in EMAIL.finditer(line):
            if not ALLOW_EMAIL.search(m.group(0)):
                findings.append(f"{rel}:{n}: e-mail address (use example.org)")
    return findings


def main() -> int:
    root = Path(sys.argv[1] if len(sys.argv) > 1 else ".").resolve()
    findings: list[str] = []
    files = 0
    for path in sorted(root.rglob("*")):
        if not path.is_file() or any(p in SKIP_DIRS for p in path.relative_to(root).parts):
            continue
        if path.suffix.lower() in SKIP_SUFFIXES or path.name in SKIP_FILES:
            continue
        rel = path.relative_to(root).as_posix()
        if "/validation/run-" in f"/{rel}":
            continue
        files += 1
        findings.extend(scan_file(path, rel))
    for f in findings:
        print(f"FINDING {f}")
    print(f"content-guard: {files} files scanned, {len(findings)} finding(s)")
    return 1 if findings else 0


if __name__ == "__main__":
    sys.exit(main())

#!/usr/bin/env python3
"""Approximate `terraform fmt -check` for environments without the Terraform CLI.

Checks only two canonical-format rules of hclwrite: two-space indentation per
bracket line and '=' alignment within runs of consecutive single-line
attributes (a multi-line attribute stands alone with one space before '=').
This check approximates terraform fmt: spacing inside expressions, trailing commas,
heredocs and other rules are not checked.
"""
import json
import re
import sys
from pathlib import Path

STRING = re.compile(r'"(?:[^"\\]|\\.)*"')
ASSIGN = re.compile(r'^(\s*)([A-Za-z_][\w\-]*|"[^"]*")(\s*)=(?![=>])')

def strip(line):
    code = STRING.sub('""', line)
    return code.split("#", 1)[0].split("//", 1)[0]

def lint(path):
    issues = []
    level = 0
    lines = Path(path).read_text().split("\n")
    infos = []
    for no, raw in enumerate(lines, 1):
        code = strip(raw)
        s = code.strip()
        opens = sum(code.count(ch) for ch in "([{")
        closes = sum(code.count(ch) for ch in ")]}")
        starts_close = bool(s) and s[0] in ")]}"
        expected = (level - (1 if starts_close else 0)) * 2
        if s and not raw.lstrip().startswith("#"):
            actual = len(raw) - len(raw.lstrip(" "))
            if actual != expected:
                issues.append(f"{path}:{no}: indent {actual}, expected {expected}")
        net = opens - closes
        level += (net > 0) - (net < 0)
        m = ASSIGN.match(raw)
        infos.append({"no": no, "assign": m, "multiline": net > 0, "blank": not s})
    # alignment runs
    run = []

    def flush():
        if len(run) > 1:
            width = max(len(i["assign"].group(2)) for i in run)
            for i in run:
                if len(i["assign"].group(2)) + len(i["assign"].group(3)) != width + 1:
                    issues.append(f"{path}:{i['no']}: '=' not aligned in attribute run")
        elif len(run) == 1 and run[0]["assign"].group(3) != " ":
            issues.append(f"{path}:{run[0]['no']}: single attribute must use one space before '='")
        run.clear()
    prev_indent = None
    for i in infos:
        m = i["assign"]
        if m and not i["multiline"]:
            indent = len(m.group(1))
            if run and indent != prev_indent:
                flush()
            run.append(i)
            prev_indent = indent
        else:
            flush()
            if m and i["multiline"] and m.group(3) != " ":
                issues.append(f"{path}:{i['no']}: multi-line attribute must use one space before '='")
    flush()
    return issues

def main(paths):
    files = []
    for p in paths:
        p = Path(p)
        files += sorted(p.rglob("*.tf")) + sorted(p.rglob("*.tftest.hcl")) if p.is_dir() else [p]
    issues = [x for f in files for x in lint(f)]
    print(json.dumps({"files": len(files), "issues": issues}, indent=2))
    return 1 if issues else 0

if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:] or ["iac"]))

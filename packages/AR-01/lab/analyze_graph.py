#!/usr/bin/env python3
"""AR-01 1.0.0 dependency-graph analysis with alternatives (all/any).

Checks explicit
alternatives, single-point-of-failure (SPOF) detection, cycle detection and a
restore order in waves. The model is a declared hypothesis; the analysis cannot
discover dependencies that were not declared.
"""
import argparse
import json
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def deps_of(node):
    out = list(node.get("all", []))
    for group in node.get("any", []):
        out += group
    return out

def check_cycles(graph):
    state = {}

    def visit(n, path):
        if n not in graph:
            raise ValueError("unknown node " + n)
        if state.get(n) == 1:
            raise ValueError("dependency cycle: " + " -> ".join(path + [n]))
        if state.get(n) == 2:
            return
        state[n] = 1
        for d in deps_of(graph[n]):
            visit(d, path + [n])
        state[n] = 2
    for n in graph:
        visit(n, [])

def closure(graph, root):
    seen, stack = set(), [root]
    while stack:
        for d in deps_of(graph[stack.pop()]):
            if d not in seen:
                seen.add(d)
                stack.append(d)
    return seen

def satisfiable(graph, root, removed=frozenset()):
    memo = {}

    def ok(n):
        if n in removed:
            return False
        if n not in memo:
            node = graph[n]
            memo[n] = all(ok(d) for d in node.get("all", [])) and (
                not node.get("any") or any(all(ok(d) for d in g) for g in node["any"]))
        return memo[n]
    return ok(root)

def spofs(graph, root):
    return sorted(n for n in closure(graph, root) if not satisfiable(graph, root, frozenset({n})))

def restore_waves(graph, root):
    """Topological waves over the full closure (alternatives included)."""
    nodes = closure(graph, root) | {root}
    level = {}

    def lvl(n):
        if n not in level:
            ds = [d for d in deps_of(graph[n]) if d in nodes]
            level[n] = 0 if not ds else 1 + max(lvl(d) for d in ds)
        return level[n]
    for n in nodes:
        lvl(n)
    waves = {}
    for n, v in level.items():
        waves.setdefault(v, []).append(n)
    return [sorted(waves[k]) for k in sorted(waves)]

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default=str(ROOT / "lab/dependencies_v2.json"))
    ap.add_argument("--out", default=str(ROOT / "validation/graph-results.json"))
    args = ap.parse_args()
    model = json.loads(Path(args.model).read_text())
    g, ext = model["target"], set(model["external"])
    results = []

    def test(tid, fn):
        try:
            results.append({"id": tid, "status": "PASS", "detail": fn()})
        except Exception as e:  # noqa: BLE001
            results.append({"id": tid, "status": "FAIL", "detail": f"{type(e).__name__}: {e}"})

    def g05():
        check_cycles(g)
        c = closure(g, "support_app")
        if c & ext:
            raise AssertionError(f"external nodes in closure: {sorted(c & ext)}")
        return f"{len(c)} nodes, acyclic, no external node"

    def g06():
        s = spofs(g, "support_app")
        must = {"recovery_host", "custodians", "site_power", "bootstrap_kit"}
        must_not = {"dns_primary", "dns_secondary", "active_host", "cold_spare_host",
                    "offline_media_onsite", "offline_media_offsite"}
        if not must <= set(s) or set(s) & must_not:
            raise AssertionError(f"unexpected SPOF set {s}")
        return {"spofs": s, "note": "residual risks to document; alternatives remove only modeled SPOFs"}

    def g07():
        bad = json.loads(json.dumps(g))
        bad["backup_catalog"]["all"].append("local_id")
        try:
            check_cycles(bad)
        except ValueError as e:
            return f"Injected catalog->directory dependency rejected: {e}"
        raise AssertionError("cycle not detected")

    def g08():
        waves = restore_waves(g, "support_app")
        pos = {n: i for i, w in enumerate(waves) for n in w}
        order = [("local_dns", "local_id"), ("local_time", "local_pki"),
                 ("restore_verified", "app_data"), ("local_id", "support_app"),
                 ("backup_key", "directory_restore")]
        for a, b in order:
            if not pos[a] < pos[b]:
                raise AssertionError(f"{a} must precede {b}")
        return {"waves": waves}

    def g09():
        bad = json.loads(json.dumps(g))
        bad["local_dns"] = {"all": ["dns_primary"]}
        s = spofs(bad, "support_app")
        if "dns_primary" not in s:
            raise AssertionError("removing the secondary DNS did not create a SPOF")
        return "Removing dns_secondary makes dns_primary a SPOF (regression detected)"

    def g10():
        bad = json.loads(json.dumps(g))
        bad["local_id"]["all"].append("corporate_id")
        bad["corporate_id"] = {}
        if not closure(bad, "support_app") & ext:
            raise AssertionError("external dependency missed")
        return "Injected corporate identity dependency detected; model only"

    for tid, fn in [("G05-v2-closure-acyclic-local", g05), ("G06-v2-spof-inventory", g06),
                    ("G07-v2-catalog-directory-cycle-negative", g07),
                    ("G08-v2-restore-waves", g08), ("G09-v2-secondary-dns-regression-negative", g09),
                    ("G10-v2-external-identity-negative", g10)]:
        test(tid, fn)
    report = {"executed_at_utc": datetime.now(timezone.utc).isoformat(),
              "scope": "declared synthetic model only; no system discovery",
              "model": str(Path(args.model).name), "results": results,
              "passed": sum(r["status"] == "PASS" for r in results),
              "failed": sum(r["status"] == "FAIL" for r in results)}
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report, indent=2))
    raise SystemExit(bool(report["failed"]))

if __name__ == "__main__":
    main()

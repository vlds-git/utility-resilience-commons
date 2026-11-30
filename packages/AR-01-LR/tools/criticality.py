#!/usr/bin/env python3
"""AR-01-LR criticality classifier and recovery-wave planner.

Input: an inventory JSON (see inventory/example_inventory.json) and the rubric
(criteria/criticality_rubric.json). Output: per-service class (P1/P2/P3), the
reason, dependency inversions, proposed elevations, recovery strategy family,
OT/owner flags and recovery waves for P1.

The tool does not decide. Every result is PROVISIONAL until the service owner
validates impacts and tolerances; services marked ot_boundary require OT review.
"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
IMPACTS = ("impact_ops", "impact_safety_comms", "impact_obligation", "impact_financial")
EXTERNAL = {"vendor", "saas", "carrier"}

def validate(inv):
    errors, ids = [], set()
    for s in inv["services"]:
        sid = s.get("id", "?")
        if sid in ids:
            errors.append(f"{sid}: duplicate id")
        ids.add(sid)
        for k in IMPACTS:
            if not isinstance(s.get(k), int) or not 0 <= s[k] <= 3:
                errors.append(f"{sid}: {k} must be an integer 0..3")
        if not isinstance(s.get("mtd_hours"), (int, float)) or s["mtd_hours"] < 0:
            errors.append(f"{sid}: mtd_hours must be >= 0")
    for s in inv["services"]:
        for d in s.get("deps", []):
            if d not in ids:
                errors.append(f"{s['id']}: unknown dependency {d}")
    return errors

def base_class(s):
    ops, saf, mtd = s["impact_ops"], s["impact_safety_comms"], s["mtd_hours"]
    if (ops >= 3 or saf >= 3 or (ops >= 2 and saf >= 2)) and mtd <= 24:
        return "P1", f"impacto operacional/comunicação alto e tolerância {mtd} h <= 24 h"
    if (max(s[k] for k in IMPACTS) >= 2 and mtd <= 168) or mtd <= 72:
        return "P2", f"impacto relevante ou tolerância {mtd} h <= 72 h"
    return "P3", f"impactos baixos e tolerância {mtd} h"

def topo_waves(services, members):
    by_id = {s["id"]: s for s in services}
    level, visiting = {}, set()

    def lvl(i):
        if i in level:
            return level[i]
        if i in visiting:
            raise ValueError(f"dependency cycle involving {i}")
        visiting.add(i)
        ds = [d for d in by_id[i].get("deps", []) if d in members]
        level[i] = 0 if not ds else 1 + max(lvl(d) for d in ds)
        visiting.discard(i)
        return level[i]
    for i in members:
        lvl(i)
    waves = {}
    for i, v in level.items():
        waves.setdefault(v, []).append(i)
    return [sorted(waves[k]) for k in sorted(waves)]

def strategy(cls, hosting):
    ext = hosting in EXTERNAL
    if cls == "P1":
        if hosting == "mixed":
            return "R1-M", "Procedimento manual testado e meios alternativos; TI apoia, não restaura"
        return ("R1-E", "Não restaurável localmente: contrato com o fornecedor, contingência manual testada, exportação periódica") if ext else \
               ("R1", "Restauração local no host dedicado ou na reserva fria a partir de cópia offline verificada")
    if cls == "P2":
        return ("R2-E", "Depende do fornecedor; exportação periódica e contingência documentada") if ext else \
               ("R2", "Restauração local após P1, a partir da cópia local ou da cópia offsite imutável")
    return "R3", "Reconstrução posterior a partir da cópia offsite; perda aceita dentro do RPO declarado"

def classify(inv):
    services = inv["services"]
    by_id = {s["id"]: s for s in services}
    out = {}
    for s in services:
        cls, why = base_class(s)
        out[s["id"]] = {"id": s["id"], "name": s["name"], "hosting": s["hosting"], "class": cls,
                        "base_class": cls, "reason": why, "flags": [], "elevated_by": []}
    # dependency rule: iterate until stable (elevation can cascade)
    inversions, changed = [], True
    while changed:
        changed = False
        for s in services:
            if out[s["id"]]["class"] != "P1":
                continue
            for d in s.get("deps", []):
                dep = out[d]
                if dep["class"] == "P1":
                    continue
                wa = by_id[d].get("manual_workaround", {})
                if wa.get("exists") and wa.get("tested"):
                    inversions.append({"p1": s["id"], "dependency": d, "resolution": "coberto por contingência manual testada"})
                    continue
                dep["class"] = "P1"
                dep["elevated_by"].append(s["id"])
                inversions.append({"p1": s["id"], "dependency": d,
                                   "resolution": "elevação proposta a P1 (decisão pendente: elevar, testar contingência ou remover dependência)"})
                changed = True
    for s in services:
        r = out[s["id"]]
        r["strategy"], r["strategy_text"] = strategy(r["class"], s["hosting"])
        if not s.get("validated_by_owner"):
            r["flags"].append("PROVISÓRIO: impactos e tolerâncias não validados pelo dono")
        if s.get("ot_boundary"):
            r["flags"].append("FRONTEIRA OT: classificação e contingência exigem avaliação por profissional OT")
        if s["impact_safety_comms"] >= 2:
            r["flags"].append("Impacto em comunicação/segurança: validar com responsável designado")
        if r["class"] == "P1" and s["hosting"] in EXTERNAL:
            r["flags"].append("P1 externo: recuperação fora do controle da TI local")
        wa = s.get("manual_workaround", {})
        if wa.get("exists") and not wa.get("tested"):
            r["flags"].append("Contingência manual existe mas não foi testada")
        if r["elevated_by"]:
            r["flags"].append(f"Elevado por dependência de {', '.join(sorted(set(r['elevated_by'])))}")
    p1 = [i for i, r in out.items() if r["class"] == "P1"]
    waves = topo_waves(services, set(p1))
    return {"services": [out[s["id"]] for s in services], "inversions": inversions,
            "p1_recovery_waves": waves,
            "counts": {c: sum(r["class"] == c for r in out.values()) for c in ("P1", "P2", "P3")},
            "status": "PROVISÓRIO" if any(not s.get("validated_by_owner") for s in services) else "VALIDADO PELOS DONOS"}

def main(argv=None):
    ap = argparse.ArgumentParser(description="AR-01-LR criticality classifier")
    ap.add_argument("--inventory", default=str(ROOT / "inventory/example_inventory.json"))
    ap.add_argument("--out", help="write JSON result")
    a = ap.parse_args(argv)
    inv = json.loads(Path(a.inventory).read_text())
    errors = validate(inv)
    if errors:
        print(json.dumps({"errors": errors}, indent=2, ensure_ascii=False))
        return 2
    res = classify(inv)
    text = json.dumps(res, indent=2, ensure_ascii=False)
    if a.out:
        Path(a.out).write_text(text + "\n")
    print(text)
    return 0

if __name__ == "__main__":
    sys.exit(main())

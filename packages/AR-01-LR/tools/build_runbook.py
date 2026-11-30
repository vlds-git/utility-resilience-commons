#!/usr/bin/env python3
"""Generate a printable recovery runbook (Markdown) from the inventory and the
criticality result. Intended to be printed and kept in the offline recovery kit.

The generated text is a template: steps marked [ADAPTAR] must be replaced with
product-specific procedures before use, and nothing here authorizes actions on
OT systems.
"""
import argparse
import importlib.util
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("criticality", ROOT / "tools/criticality.py")
crit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(crit)

STEPS = {
    "R1": ["Confirmar autorização registrada e pré-condições (energia, acesso físico, kit offline).",
           "Ligar host dedicado ou reserva fria; acesso por credencial local de emergência (dupla custódia).",
           "Selecionar cópia offline aprovada; conferir manifesto SHA-256 e idade da cópia contra o RPO.",
           "Restaurar em quarentena [ADAPTAR: produto de backup/hypervisor].",
           "Teste funcional definido pelo dono; registrar horário de cada fase.",
           "Dono aceita dados e funcionalidade; somente então liberar uso."],
    "R1-E": ["Acionar o fornecedor pelo canal offline listado no kit [ADAPTAR: contato e contrato].",
             "Ativar contingência manual documentada; registrar início.",
             "Confirmar com o fornecedor o ponto de recuperação e a integridade antes de retomar.",
             "Reconciliar registros manuais após o retorno."],
    "R1-M": ["Ativar meios alternativos (lista impressa, telefones de reserva).",
             "Confirmar recebimento com cada contato crítico; registrar falhas.",
             "TI apoia; não há restauração técnica nesta etapa."],
    "R2": ["Somente após aceite de todos os P1.",
           "Restaurar da cópia local ou offsite imutável; conferir manifesto.",
           "Teste funcional e aceite do dono."],
    "R2-E": ["Contatar fornecedor; aplicar contingência documentada; exportar dados quando possível."],
    "R3": ["Planejar reconstrução após estabilização; usar cópia offsite; registrar perda de dados aceita."],
}

def render(inv, res):
    by_id = {s["id"]: s for s in inv["services"]}
    r_by = {r["id"]: r for r in res["services"]}
    lines = [
        f"# Runbook de recuperação — {inv.get('organization', '?')}",
        "",
        f"Gerado em {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} por tools/build_runbook.py. "
        f"Status da classificação: **{res['status']}**.",
        "",
        "> Documento de TI. Não autoriza desconexão de redes, manobras ou qualquer ação sobre OT. "
        "Itens [ADAPTAR] devem ser substituídos antes do uso. Imprimir e guardar no kit offline.",
        "",
        "| Campo | Preencher |", "| --- | --- |",
        "| Incidente / exercício | |", "| Autorizado por (nome, função, hora) | |",
        "| Executor | |", "| Segundo custodiante | |", "| Contato OT | |", "",
        "## Ondas de recuperação P1", "",
    ]
    for n, wave in enumerate(res["p1_recovery_waves"], 1):
        lines.append(f"### Onda {n}")
        lines.append("")
        for sid in wave:
            s, r = by_id[sid], r_by[sid]
            lines.append(f"#### {sid} — {s['name']} ({r['strategy']})")
            lines.append("")
            lines.append(f"Dono: {s['owner_role']}. Tolerância declarada: {s['mtd_hours']} h. RPO declarado: {s['rpo_hours']} h. "
                         f"Depende de: {', '.join(s.get('deps', [])) or 'nenhum'}.")
            for f in r["flags"]:
                lines.append(f"- ⚠ {f}")
            lines.append("")
            for i, step in enumerate(STEPS[r["strategy"]], 1):
                lines.append(f"- [ ] {i}. {step}")
            lines.append("- [ ] Início: ____  Fim: ____  Resultado: ____  Assinaturas: ____ / ____")
            lines.append("")
    lines += ["## P2 e P3 (após aceite dos P1)", "", "| Serviço | Classe | Estratégia | Observação |", "| --- | --- | --- | --- |"]
    for r in res["services"]:
        if r["class"] != "P1":
            lines.append(f"| {r['id']} {r['name']} | {r['class']} | {r['strategy']} | {STEPS[r['strategy']][0]} |")
    lines += ["", "## Decisões pendentes geradas pela classificação", ""]
    for i in res["inversions"]:
        lines.append(f"- {i['p1']} depende de {i['dependency']}: {i['resolution']}")
    lines.append("")
    return "\n".join(lines)

def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--inventory", default=str(ROOT / "inventory/example_inventory.json"))
    ap.add_argument("--out", default="-")
    a = ap.parse_args(argv)
    inv = json.loads(Path(a.inventory).read_text())
    errs = crit.validate(inv)
    if errs:
        print("\n".join(errs), file=sys.stderr)
        return 2
    md = render(inv, crit.classify(inv))
    if a.out == "-":
        print(md)
    else:
        Path(a.out).write_text(md)
    return 0

if __name__ == "__main__":
    sys.exit(main())

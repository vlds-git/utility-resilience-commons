# LR-ADR-07 Runbooks impressos gerados do inventário e exercícios escalonados

Decisão de arquitetura da edição inicial.

## Contexto

Procedimentos que dependem de memória falham quando a única pessoa de TI está ausente.

## Decisão

Gerar o runbook P1 a partir do inventário (`tools/build_runbook.py`), imprimir e guardar no kit; exercícios propostos: restauração mensal de um P1 rotativo, tabletop trimestral incluindo ausência do técnico, troca anual para a reserva fria. Frequências são propostas do projeto.

## Alternativas

- **Documentação extensa por serviço:** Mais detalhe; desatualiza rápido.
- **Runbook gerado + exercícios curtos:** Escolhido.
- **Delegar ao MSP:** Possível; contrato precisa cobrir atuação presencial e desconectada.

## Custos e consequências

Gerador produz modelo; passos [ADAPTAR] dependem do produto real.

## Condição de revisão

Cada exercício registra tempo, ajuda necessária e falhas (indicadores do AR-01 PR-04).

Responsável proposto: arquiteto de infraestrutura de TI. Revisor OT: não designado — decisões que afetem OT dependem de profissional habilitado.

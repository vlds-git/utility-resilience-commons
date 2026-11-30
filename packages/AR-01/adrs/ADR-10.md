# ADR-10 Camadas de verificação e registro de resultados não executados

Decisão de arquitetura da edição inicial.

## Contexto

Cada camada verifica propriedades distintas da arquitetura.

## Decisão

Classificar toda evidência em camadas, nunca promover uma camada pela aprovação de outra:

| Camada | Ferramenta | Prova | Não prova |
| --- | --- | --- | --- |
| L0 Estática do projeto | `tests/check_static.py` (python-hcl2) + 12 mutações | Invariantes declaradas do projeto | Schema, API, expressões avaliadas |
| L0b Formatação | `tests/hcl_fmt_lint.py` | Indentação e alinhamento | Formato canônico completo |
| L0c Scanner | Checkov | Boas práticas genéricas | Adequação ao contexto (triagem manual) |
| L1 Código da sonda | `tests/test_probe.py`, `test_boot_render.py` | Lógica, assinatura SigV4, dialetos REST mínimos, template | Endpoints reais, IAM, rede |
| L2 Schema | `terraform validate` | Argumentos aceitos pelo provider fixado | Comportamento |
| L3 Mock | `terraform test` | Asserções sobre plano/valores simulados | API, IAM, rede |
| L4 Implantação | `lab.sh plan/apply` | Recursos aceitos pela API na conta | Funcionamento |
| L5 Comportamento | `lab.sh collect` (C01–C07) e `denied` | Comportamento observado naquela execução | Isolamento, OT, produção |

`tests/run_checks.sh` grava `SKIPPED: <motivo>` para camadas indisponíveis; somente comandos executados geram PASS/FAIL.

## Alternativas

- Construir Terraform/providers a partir do código-fonte: impossível neste ambiente (fontes também bloqueadas) e produziria binários não assinados, inadequados como evidência.
- Declarar validação com base no Checkov (que também interpreta HCL): rejeitado; Checkov não usa os schemas dos providers.

## Consequências

O registro distingue as verificações concluídas em L0–L3 dos ensaios de implantação e comportamento em L4–L5, que dependem de uma conta cloud autorizada.

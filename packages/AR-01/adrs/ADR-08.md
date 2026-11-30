# ADR-08 Priorizar capacidade recuperável para equipe pequena

Decisão de arquitetura da edição inicial.

## Contexto

Complexidade operacional pode tornar uma arquitetura financeiramente possível impossível de manter.

## Decisão

Priorizar inventário, documentação offline, bootstrap e teste de restauração de um serviço de apoio. Expandir redundância somente conforme criticidade validada. Estimar trabalho e custos por categorias, sem inventar preço ou benefício econômico.

## Alternativas

- **Adicionar HA e SIEM completo desde o início:** Maior abrangência; exige operação e orçamento ainda não definidos.
- **Núcleo pequeno documentado e exercitado:** Escolhido como primeiro pacote; reduz escopo, não assegura continuidade operacional.
- **Terceirizar integralmente:** Pode ser viável; contrato e capacidade de atuar desconectado precisam ser comprovados.

## Custos e consequências

TCO anual = amortização de hardware + licenças + suporte + energia + armazenamento + horas de manutenção/teste + treinamento. Laboratórios cloud devem ser efêmeros; DNS, logs e storage podem gerar cobrança sem VMs.

## Condição de revisão

Reavaliar se manutenção de identidade/PKI exceder capacidade da equipe. A gestão aprova orçamento e prioridade; DOE não financia nem endossa este pacote.

Responsável proposto: arquiteto de infraestrutura de TI. Revisor OT: não designado.

# LR-ADR-02 Um host dedicado e reserva fria em vez de cluster

Decisão de arquitetura da edição inicial.

## Contexto

P1 precisa de lugar para ser restaurado que não dependa do ambiente afetado; HA exige licenças, storage compartilhado e competências que a organização suposta não tem.

## Decisão

Um host físico dedicado para P1, com discos locais e console acessível por credencial local; reserva fria (equipamento equivalente desligado ou kit de peças críticas) em local diferente do rack principal quando possível. Hypervisor de operação simples, comercial ou open source, escolhido pela familiaridade da equipe e do MSP.

## Alternativas

- **Cluster HA:** Disponibilidade maior; custo, licenças e complexidade desproporcionais.
- **Host dedicado + reserva fria:** Escolhido; recuperação manual explícita.
- **DRaaS/cloud como local de recuperação do P1:** Rejeitado para P1: depende de internet e de contrato no momento do incidente; possível para P2.

## Custos e consequências

Host ativo é SPOF até a troca para a reserva; tempo de troca não foi medido. Firmware e licenças da reserva precisam ser mantidos.

## Condição de revisão

Ensaio anual de troca para a reserva (proposto); revisar se a tolerância P1 validada for menor que o tempo observado.

Responsável proposto: arquiteto de infraestrutura de TI. Revisor OT: não designado — decisões que afetem OT dependem de profissional habilitado.

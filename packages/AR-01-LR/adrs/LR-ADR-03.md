# LR-ADR-03 Identidade: contas locais de emergência e diretório existente restaurável

Decisão de arquitetura da edição inicial.

## Contexto

AR-01 propõe diretório dedicado sem trust. Para equipe mínima, um segundo diretório dobra trabalho de manutenção e superfície de ataque.

## Decisão

Não criar segundo diretório. P1 que suportam autenticação local recebem conta local de emergência sob dupla custódia; o diretório atual é tratado como P1 com runbook de restauração e cópia offline. O console e o catálogo de backup autenticam fora do domínio (evita o ciclo detectado em AR-01, ADR-05).

## Alternativas

- **Diretório dedicado (AR-01):** Melhor separação; custo de operação alto.
- **Contas locais + restauração do diretório:** Escolhido.
- **Somente cache de credenciais:** Rejeitado: expira e não cobre máquina nova.

## Custos e consequências

Se o diretório estiver comprometido, a restauração precisa de cópia anterior ao comprometimento — risco residual. Contas locais exigem rotação após uso.

## Condição de revisão

V-LR-02: login com conta local em cada P1 sem diretório; restauração do diretório em isolamento.

Responsável proposto: arquiteto de infraestrutura de TI. Revisor OT: não designado — decisões que afetem OT dependem de profissional habilitado.

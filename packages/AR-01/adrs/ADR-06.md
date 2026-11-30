# ADR-06 Acesso de terceiros e reconexão deliberada

Decisão de arquitetura da edição inicial.

## Contexto

Suporte remoto é conveniente, mas cria dependência de internet, identidade externa e prestadores disponíveis.

## Decisão

Prever acesso por janela autorizada, intermediário dedicado e registro local. No estado de isolamento, desligar acessos externos aprovados para suspensão e verificar sessões/túneis. Reconectar somente após revisão técnica e operacional, em etapas.

## Alternativas

- **VPN permanente direta à zona habilitadora:** Rejeitada neste cenário por ampliar o caminho de dependência.
- **Intermediário e acesso sob demanda:** Escolhido em operação normal; não é fluxo necessário ao bootstrap.
- **Suporte presencial com material offline:** Alternativa de contingência, sujeita a contrato, disponibilidade e regras de segurança.

## Custos e consequências

Intermediário e coleta têm custo; não há orçamento nem fornecedor contratado. Uma pessoa na escala é risco residual. O pacote não especifica comandos de desligamento de redes reais.

## Condição de revisão

V06 e revisão OT devem validar autoridade, gatilhos, sessões remanescentes, comunicação alternativa e consequências da suspensão de suporte.

Responsável proposto: arquiteto de infraestrutura de TI. Revisor OT: não designado.

# ADR-04 Tempo e cadeia de confiança durante desconexão

Decisão de arquitetura da edição inicial.

## Contexto

TLS, logs e autenticação podem falhar por horário, validade ou revogação, mesmo quando a rede está disponível.

## Decisão

Inventariar todas as validades e endpoints de revogação. Manter fonte de tempo local adequada ao serviço de TI, cadeia de confiança e CRLs locais assinadas; planejar renovação autorizada e teste de revogação sem internet. Guardar chaves fora do diretório restaurado.

## Alternativas

- **OCSP/tempo somente na internet:** Rejeitado como dependência obrigatória no modo isolado.
- **Desabilitar TLS ou revogação:** Rejeitado como atalho genérico; mascara comprometimento e altera o modelo de confiança.
- **PKI e tempo locais com política offline:** Escolhido conceitualmente; exige operação especializada e monitoramento de validade.

## Custos e consequências

Dimensionar o horizonte por Tvalidade > Tisolamento + Trecuperação + margem, tanto para certificados quanto CRLs e licenças. Noventa dias é horizonte de análise, não resultado demonstrado. Tempo de TI não substitui PTP/GNSS e requisitos de proteção elétrica.

## Condição de revisão

V03 deve verificar cadeia, revogação, expiração e drift em sistemas descartáveis. L04 apenas verifica certificado artificial no instante futuro, sem alterar relógios.

Responsável proposto: arquiteto de infraestrutura de TI. Revisor OT: não designado.

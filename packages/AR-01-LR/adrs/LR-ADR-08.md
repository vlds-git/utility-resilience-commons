# LR-ADR-08 Sem PKI interna operada; certificados e confiança do P1 por inventário de validade

Decisão de arquitetura da edição inicial.

## Contexto

PKI offline com CRL (AR-01 ADR-04) exige competência e rotina que a equipe suposta não tem.

## Decisão

Não operar CA interna. Para P1 que exigem TLS: certificados com validade inventariada acima do horizonte de recuperação, impressão das impressões digitais no kit para confiança manual documentada em contingência. Revogação local não é oferecida — risco aceito explicitamente.

## Alternativas

- **PKI interna (AR-01):** Controle completo; operação especializada.
- **Inventário de validade + fingerprints:** Escolhido.
- **Desabilitar TLS em contingência:** Rejeitado como atalho geral.

## Custos e consequências

Sem revogação local, certificado comprometido continua aceito até expirar. Aceitável somente para P1 de apoio sem dados sensíveis — decisão do dono.

## Condição de revisão

Revisar se surgir P1 com dados sensíveis ou se o MSP oferecer PKI gerenciada compatível com operação offline.

Responsável proposto: arquiteto de infraestrutura de TI. Revisor OT: não designado — decisões que afetem OT dependem de profissional habilitado.

# ADR-05 Recuperação por cópias locais independentes

Decisão de arquitetura da edição inicial.

## Contexto

Snapshot no mesmo storage e réplica continuamente conectada podem reproduzir corrupção. Cloud pode estar inacessível no momento de necessidade.

## Decisão

Manter cópia de recuperação local offline e uma segunda cópia offline em local distinto, com catálogo, versão de software, instaladores e chaves acessíveis por procedimento separado. Restaurar primeiro em quarentena e verificar funcionalidade antes de promoção.

## Alternativas

- **Snapshot no mesmo hypervisor:** Pode ajudar no rollback, mas não será a única cópia.
- **Backup local offline e cópia externa:** Escolhido para bootstrap; transporte, rotação e custódia precisam de procedimentos.
- **Cloud como único backup:** Rejeitado para isolamento; aceito como cópia adicional se houver caminho autorizado e testado.

## Custos e consequências

Mídia, armazenamento externo, tempo de teste e licença de backup integram TCO. Hash detecta diferença de bytes, não prova ausência de malware. Versionamento dos objetos cloud não é WORM; retenção imutável e chave do cliente não foram implementadas.

## Condição de revisão

V05 deve restaurar serviços reais com chaves e permissões, testar cópia antiga, cópia comprometida e perda da chave. L06 recupera somente dados sintéticos.

Responsável proposto: arquiteto de infraestrutura de TI. Revisor OT: não designado.

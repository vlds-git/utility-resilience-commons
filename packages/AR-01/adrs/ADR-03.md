# ADR-03 Nomes locais e endereçamento explícito

Decisão de arquitetura da edição inicial.

## Contexto

Consultas podem continuar funcionando pelo cache e falhar horas após o isolamento. DHCP e DNS têm modos de falha diferentes.

## Decisão

Usar IPs estáticos documentados para infraestrutura de bootstrap e DNS autoritativo local para nomes vitais. Projetar segunda instância em hardware independente. DHCP só para clientes que o exigirem, com lease e renovação testados; não incluído no Terraform.

## Alternativas

- **Forwarder corporativo único:** Rejeitado para nomes vitais: dependência externa no caminho crítico.
- **Zona autoritativa local:** Escolhida; oferece respostas locais, mas exige reconciliação e prevenção de registros divergentes.
- **Arquivo hosts em todos os clientes:** Permitido para bootstrap limitado, não como gestão geral de nomes.

## Custos e consequências

Servidor DNS leve reduz consumo, porém duplicação e controle de mudança custam tempo. Domínio ar01.test é somente laboratório; o adaptador deve escolher namespace legítimo sem conflito e manter titularidade quando necessário.

## Condição de revisão

V02: testar TCP/UDP, cache vazio, falha de uma instância, TTL expirado e renovação DHCP; confirmar resolução reversa exigida pelo produto.

Responsável proposto: arquiteto de infraestrutura de TI. Revisor OT: não designado.

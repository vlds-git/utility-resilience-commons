# LR-ADR-06 Cloud complementar apenas como cópia offsite imutável

Decisão de arquitetura da edição inicial.

## Contexto

Cloud traz um local físico diferente a custo variável, mas acrescenta dependência de internet, identidade e faturamento.

## Decisão

Usar cloud somente para a cópia offsite imutável (Object Lock / WORM de contêiner / retention policy), enviada por identidade sem direito de apagar. Nenhum P1 depende de cloud para religar. Implementado em `iac/` para os três provedores como laboratório.

## Alternativas

- **Sem cloud:** Menos dependências; a segunda cópia offsite depende inteiramente de transporte físico.
- **Cópia imutável na cloud:** Escolhido como complemento.
- **DRaaS completo:** Possível para P2/P3 se houver orçamento; não avaliado com custos.

## Custos e consequências

Credencial de envio é alvo; retenção desbloqueada pode ser removida por administrador. Azure exige IP público de saída fixo na lista de permissão.

## Condição de revisão

V-LR-06: `iac/scripts/verify_offsite.sh` após apply autorizado.

Responsável proposto: arquiteto de infraestrutura de TI. Revisor OT: não designado — decisões que afetem OT dependem de profissional habilitado.

# LR-ADR-04 Nomes e endereços: IPs estáticos para P1 e zona exportada

Decisão de arquitetura da edição inicial.

## Contexto

DNS e DHCP falham de modos diferentes e o cache mascara falhas.

## Decisão

Endereços estáticos para todos os sistemas P1; zona DNS com os nomes P1 exportada no kit; arquivo hosts mínimo impresso para estações de despacho como contingência temporária; DNS secundário em dispositivo de baixo consumo é **opcional** e só se houver quem o mantenha.

## Alternativas

- **Secundário obrigatório em hardware independente (AR-01):** Melhor; mais um equipamento a manter.
- **IPs estáticos + zona exportada + hosts de contingência:** Escolhido como mínimo.
- **Somente hosts:** Rejeitado como gestão normal.

## Custos e consequências

Arquivos hosts divergem com o tempo; precisam de revisão no ciclo de testes.

## Condição de revisão

V-LR-03: resolução P1 com DNS desligado e cache vazio.

Responsável proposto: arquiteto de infraestrutura de TI. Revisor OT: não designado — decisões que afetem OT dependem de profissional habilitado.

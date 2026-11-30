# LR-ADR-09 Fornecedores e MSP: acesso sob demanda e cláusula de atuação desconectada

Decisão de arquitetura da edição inicial.

## Contexto

Equipes reduzidas dependem de terceiros; acesso remoto permanente amplia caminhos e falha justamente no incidente.

## Decisão

Acesso remoto apenas por janela autorizada; contrato do MSP com suporte presencial e playbook offline; para P1 externos (OMS, WAN), registrar no contrato ponto de recuperação, exportação de dados e contingência. Desconexões que afetem OT seguem a autoridade e o parecer OT do AR-01.

## Alternativas

- **VPN permanente do MSP:** Conveniente; amplia exposição.
- **Acesso sob demanda + presencial contratado:** Escolhido.
- **Sem terceiros:** Irrealista para o cenário.

## Custos e consequências

Disponibilidade do fornecedor em crise regional não é garantida por contrato.

## Condição de revisão

V-LR-09: tabletop com fornecedor indisponível.

Responsável proposto: arquiteto de infraestrutura de TI. Revisor OT: não designado — decisões que afetem OT dependem de profissional habilitado.

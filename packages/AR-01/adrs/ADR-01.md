# ADR-01 Separar o núcleo habilitador da rede corporativa

Decisão de arquitetura da edição inicial.

## Contexto

O cenário inicial concentra DNS, diretório, hypervisor e backup em recursos compartilhados. Desconectar a rede sem mapear essas relações pode tornar a recuperação indisponível.

## Decisão

Projetar um núcleo local com hardware, armazenamento e administração independentes da rede corporativa. A fronteira de transferência fica desligável e não faz parte do bootstrap. O desenho não afirma isolamento físico alcançado.

## Alternativas

- **VLAN no cluster corporativo:** Menor investimento inicial; mantém host, storage e gestão comuns. Não atende à independência proposta.
- **Hardware dedicado com reserva fria:** Escolhido para o exemplo; custo moderado e recuperação manual explícita. Não fornece HA automática.
- **Cluster dedicado redundante:** Alternativa se a BIA exigir disponibilidade maior; mais licenças, manutenção e capacidade técnica.

## Custos e consequências

Requer aquisição/reuso qualificado de hardware e capacitação; custo não cotado. Um host ativo é ponto único de falha até recuperação na reserva. Sistemas OT e enlaces distribuídos podem impedir isolamento total.

## Condição de revisão

Reavaliar se RTO aceito for menor que troca manual, se houver compartilhamento de energia gerenciável externamente ou se fornecedor exigir infraestrutura comum. V01/V04 e revisão OT pendentes.

Responsável proposto: arquiteto de infraestrutura de TI. Revisor OT: não designado.

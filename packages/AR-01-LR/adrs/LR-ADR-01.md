# LR-ADR-01 Escopo do núcleo restrito a P1 validado

Decisão de arquitetura da edição inicial.

## Contexto

Uma equipe de uma ou duas pessoas não consegue manter, testar e documentar a recuperação de todos os serviços. AR-01 propõe um núcleo local completo (identidade dedicada, PKI, tempo, coletor, zona intermediária).

## Decisão

Recuperação local planejada e ensaiada apenas para serviços classificados P1 pelo método de `criteria/` e validados pelo dono. P2 e P3 recebem estratégia documentada, sem infraestrutura dedicada. A classificação é provisória até a validação.

## Alternativas

- **Replicar todo o AR-01:** Maior cobertura; manutenção incompatível com a capacidade suposta (H-02, H-03).
- **Núcleo restrito a P1:** Escolhido; exige disciplina para não inflar o P1.
- **Somente backups, sem núcleo:** Menor custo; tempo de recuperação depende de hardware e de pessoas disponíveis no momento.

## Custos e consequências

Serviços fora do P1 ficam indisponíveis por mais tempo. O critério de dependência pode elevar serviços externos (ex.: WAN pelo OMS), e essas elevações exigem decisão, não automatismo.

## Condição de revisão

Revisar quando a classificação for validada pelos donos ou se o P1 ultrapassar o que um host suporta.

Responsável proposto: arquiteto de infraestrutura de TI. Revisor OT: não designado — decisões que afetem OT dependem de profissional habilitado.

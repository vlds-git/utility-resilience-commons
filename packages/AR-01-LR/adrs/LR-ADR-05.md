# LR-ADR-05 Cópias: duas mídias offline, uma fora do local, verificação por manifesto

Decisão de arquitetura da edição inicial.

## Contexto

Orientação CISA recomenda backups offline e criptografados, com teste regular de disponibilidade e integridade [S20]. Snapshots no mesmo host e repositórios sempre conectados podem ser apagados no mesmo incidente.

## Decisão

Repositório local com credencial fora do domínio; duas mídias offline criptografadas em rotação (uma fora do local); manifesto SHA-256 e data em cada cópia; chave sob dupla custódia fora dos sistemas restaurados; cópia offsite imutável opcional (LR-ADR-06). Retenção travada (locked) é decisão de produção, não de laboratório.

## Alternativas

- **Somente repositório local:** Rápido; vulnerável ao mesmo incidente.
- **Mídias offline + manifesto + offsite imutável opcional:** Escolhido.
- **Somente cloud:** Rejeitado para P1: indisponível sem internet.

## Custos e consequências

Rotação manual de mídia é o ponto mais frágil para equipe pequena; precisa de responsável e registro. Hash detecta alteração, não malware.

## Condição de revisão

D01–D07 do laboratório local cobrem a lógica com dados sintéticos; V-LR-05 com produto real.

Responsável proposto: arquiteto de infraestrutura de TI. Revisor OT: não designado — decisões que afetem OT dependem de profissional habilitado.

# Runbook de recuperação — LR-1 (synthetic)

Gerado em 2026-11-11 12:43 UTC por tools/build_runbook.py. Status da classificação: **PROVISÓRIO**.

> Documento de TI. Não autoriza desconexão de redes, manobras ou qualquer ação sobre OT. Itens [ADAPTAR] devem ser substituídos antes do uso. Imprimir e guardar no kit offline.

| Campo | Preencher |
| --- | --- |
| Incidente / exercício | |
| Autorizado por (nome, função, hora) | |
| Executor | |
| Segundo custodiante | |
| Contato OT | |

## Ondas de recuperação P1

### Onda 1

#### SVC-04 — Comunicação de emergência (lista de contatos, telefonia alternativa) (R1-M)

Dono: Operações. Tolerância declarada: 1 h. RPO declarado: 168 h. Depende de: nenhum.
- ⚠ PROVISÓRIO: impactos e tolerâncias não validados pelo dono
- ⚠ Impacto em comunicação/segurança: validar com responsável designado

- [ ] 1. Ativar meios alternativos (lista impressa, telefones de reserva).
- [ ] 2. Confirmar recebimento com cada contato crítico; registrar falhas.
- [ ] 3. TI apoia; não há restauração técnica nesta etapa.
- [ ] Início: ____  Fim: ____  Resultado: ____  Assinaturas: ____ / ____

#### SVC-08 — Conectividade internet/WAN corporativa (R1-E)

Dono: TI. Tolerância declarada: 24 h. RPO declarado: 0 h. Depende de: nenhum.
- ⚠ PROVISÓRIO: impactos e tolerâncias não validados pelo dono
- ⚠ P1 externo: recuperação fora do controle da TI local
- ⚠ Elevado por dependência de SVC-05

- [ ] 1. Acionar o fornecedor pelo canal offline listado no kit [ADAPTAR: contato e contrato].
- [ ] 2. Ativar contingência manual documentada; registrar início.
- [ ] 3. Confirmar com o fornecedor o ponto de recuperação e a integridade antes de retomar.
- [ ] 4. Reconciliar registros manuais após o retorno.
- [ ] Início: ____  Fim: ____  Resultado: ____  Assinaturas: ____ / ____

#### SVC-15 — Host de virtualização e backup local (R1)

Dono: TI. Tolerância declarada: 8 h. RPO declarado: 24 h. Depende de: nenhum.
- ⚠ PROVISÓRIO: impactos e tolerâncias não validados pelo dono

- [ ] 1. Confirmar autorização registrada e pré-condições (energia, acesso físico, kit offline).
- [ ] 2. Ligar host dedicado ou reserva fria; acesso por credencial local de emergência (dupla custódia).
- [ ] 3. Selecionar cópia offline aprovada; conferir manifesto SHA-256 e idade da cópia contra o RPO.
- [ ] 4. Restaurar em quarentena [ADAPTAR: produto de backup/hypervisor].
- [ ] 5. Teste funcional definido pelo dono; registrar horário de cada fase.
- [ ] 6. Dono aceita dados e funcionalidade; somente então liberar uso.
- [ ] Início: ____  Fim: ____  Resultado: ____  Assinaturas: ____ / ____

### Onda 2

#### SVC-02 — DNS/DHCP interno (R1)

Dono: TI. Tolerância declarada: 4 h. RPO declarado: 168 h. Depende de: SVC-15.
- ⚠ PROVISÓRIO: impactos e tolerâncias não validados pelo dono
- ⚠ Contingência manual existe mas não foi testada

- [ ] 1. Confirmar autorização registrada e pré-condições (energia, acesso físico, kit offline).
- [ ] 2. Ligar host dedicado ou reserva fria; acesso por credencial local de emergência (dupla custódia).
- [ ] 3. Selecionar cópia offline aprovada; conferir manifesto SHA-256 e idade da cópia contra o RPO.
- [ ] 4. Restaurar em quarentena [ADAPTAR: produto de backup/hypervisor].
- [ ] 5. Teste funcional definido pelo dono; registrar horário de cada fase.
- [ ] 6. Dono aceita dados e funcionalidade; somente então liberar uso.
- [ ] Início: ____  Fim: ____  Resultado: ____  Assinaturas: ____ / ____

### Onda 3

#### SVC-01 — Identidade (diretório local, 2 controladores virtualizados) (R1)

Dono: TI. Tolerância declarada: 8 h. RPO declarado: 24 h. Depende de: SVC-02, SVC-15.
- ⚠ PROVISÓRIO: impactos e tolerâncias não validados pelo dono

- [ ] 1. Confirmar autorização registrada e pré-condições (energia, acesso físico, kit offline).
- [ ] 2. Ligar host dedicado ou reserva fria; acesso por credencial local de emergência (dupla custódia).
- [ ] 3. Selecionar cópia offline aprovada; conferir manifesto SHA-256 e idade da cópia contra o RPO.
- [ ] 4. Restaurar em quarentena [ADAPTAR: produto de backup/hypervisor].
- [ ] 5. Teste funcional definido pelo dono; registrar horário de cada fase.
- [ ] 6. Dono aceita dados e funcionalidade; somente então liberar uso.
- [ ] Início: ____  Fim: ____  Resultado: ____  Assinaturas: ____ / ____

### Onda 4

#### SVC-03 — Procedimentos e documentação de despacho (portal de apoio) (R1)

Dono: Operações. Tolerância declarada: 4 h. RPO declarado: 24 h. Depende de: SVC-01, SVC-02, SVC-15.
- ⚠ PROVISÓRIO: impactos e tolerâncias não validados pelo dono
- ⚠ FRONTEIRA OT: classificação e contingência exigem avaliação por profissional OT
- ⚠ Impacto em comunicação/segurança: validar com responsável designado
- ⚠ Contingência manual existe mas não foi testada

- [ ] 1. Confirmar autorização registrada e pré-condições (energia, acesso físico, kit offline).
- [ ] 2. Ligar host dedicado ou reserva fria; acesso por credencial local de emergência (dupla custódia).
- [ ] 3. Selecionar cópia offline aprovada; conferir manifesto SHA-256 e idade da cópia contra o RPO.
- [ ] 4. Restaurar em quarentena [ADAPTAR: produto de backup/hypervisor].
- [ ] 5. Teste funcional definido pelo dono; registrar horário de cada fase.
- [ ] 6. Dono aceita dados e funcionalidade; somente então liberar uso.
- [ ] Início: ____  Fim: ____  Resultado: ____  Assinaturas: ____ / ____

#### SVC-05 — Registro de faltas e atendimento (OMS do fornecedor) (R1-E)

Dono: Operações. Tolerância declarada: 8 h. RPO declarado: 4 h. Depende de: SVC-01, SVC-02, SVC-08.
- ⚠ PROVISÓRIO: impactos e tolerâncias não validados pelo dono
- ⚠ FRONTEIRA OT: classificação e contingência exigem avaliação por profissional OT
- ⚠ Impacto em comunicação/segurança: validar com responsável designado
- ⚠ P1 externo: recuperação fora do controle da TI local
- ⚠ Contingência manual existe mas não foi testada

- [ ] 1. Acionar o fornecedor pelo canal offline listado no kit [ADAPTAR: contato e contrato].
- [ ] 2. Ativar contingência manual documentada; registrar início.
- [ ] 3. Confirmar com o fornecedor o ponto de recuperação e a integridade antes de retomar.
- [ ] 4. Reconciliar registros manuais após o retorno.
- [ ] Início: ____  Fim: ____  Resultado: ____  Assinaturas: ____ / ____

## P2 e P3 (após aceite dos P1)

| Serviço | Classe | Estratégia | Observação |
| --- | --- | --- | --- |
| SVC-06 Faturamento e cadastro de clientes (CIS hospedado pelo fornecedor) | P2 | R2-E | Contatar fornecedor; aplicar contingência documentada; exportar dados quando possível. |
| SVC-07 E-mail e colaboração (SaaS) | P2 | R2-E | Contatar fornecedor; aplicar contingência documentada; exportar dados quando possível. |
| SVC-09 Arquivos compartilhados | P2 | R2 | Somente após aceite de todos os P1. |
| SVC-10 Contabilidade e compras (ERP local) | P3 | R3 | Planejar reconstrução após estabilização; usar cópia offsite; registrar perda de dados aceita. |
| SVC-11 Folha de pagamento (SaaS) | P3 | R3 | Planejar reconstrução após estabilização; usar cópia offsite; registrar perda de dados aceita. |
| SVC-12 Portal web e pagamento online (terceiro) | P2 | R2-E | Contatar fornecedor; aplicar contingência documentada; exportar dados quando possível. |
| SVC-13 Mapas de rede para consulta (GIS, cópia de leitura) | P2 | R2 | Somente após aceite de todos os P1. |
| SVC-14 Acesso remoto do MSP e de fornecedores | P3 | R3 | Planejar reconstrução após estabilização; usar cópia offsite; registrar perda de dados aceita. |

## Decisões pendentes geradas pela classificação

- SVC-05 depende de SVC-08: elevação proposta a P1 (decisão pendente: elevar, testar contingência ou remover dependência)

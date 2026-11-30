# AR-01-LR — Recuperação do essencial com recursos limitados

**Edição estável v1.0.0 · 30 de novembro de 2026**

Utility Resilience Commons | Pacote técnico AR-01-LR 1.0.0.

## 1. Pergunta de arquitetura

**Como preservar a capacidade de recuperação dos serviços digitais mais essenciais quando a organização tem restrições significativas de pessoal, orçamento e capacidade de operação?**

O AR-01 pergunta *de que a recuperação depende* e responde com um núcleo local completo. O AR-01-LR parte de outra restrição: a equipe que vai manter a solução. A variante não é uma versão menor do AR-01; ela troca o critério de projeto de "independência máxima" para "**recuperação verificável do mínimo essencial, sustentável por uma ou duas pessoas**". Isso leva a decisões diferentes: classificar antes de construir, reduzir o número de serviços que precisam de infraestrutura própria, preferir procedimentos manuais testados a sistemas adicionais e aceitar explicitamente riscos que o AR-01 trata com mais tecnologia.

| Leitura sugerida | O que examinar |
| --- | --- |
| Gestor ou leitor não especialista | §1, §2, diagrama 01, §6, §9 |
| Arquiteto de infraestrutura | §3–§8, ADRs, matrizes, `tools/`, `lab/`, `iac/` |
| Revisor técnico | §10–§12, testes, limitações, campos de revisão |

## 2. Cenário sintético e premissas

Utility fictícia **LR-1**: distribuidora (cooperativa ou municipal) americana pequena. Todos os números abaixo são **hipóteses ilustrativas** do projeto; nenhum vem de fonte nem representa média do setor.

| ID | Premissa | Natureza |
| --- | --- | --- |
| H-01 | Ordem de grandeza de alguns milhares de unidades consumidoras | Hipótese ilustrativa |
| H-02 | Uma pessoa de TI generalista; uma pessoa administrativa treinada como segundo custodiante | Hipótese ilustrativa |
| H-03 | Capacidade dedicada a continuidade de algumas horas por semana; MSP contratado por horas mensais | Hipótese ilustrativa |
| H-04 | Orçamento não comporta segundo site, cluster HA, SOC 24×7 nem segundo diretório | Hipótese qualitativa (sem valores) |
| H-05 | Infraestrutura híbrida: um host de virtualização antigo (diretório, arquivos, ERP), e-mail SaaS, CIS e OMS hospedados por fornecedores, WAN de operadora | Hipótese ilustrativa |
| H-06 | SCADA/OT operado por fornecedor e equipe de operação; fora do escopo de TI | Premissa de fronteira |
| H-07 | Necessidades de segurança: credenciais privilegiadas reutilizadas e acesso remoto permanente do MSP no estado inicial | Hipótese ilustrativa |

O contexto de restrição de recursos de pequenas utilities é reconhecido pelo DOE [S04]. Isso não comprova demanda pelo AR-01-LR. O inventário sintético está em `inventory/example_inventory.json` (15 serviços) e não reproduz organização real.

**Fronteira TI/OT.** Serviços marcados `ot_boundary` (procedimentos de despacho, OMS, mapas de rede) aparecem porque sua indisponibilidade pode afetar decisões operacionais; sua classificação e contingências **dependem de avaliação por profissional OT habilitado**, que não existe nesta etapa.

## 3. Requisitos

| ID | Requisito | Aceitação proposta (não medida) |
| --- | --- | --- |
| LR-R01 | Todo serviço tem dono, impactos, tolerância (MTD) e RPO declarados pelo dono | Inventário validado (`validated_by_owner=true`) |
| LR-R02 | Classificação P1/P2/P3 reprodutível e auditável | `tools/criticality.py` com o mesmo inventário produz o mesmo resultado |
| LR-R03 | Nenhum P1 depende de P2/P3 sem contingência manual testada | Inversões listadas e decididas |
| LR-R04 | P1 locais restauráveis sem internet, sem diretório corporativo íntegro e sem cloud | Ensaio V-LR-01 com mídia offline |
| LR-R05 | Pelo menos uma cópia offline criptografada fora do local e manifesto verificável [S20] | D01, D04, D07; V-LR-05 |
| LR-R06 | Procedimento executável por uma pessoa com segundo custodiante | Runbook impresso; exercício com outra pessoa executando |
| LR-R07 | Cloud não está no caminho de bootstrap do P1 | Revisão de dependências; nenhuma etapa P1 usa cloud |
| LR-R08 | Decisões com efeito em OT encaminhadas a profissional OT | Campos REV-OT preenchidos antes de uso operacional |

MTD, RTO e RPO são conceitos diferentes e devem ser definidos por processo [S03]. Os valores do inventário são ilustrativos.

## 4. Metodologia de classificação

### 4.1 Classes

- **P1 — Essencial:** serviço de TI cuja perda pode afetar dependências relevantes à continuidade de operações essenciais, conforme avaliação do operador.
- **P2 — Importante:** indisponibilidade causa prejuízo operacional relevante, mas admite contingência ou recuperação posterior.
- **P3 — Adiável:** restauração pode ser postergada durante a contingência.

### 4.2 Regras (arquivo `criteria/criticality_rubric.json`)

1. O dono atribui 0–3 em quatro dimensões: operações essenciais, comunicação/segurança de pessoas, obrigação com prazo, impacto financeiro; e declara MTD e RPO.
2. **P1** se (operações = 3, ou comunicação/segurança = 3, ou ambas ≥ 2) **e** MTD ≤ 24 h.
3. **P2** se alguma dimensão ≥ 2 com MTD ≤ 168 h, ou MTD ≤ 72 h.
4. **P3** nos demais casos.
5. **Regra de dependência:** se um P1 depende de serviço de classe inferior sem contingência manual **testada**, a ferramenta propõe elevar a dependência a P1 e registra decisão pendente (elevar, testar contingência, ou remover a dependência). Elevações podem ser em cascata.
6. Sem validação do dono, o resultado é **PROVISÓRIO**. Serviços na fronteira OT recebem alerta obrigatório.

Os limiares são propostas para discussão, não valores regulatórios. A regra 2 privilegia operação e comunicação de emergência porque o objetivo do pacote é a continuidade de operações essenciais, não a receita; a dimensão financeira só leva a P2. Essa escolha pode não servir a todas as organizações e deve ser revisada com os donos.

Não se presume que toda aplicação corporativa seja crítica nem que todo serviço precise de alta disponibilidade: no inventário sintético, 8 de 15 serviços ficam fora do P1.

### 4.3 Resultado no inventário sintético (provisório)

![Ondas de recuperação P1](../diagrams/03-ondas-recuperacao.png)

| Classe | Serviços | Observação |
| --- | --- | --- |
| P1 (7) | SVC-15 host/backup, SVC-02 DNS/DHCP, SVC-01 identidade, SVC-03 procedimentos de despacho, SVC-04 comunicação de emergência, SVC-05 OMS do fornecedor, SVC-08 WAN | SVC-08 era P2 e foi **elevado** porque o OMS hospedado depende da WAN e não há contingência testada |
| P2 (5) | SVC-06 CIS, SVC-07 e-mail SaaS, SVC-09 arquivos, SVC-12 portal de pagamento, SVC-13 mapas (cópia de leitura) | |
| P3 (3) | SVC-10 ERP, SVC-11 folha, SVC-14 acesso remoto do MSP | Acesso remoto do MSP fica suspenso em contingência de qualquer modo |

Catálogo completo com alertas: `matrices/service_catalog.csv`. Runbook gerado: `docs/generated/runbook_exemplo_LR-1.md`.

**Achado de arquitetura que a classificação revela:** a decisão de hospedar o OMS no fornecedor transformou a WAN em dependência P1. As três saídas possíveis têm custos diferentes — segundo enlace de outra operadora, contingência manual do registro de faltas **testada**, ou cópia local de leitura — e a escolha é do dono do serviço com avaliação OT, não da TI.

## 5. Estratégia arquitetural

### 5.1 Abordagens comparadas

Matriz completa em `matrices/strategy_comparison.csv` (critérios qualitativos: custo inicial, custo recorrente, trabalho de manutenção, licenciamento, segurança, complexidade, tempo de recuperação, dependência de fornecedor). Não há preços: não houve cotação. A solução mais barata não foi escolhida automaticamente: "somente backup, sem núcleo" foi rejeitada porque o tempo de recuperação passa a depender de comprar ou improvisar hardware durante o incidente.

| Abordagem | Decisão no LR | ADR |
| --- | --- | --- |
| Recuperação local mínima (núcleo só para P1) | Adotada | LR-ADR-01 |
| Hardware dedicado e reserva fria | Adotada (sem cluster) | LR-ADR-02 |
| Virtualização simplificada | Comercial ou open source, escolhida pela competência existente da equipe e do MSP | LR-ADR-02 |
| Backups independentes | Duas mídias offline em rotação + manifesto + chave sob custódia [S20] | LR-ADR-05 |
| Identidade de contingência | Contas locais sob dupla custódia; sem segundo diretório | LR-ADR-03 |
| DNS de contingência | IPs estáticos P1, zona exportada, hosts temporários | LR-ADR-04 |
| Recuperação documentada e testável | Runbook gerado do inventário; exercícios curtos | LR-ADR-07 |
| Redução de dependências externas | Aplicada a P1 locais; P1 externos viram decisão explícita | §4.3 |
| Comercial × open source | Critério: quem consegue manter e restaurar às 3 h da manhã | LR-ADR-02 |
| Cloud complementar | Somente cópia offsite imutável | LR-ADR-06 |
| Procedimentos para equipe pequena | Uma pessoa executa, outra confere; MSP presencial por contrato | LR-ADR-07, 09 |

### 5.2 Arquitetura de alto nível

![Visão simplificada](../diagrams/01-visao-simplificada.png)

![Arquitetura técnica](../diagrams/02-arquitetura-tecnica.png)

Componentes: kit offline (runbook impresso, inventário, IPs, credenciais locais sob dupla custódia, chaves de backup, instaladores e licenças — a orientação CISA recomenda guardar executáveis e acordos de licença junto às cópias offline [S20]); host dedicado P1 e reserva fria; repositório local de backup com credencial fora do domínio; duas mídias offline criptografadas; cópia offsite imutável opcional na cloud; P1 externos governados por contrato e contingência manual.

### 5.3 Ordem de recuperação

O planejador calcula ondas por dependência. No exemplo: (1) host/backup, comunicação de emergência, WAN; (2) DNS; (3) identidade; (4) procedimentos de despacho e OMS. Nenhuma onda dispensa autorização registrada nem aceite do dono. Reconexão segue os estados e a autoridade definidos no AR-01 (estado C), sem alteração.

## 6. Alternativas de recuperação por prioridade

| Prioridade | Alternativa | Riscos e limitações |
| --- | --- | --- |
| P1 | **R1** restauração local no host dedicado ou reserva fria a partir de mídia offline verificada | Host e reserva são SPOF físicos; depende de custodiantes, energia e chave; tempo não medido |
| P1 | **R1-E** contrato + contingência manual testada + exportação (serviços externos) | Recuperação fora do controle local; contingência precisa de treino |
| P1 | **R1-M** meios alternativos manuais (comunicação) | Listas desatualizam; não escala |
| P2 | **R2** restauração local após aceite dos P1, da cópia local ou offsite | Capacidade do host; banda para baixar da offsite |
| P2 | **R2-E** fornecedor + exportação + contingência | Dependência contratual |
| P3 | **R3** reconstrução posterior a partir da cópia offsite; perda dentro do RPO aceita | Indisponibilidade prolongada; risco de impacto subestimado |

Detalhes: `matrices/recovery_options.csv`.

## 7. Decisões (resumo)

| ADR | Decisão | Principal risco aceito |
| --- | --- | --- |
| LR-ADR-01 | Núcleo só para P1 validado | P2/P3 mais lentos |
| LR-ADR-02 | Um host + reserva fria, sem cluster | SPOF até a troca |
| LR-ADR-03 | Contas locais de emergência; sem segundo diretório; catálogo de backup fora do domínio | Diretório comprometido sem cópia limpa |
| LR-ADR-04 | IPs estáticos e zona exportada | Divergência de arquivos hosts |
| LR-ADR-05 | Duas mídias offline + manifesto + chave sob custódia | Rotação manual esquecida |
| LR-ADR-06 | Cloud apenas como cópia offsite imutável | Credencial de envio; política desbloqueável |
| LR-ADR-07 | Runbook gerado + exercícios curtos | Passos [ADAPTAR] não preenchidos |
| LR-ADR-08 | Sem CA interna; inventário de validade | Sem revogação local |
| LR-ADR-09 | Acesso de terceiros sob demanda; presencial contratado | Fornecedor indisponível em crise regional |

## 8. Dependências

As dependências por serviço estão no inventário e no catálogo. Dependências transversais que o LR assume explicitamente: pessoas (dois custodiantes), energia e acesso físico, mídia e sua rotação, chave de backup, licenças offline, contrato e disponibilidade de MSP/fornecedores, operadora de WAN. Nenhuma é eliminada por tecnologia neste pacote.

## 9. Comparação com o AR-01

Matriz completa: `matrices/comparison_AR01_vs_LR.csv`. Sem percentuais de economia, disponibilidade ou redução de risco — nada disso foi medido.

| Dimensão | AR-01 | AR-01-LR |
| --- | --- | --- |
| Pergunta | Que dependências impedem isolar e recuperar? | Como recuperar o essencial com equipe mínima? |
| Núcleo local | Identidade dedicada, DNS duplo, PKI, tempo, coletor, zona intermediária | Somente P1 validado |
| Recursos | Mais equipamentos, licenças e competências | Menos equipamentos; mais disciplina de rotação e exercício |
| Implantação / manutenção | Alta / alta para equipe pequena | Baixa-média / baixa-média |
| Dependências externas | Minimizadas no bootstrap | Minimizadas para P1 locais; P1 externos por contrato |
| Recuperação | Mais serviços locais, mais controles de confiança | Menos serviços locais; P2/P3 mais lentos |
| Riscos residuais | Complexidade excede a equipe; SPOF físico | Diretório comprometido; sem revogação; rotação esquecida; P1 externos |
| Mais apropriado quando | Há equipe para identidade/PKI e requisito de separação forte | 1–2 pessoas de TI, MSP por horas, sem margem para segundo ambiente |

As variantes não são excludentes: uma organização pode começar pelo LR e incorporar componentes do AR-01 (DNS secundário, diretório dedicado, PKI) quando a capacidade de operação crescer.

## 10. Implementação e laboratório

| Componente | Arquivo | O que faz | Limite |
| --- | --- | --- | --- |
| Classificador | `tools/criticality.py` | Valida inventário, classifica, detecta inversões, propõe elevações, calcula ondas | Não decide; depende de impactos declarados |
| Gerador de runbook | `tools/build_runbook.py` | Runbook P1 imprimível com campos de assinatura | Modelo; passos [ADAPTAR] |
| Drill local | `lab/restore_drill.py` | Cópias criptografadas (OpenSSL AES-256, PBKDF2) em duas mídias com manifesto; restauração em ondas; recusas | Arquivos sintéticos em diretório temporário; não é produto de backup |
| IaC offsite | `iac/{aws,azure,google}` | Bucket/conta com retenção imutável (Object Lock GOVERNANCE / WORM de contêiner / retention policy), sem acesso público, identidade de envio sem direito de apagar | Laboratório: retenção curta e desbloqueada |
| Verificação pós-apply | `iac/scripts/verify_offsite.sh` | Grava, lê, tenta apagar e sobrescrever com a identidade de envio | Não executado |

Verificações do drill: D01 cópias em duas mídias; D02 restauração fora de ordem recusada; D03 P1 restaurados em ondas; D04 cópia adulterada rejeitada e segunda mídia usada; D05 sem chave, restauração recusada; D06 cópia mais antiga que o RPO recusada por padrão; D07 cópia sem manifesto recusada; D08 P1 externos não tratados como restauração local.

Diferenças entre provedores na cópia offsite: AWS exige versionamento para Object Lock e o modo GOVERNANCE permite remoção por quem tem permissão de bypass (negada à identidade de envio). Azure usa WORM de contêiner, que não exige versionamento [S18], com o endpoint público restrito aos IPs de saída da utility. GCP usa retention policy de bucket; travar a política é irreversível [S19], por isso o laboratório a mantém desbloqueada.

## 11. Testes e resultados

Ver `validation/REPORT.md`. Resumo: classificador e runbook (10 testes), drill (8 verificações), invariantes HCL (29, incluindo 9 mutações negativas), aproximação de formatação e shellcheck executados neste ambiente; Checkov executado e reportado. **1.0.0:** Terraform `fmt`, `init`, `validate` e `test` aprovados nas três raízes (Azure 4/4, AWS 5/5, GCP 3/3 runs) pelo proponente com Terraform 1.13.5 em Windows. Nenhuma implantação.

Ensaios futuros:

| ID | Ensaio | Aceitação |
| --- | --- | --- |
| V-LR-01 | Restaurar um P1 real em isolamento a partir de mídia offline, executado por pessoa diferente de quem escreveu o runbook | Teste funcional aceito pelo dono; tempo por fase registrado |
| V-LR-02 | Login com conta local em cada P1 sem diretório; restauração do diretório em isolamento | Acessos permitidos e negados conforme política |
| V-LR-03 | Resolução de nomes P1 com DNS desligado e cache vazio | Sem falha silenciosa |
| V-LR-04 | Troca para a reserva fria | Tempo e passos manuais registrados |
| V-LR-05 | Cópia antiga, adulterada e chave ausente com o produto real | Recusas equivalentes a D04–D07 |
| V-LR-06 | plan/apply em conta descartável, `verify_offsite.sh`, destroy (validate/test já aprovados na 1.0.0) | Delete negado; dados íntegros; inventário pós-destroy |
| V-LR-07 | Tabletop: técnico ausente, MSP indisponível, WAN fora | Decisões e contatos funcionam sem a pessoa de TI |
| V-LR-08 | Validação da classificação com donos e avaliação OT dos serviços de fronteira | `validated_by_owner` e REV-OT preenchidos |

## 12. Limitações e riscos

- Cenário, impactos, tolerâncias e capacidades são hipóteses; nenhuma BIA real.
- Classificação provisória; limiares são propostas.
- Nenhum tempo de recuperação foi medido em sistema real; os tempos do drill referem-se a arquivos sintéticos.
- IaC validada por schema e testada com mocks; comportamento em APIs reais (retenção, negação de exclusão) não observado.
- Sem revogação de certificados no P1 (LR-ADR-08).
- Dependência de pessoas, energia, acesso físico e fornecedores permanece.
- Nenhuma afirmação sobre segurança, continuidade ou comportamento de sistemas OT.
- Nenhuma adoção, revisão independente ou parecer OT.

## 13. Referências

| ID | Fonte | Uso |
| --- | --- | --- |
| S03 | NIST SP 800-34 Rev. 1 — https://doi.org/10.6028/NIST.SP.800-34r1 | MTD/RTO/RPO, BIA |
| S04 | DOE CESER — Technical Assistance Partnership — https://www.energy.gov/ceser/articles/energy-departments-100-million-technical-assistance-partnership-set-strengthen | Contexto de restrição de recursos |
| S18 | Microsoft — immutable storage — https://learn.microsoft.com/azure/storage/blobs/immutable-version-level-worm-policies | WORM de contêiner × versão |
| S19 | Google Cloud — Bucket Lock — https://docs.cloud.google.com/storage/docs/bucket-lock | Retention policy |
| S20 | CISA et al. — #StopRansomware Guide — https://www.cisa.gov/stopransomware/ransomware-guide | Backups offline criptografados, testes, executáveis e licenças junto às cópias |
| S21 | AWS — S3 Object Lock — https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html | Modo GOVERNANCE (não consultado nesta sessão; conferir) |

Limites de uso das fontes: `references/references_limitations.csv`.

## 14. Registro técnico

A classificação utiliza inventário sintético. O escopo da avaliação OT consta em [Registro de validação](../review/REVIEW.md).

## Licenças

Copyright © 2026 Victor Laranjeira dos Santos. O código autoral, incluindo Terraform, scripts e testes, é disponibilizado sob a licença MIT. A documentação autoral, os diagramas e as matrizes são disponibilizados sob Creative Commons Atribuição 4.0 Internacional (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/. Ao compartilhar esses materiais, atribua o crédito ao autor e ao Utility Resilience Commons, inclua o link da licença e indique suas alterações. Materiais de terceiros mantêm seus próprios termos.

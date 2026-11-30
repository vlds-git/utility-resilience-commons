# Laboratórios Terraform AR-01 — 1.0.0

## Escopo exato

Cada diretório (`azure`, `aws`, `google`) é uma raiz Terraform independente. Não há módulo multicloud nem ligação entre os três laboratórios (o CIDR 10.77.0.0/16 se repete de propósito para comparação; **nunca interligar**).

| Modo | Variável | O que cria | Uso |
| --- | --- | --- | --- |
| Fundação (padrão) | `deploy_probe = false` | Rede, subnet fechada, DNS privado `ar01.test` com `recovery → 10.77.10.10`, storage versionado sem acesso público, expiração de versões antigas | Revisar controles e custos mínimos |
| Sonda funcional (ADR-09) | `deploy_probe = true` | + VM sintética 10.77.10.10 sem IP público nem entrada, identidade mínima, caminho privado ao storage, verificação C01–C07 no primeiro boot | Observar DNS, egress negado, acesso autenticado/anônimo e restauração de versão |
| Monitoramento opcional | `enable_flow_logs = true` (AWS, GCP) | Flow logs (AWS CloudWatch 7 dias; GCP log de subnet) | Diagnóstico; cobrado |

Nunca criado: AD, PKI de produção, VPN, peering, NAT, IP público, bastion, workload industrial, backup operacional. Nenhum recurso existente é importado.

**Status desta versão (1.0.0):** `terraform fmt`, `init`, `validate` e `test` aprovados nas três raízes com Terraform 1.13.5 (execução do proponente em Windows; `validation/`). Os testes usam mock providers. **Nenhum plan autenticado, apply ou destroy ocorreu**; o comportamento real (C01–C07) segue não observado.

## Versões e pré-requisitos

- Terraform 1.13.5; AzureRM 4.44.0; AWS 6.4.0; Google 7.0.0 (fixados).
- Conta/projeto de laboratório **descartável**, com faturamento e quotas. Azure: resource providers Microsoft.Network, Microsoft.Storage e Microsoft.Compute registrados. GCP: APIs Compute Engine, Cloud DNS, Cloud Storage e IAM habilitadas.
- Permissões do executor para criar e remover os recursos do próprio laboratório; com a sonda também: atribuição de papel (Azure), criação de papel IAM/instance profile (AWS), criação de conta de serviço e IAM de bucket (GCP).
- Autenticação temporária (CLI/SSO/ADC). Nunca gravar segredo, chave ou JSON de service account no repositório.
- Azure com sonda: chave pública `ssh-rsa` exigida pela plataforma (`probe_admin_ssh_public_key`). Não há caminho de entrada SSH.

## Validação sem implantação (primeiro passo obrigatório)

```bash
iac/scripts/lab.sh azure offline   # fmt -check, init -backend=false, validate, test (mocks)
iac/scripts/lab.sh aws offline
iac/scripts/lab.sh google offline
```

Os testes Terraform usam provedores simulados para verificar a fundação, a sonda privada, as restrições de configuração e os limites de retenção.

Suite offline do pacote (sem Terraform): `tests/run_checks.sh` na raiz do AR-01.

## Implantação somente em laboratório autorizado

```bash
cd iac/<cloud>
cp terraform.tfvars.example terraform.tfvars
# Editar identificadores, region, storage_name; ack_lab_only=true após conferir a conta.
# deploy_probe=true somente com custo aprovado.
cd ../..
iac/scripts/lab.sh <cloud> preflight     # mostra identidade e escopo
iac/scripts/lab.sh <cloud> plan          # plan salvo em iac/<cloud>/evidence/<UTC>/
# revisar plan.txt (criações, destruições, custo)
iac/scripts/lab.sh <cloud> apply         # pede confirmação digitada; aplica o plan salvo
```

Com a sonda, aguardar alguns minutos (boot e propagação de IAM; no Azure a permissão é criada antes da VM; a sonda tenta o storage por até ~13 min) e então:

```bash
iac/scripts/lab.sh <cloud> collect       # lê o console serial pelo plano de controle e avalia C01–C07
iac/scripts/lab.sh <cloud> denied        # negativos vistos de fora (anônimo; acesso fora do caminho privado)
```

`collect` só retorna veredito `ok` com exatamente as verificações C01–C07, nenhuma `FAIL`. C04 é sempre `OBSERVED`: o DNS da plataforma resolve nomes públicos e não é filtrado por regras do cliente (S06–S08). Esse resultado documenta a exceção; não é aprovação.

## Desmontagem segura

```bash
iac/scripts/lab.sh <cloud> destroy-plan  # revisar destroy-plan.txt
iac/scripts/lab.sh <cloud> destroy       # confirmação digitada
iac/scripts/lab.sh <cloud> inventory     # state remanescente
```

1. Confirmar conta/projeto e state antes de qualquer destruição; nunca destruir conta/projeto compartilhado.
2. Preservar evidência fora do conjunto a destruir. Revisar `plan.txt`/logs antes de compartilhar (contêm IDs de conta).
3. AWS/GCP mantêm `force_destroy = false`: buckets com objetos/versões bloqueiam a destruição. A sonda grava em `probe/<run>/`. Remover esses objetos **sintéticos** com credencial autorizada e repetir; não alterar `force_destroy`. Na AWS a política de bucket bloqueia Get/Put fora do endpoint, mas **não** List/Delete, justamente para permitir esta etapa.
4. Azure: a exclusão da conta remove os dados; com soft delete o contêiner pode permanecer recuperável por 7 dias.
5. Conferir no console/CLI do provedor e na fatura que os recursos sumiram. State vazio não prova ausência de órfãos.

## Diferenças que importam

Ver `matrices/cloud_equivalence.csv`. Resumo:

| Item | Azure | AWS | GCP |
| --- | --- | --- | --- |
| Bloqueio de saída | NSG deny-all 4096 + UDR None + default outbound off | Tabela sem rota de internet + NACL + SG | Rotas padrão removidas + firewall deny 100 |
| Exceções da sonda | Allow 443 → 10.77.20.0/24 (private endpoint) e 80 → IMDS, prioridades 100/101 | SG egress 443 só para prefix list do S3; NACL 443/efêmeras | Allow 443 → faixas PGA para a conta de serviço da sonda |
| Exceção de plataforma | 168.63.129.16 / DNS | AmazonProvidedDNS / IMDS | Metadata server |
| Confinamento do dado | Rede pública do storage desligada | Política de bucket: Get/Put só via endpoint | Não há (sem VPC-SC) |
| Provider | `storage_use_azuread`, sem data plane | — | — |

Versionamento não é backup validado, imutabilidade ou proteção contra administrador comprometido. Para imutabilidade, ver a variante AR-01-LR (cópia offsite com retenção).

## Custos

Fundação: DNS, storage, operações e logs podem gerar cobrança. Sonda: VM (Azure Standard_B1s / AWS t3.micro / GCP e2-micro), disco, private endpoint (Azure), zonas DNS adicionais. Não estimamos preço (região, contrato e duração não definidos). Antes do apply, usar as calculadoras oficiais e registrar custo previsto, limite e responsável. Alerta de orçamento não é limite rígido. Destruir ao fim da sessão.

## Diagnóstico

- `collect` sem bloco de resultado: a sonda ainda não terminou ou o console foi truncado; aguardar e repetir.
- C05 falhando por 403 no início: propagação de RBAC/IAM; a sonda repete por ~13 min. Persistindo, conferir papel/escopo.
- GCP C05 falhando por conexão: conferir rotas PGA, zona `googleapis.com` e regra `allow-pga` (faixas podem ter mudado, S16).
- Erros de schema em `validate`: corrigir e registrar em nova versão antes do apply.

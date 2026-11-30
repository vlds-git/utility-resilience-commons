# AR-01-LR — Cópia offsite imutável (laboratório)

Três raízes independentes com o mesmo objetivo e mecanismos diferentes. Nenhuma cria rede, VM ou caminho para o ambiente local; a cópia offsite **não participa do bootstrap P1** (LR-ADR-06).

| | AWS | Azure | GCP |
| --- | --- | --- | --- |
| Imutabilidade | S3 Object Lock, modo GOVERNANCE, retenção padrão `retention_days` | WORM de contêiner (time-based), desbloqueado | Retention policy de bucket, desbloqueada |
| Versionamento | Obrigatório (Object Lock) + expiração de não correntes | Desligado (WORM de contêiner não exige) [S18] | Desligado; a política impede apagar/substituir [S19] |
| Acesso público | Bloqueado | Endpoint público só para `allowed_ipv4`; sem chave compartilhada | Public access prevention |
| Identidade de envio | Role assumível por `uploader_principal_arn`: Put/Get/List; deny explícito a Delete, Bypass, retenção | Storage Blob Data Contributor no contêiner (apagar bloqueado pela retenção) | objectCreator + objectViewer |
| Remoção no laboratório | Esperar `retention_days` ou bypass por administrador autorizado | Remover a política desbloqueada (administrador) e então os blobs | Esperar retenção ou remover a política desbloqueada |

**Nunca** usar COMPLIANCE (AWS), política travada (Azure) ou Bucket Lock (GCP) em laboratório: tornam a remoção impossível até expirar. As variáveis impedem isso.

## Fluxo

```bash
cd iac/<cloud>
terraform init -backend=false -input=false -lockfile=readonly && terraform validate && terraform test   # aprovado na 1.0.0 (Windows)
cp terraform.tfvars.example terraform.tfvars   # editar; ack_lab_only=true somente em conta descartável
terraform init -input=false -lockfile=readonly
terraform plan -out=review.tfplan && terraform show -no-color review.tfplan
terraform apply review.tfplan
# com a identidade de ENVIO (não administrador):
../scripts/verify_offsite.sh <cloud> <bucket|conta> [contêiner]
# após a retenção expirar, remover objetos sintéticos com identidade autorizada:
terraform plan -destroy -out=destroy.tfplan && terraform apply destroy.tfplan
```

Esperado em `verify_offsite.sh`: escrita e leitura com hash correto; exclusão negada; sobrescrita negada (Azure, GCP) ou nova versão retida (AWS). Custos: armazenamento, operações e saída de dados; sem estimativa. Lockfiles copiados do AR-01 (mesmas versões de provider).

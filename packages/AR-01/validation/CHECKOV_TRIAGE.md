# Triagem das verificações estáticas

| Regra | Recurso | Resultado | Justificativa |
| --- | --- | --- | --- |
| CKV2_AWS_61 lifecycle | aws_s3_bucket.vault | Atendido | expiração de versões antigas |
| CKV2_AWS_11 VPC flow logs | aws_vpc.lab | Aprovado (opcional) | `enable_flow_logs`; padrão desligado por custo |
| CKV_GCP_26 flow logs | subnet | Aprovado (opcional) | idem |
| CKV2_AZURE_33 private endpoint | storage | Aprovado (com sonda) | Private endpoint criado com `deploy_probe=true` |
| CKV2_AWS_23 A record sem recurso | route53 record | Aprovado | Registro agora pertence à sonda quando habilitada |
| CKV_GCP_74 Private Google Access | subnet | Falha (padrão) | Aceito: PGA só é ligado com a sonda; sem ela nenhuma API deve ser alcançável |
| CKV_AWS_145 / CKV2_AZURE_1 CMK | storage | Falha | Aceito: dados sintéticos; KMS/Key Vault acrescentariam custo, rotação e dependência de chave sem ganho para o objetivo do laboratório |
| CKV_AWS_144 / CKV_AZURE_206 replicação | storage | Falha | Aceito: laboratório descartável; replicação duplicaria custo. Cópia offsite imutável é tratada no AR-01-LR |
| CKV_AWS_18 / CKV_GCP_62 / CKV_AZURE_33 / CKV2_AZURE_21 logging de acesso | storage | Falha | Aceito: exigiria bucket/conta de logs adicional; o laboratório registra resultados pela sonda. Reavaliar em extensão com dados reais |
| CKV2_AWS_62 notificações de evento | bucket | Falha | Aceito: sem consumidor de eventos no escopo |
| CKV2_AZURE_31 NSG na subnet de endpoints | azurerm_subnet.endpoints | Falha | Aceito: private endpoint não aplica NSG com políticas de rede desabilitadas (padrão); a filtragem ocorre no NSG da subnet de origem (regra allow 443 → 10.77.20.0/24) |

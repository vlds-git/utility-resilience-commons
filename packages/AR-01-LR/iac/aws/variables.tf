variable "name" {
  description = "Identificador do laboratorio, sem dados reais."
  type        = string
  default     = "ar01lr"
  validation {
    condition     = can(regex("^[a-z][a-z0-9]{5,14}$", var.name))
    error_message = "Use de 6 a 15 letras minusculas/digitos, com letra inicial."
  }
}
variable "ack_lab_only" {
  description = "Confirmacao explicita de ambiente descartavel autorizado."
  type        = bool
  default     = false
  validation {
    condition     = var.ack_lab_only
    error_message = "Defina ack_lab_only=true somente para um laboratorio autorizado."
  }
}
variable "account_id" {
  type = string
  validation {
    condition     = can(regex("^[0-9]{12}$", var.account_id))
    error_message = "Informe os 12 digitos da conta sandbox autorizada."
  }
}
variable "region" {
  type    = string
  default = "us-east-2"
}
variable "bucket_name" {
  type = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{6,40}[a-z0-9]$", var.bucket_name))
    error_message = "Use nome simples de 8 a 42 caracteres, letras, digitos e hifens."
  }
}
variable "retention_days" {
  description = "Retencao padrao (Object Lock). Laboratorio: curta, para permitir desmontagem."
  type        = number
  default     = 1
  validation {
    condition     = var.retention_days >= 1 && var.retention_days <= 30
    error_message = "No laboratorio use de 1 a 30 dias. Valores de producao exigem decisao do dono dos dados."
  }
}
variable "lock_mode" {
  description = "Somente GOVERNANCE no laboratorio; COMPLIANCE impede remocao ate expirar."
  type        = string
  default     = "GOVERNANCE"
  validation {
    condition     = var.lock_mode == "GOVERNANCE"
    error_message = "COMPLIANCE nao e permitido neste laboratorio."
  }
}
variable "uploader_principal_arn" {
  description = "Principal autorizado a assumir o papel de envio (ex.: role do servidor de backup)."
  type        = string
  validation {
    condition     = can(regex("^arn:aws:iam::[0-9]{12}:(role|user)/[A-Za-z0-9+=,.@_/-]+$", var.uploader_principal_arn))
    error_message = "Informe um ARN de role ou user IAM."
  }
}

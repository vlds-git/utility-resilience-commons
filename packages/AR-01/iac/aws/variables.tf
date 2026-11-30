variable "name" {
  description = "Identificador do laboratorio, sem dados reais."
  type        = string
  default     = "ar01lab"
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
variable "storage_name" {
  type        = string
  description = "Bucket globalmente unico."
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{6,40}[a-z0-9]$", var.storage_name))
    error_message = "Use nome simples de 8 a 42 caracteres, letras, digitos e hifens."
  }
}

# ---- 1.0.0: optional synthetic probe (ADR-09). Creates billable compute.
variable "deploy_probe" {
  description = "Cria instancia sintetica sem IP publico, gateway endpoint S3 e teste funcional."
  type        = bool
  default     = false
}
variable "probe_instance_type" {
  type    = string
  default = "t3.micro"
}
variable "probe_ami_id" {
  description = "AMI explicita (opcional). Vazio: parametro publico SSM do Amazon Linux 2023."
  type        = string
  default     = ""
  validation {
    condition     = var.probe_ami_id == "" || can(regex("^ami-[0-9a-f]{8,17}$", var.probe_ami_id))
    error_message = "Informe um ID ami-... ou deixe vazio."
  }
}
variable "enable_flow_logs" {
  description = "VPC flow logs para CloudWatch (cobrado; retencao de 7 dias)."
  type        = bool
  default     = false
}

# ---- 1.0.0: bounded history cost for the versioned lab storage.
variable "noncurrent_version_days" {
  description = "Dias ate remover versoes nao correntes do storage de laboratorio."
  type        = number
  default     = 30
  validation {
    condition     = var.noncurrent_version_days >= 7 && var.noncurrent_version_days <= 365
    error_message = "Use entre 7 e 365 dias."
  }
}

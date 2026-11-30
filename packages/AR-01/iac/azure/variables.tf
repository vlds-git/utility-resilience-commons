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

variable "subscription_id" { type = string }
variable "region" {
  type    = string
  default = "eastus2"
}
variable "storage_name" {
  type        = string
  description = "Nome global unico; sem identificadores pessoais."
  validation {
    condition     = can(regex("^[a-z0-9]{3,24}$", var.storage_name))
    error_message = "Storage deve conter de 3 a 24 letras minusculas/digitos."
  }
}

# ---- 1.0.0: optional synthetic probe (ADR-09). Creates billable compute.
variable "deploy_probe" {
  description = "Cria VM sintetica sem IP publico, private endpoint de blob e teste funcional."
  type        = bool
  default     = false
}
variable "probe_vm_size" {
  type    = string
  default = "Standard_B1s"
}
variable "probe_admin_ssh_public_key" {
  description = "Chave publica RSA exigida pela plataforma. Nao ha caminho de entrada SSH."
  type        = string
  default     = ""
  validation {
    condition     = !var.deploy_probe || can(regex("^ssh-rsa AAAA[0-9A-Za-z+/=]+", var.probe_admin_ssh_public_key))
    error_message = "Com deploy_probe=true informe uma chave publica ssh-rsa."
  }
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

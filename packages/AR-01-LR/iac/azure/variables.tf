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
variable "subscription_id" { type = string }
variable "region" {
  type    = string
  default = "eastus2"
}
variable "storage_name" {
  type = string
  validation {
    condition     = can(regex("^[a-z0-9]{3,24}$", var.storage_name))
    error_message = "Storage deve conter de 3 a 24 letras minusculas/digitos."
  }
}
variable "allowed_ipv4" {
  description = "IPs/CIDRs publicos de saida do servidor de backup da utility (lista de permissao do storage)."
  type        = list(string)
  validation {
    condition     = length(var.allowed_ipv4) > 0 && alltrue([for c in var.allowed_ipv4 : can(cidrhost(strcontains(c, "/") ? c : "${c}/32", 0)) && !startswith(c, "0.0.0.0") && !endswith(c, "/31") && !endswith(c, "/32")])
    error_message = "Informe ao menos um IP/CIDR valido; 0.0.0.0/0 nao e permitido; use IP simples em vez de /31 ou /32."
  }
}
variable "retention_days" {
  type    = number
  default = 1
  validation {
    condition     = var.retention_days >= 1 && var.retention_days <= 30
    error_message = "No laboratorio use de 1 a 30 dias."
  }
}
variable "uploader_principal_id" {
  description = "Object ID (Entra ID) da identidade do job de backup."
  type        = string
  validation {
    condition     = can(regex("^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", var.uploader_principal_id))
    error_message = "Informe um GUID."
  }
}

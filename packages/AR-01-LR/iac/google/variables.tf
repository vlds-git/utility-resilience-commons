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
variable "project_id" { type = string }
variable "region" {
  type    = string
  default = "us-central1"
}
variable "bucket_name" {
  type = string
  validation {
    condition     = can(regex("^[a-z][a-z0-9-]{6,40}[a-z0-9]$", var.bucket_name))
    error_message = "Use nome simples de 8 a 42 caracteres, letras, digitos e hifens."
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
variable "uploader_member" {
  description = "Principal do job de backup, ex.: serviceAccount:backup@projeto.iam.gserviceaccount.com"
  type        = string
  validation {
    condition     = can(regex("^(serviceAccount|user|group):[^@]+@[^@]+$", var.uploader_member))
    error_message = "Use serviceAccount:, user: ou group: seguido de e-mail."
  }
}

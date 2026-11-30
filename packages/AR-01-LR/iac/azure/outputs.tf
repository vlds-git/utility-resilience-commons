output "offsite_account" { value = azurerm_storage_account.offsite.name }
output "offsite_container" { value = azurerm_storage_container.offsite.name }
output "scope" { value = "LAB ONLY: offsite immutable copy for synthetic data; not in the P1 bootstrap path" }

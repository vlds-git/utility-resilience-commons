output "network_id" { value = azurerm_virtual_network.lab.id }
output "private_zone" { value = azurerm_private_dns_zone.lab.name }
output "empty_vault" { value = azurerm_storage_account.vault.id }
output "scope" { value = "LAB ONLY: synthetic probe at most; no production restore, no OT isolation" }

output "probe_enabled" { value = var.deploy_probe }
output "probe_vm_name" { value = var.deploy_probe ? azurerm_linux_virtual_machine.probe[0].name : null }
output "resource_group" { value = azurerm_resource_group.lab.name }
output "collect_command" {
  description = "Read-only control-plane command used by scripts/lab.sh collect."
  value       = var.deploy_probe ? "az vm boot-diagnostics get-boot-log --resource-group ${azurerm_resource_group.lab.name} --name ${azurerm_linux_virtual_machine.probe[0].name}" : null
}

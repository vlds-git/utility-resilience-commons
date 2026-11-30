# AR-01-LR offsite copy on Azure: container-level time-based retention (WORM),
# unlocked in the lab. Public endpoint restricted to the utility egress IPs; no
# shared key. Not in the P1 bootstrap path (LR-ADR-06).
resource "azurerm_resource_group" "lr" {
  name     = "${var.name}-rg"
  location = var.region
  tags     = { package = "AR-01-LR", environment = "lab" }
}
resource "azurerm_storage_account" "offsite" {
  name                            = var.storage_name
  resource_group_name             = azurerm_resource_group.lr.name
  location                        = azurerm_resource_group.lr.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  min_tls_version                 = "TLS1_2"
  https_traffic_only_enabled      = true
  public_network_access_enabled   = true
  allow_nested_items_to_be_public = false
  shared_access_key_enabled       = false
  default_to_oauth_authentication = true
  network_rules {
    default_action = "Deny"
    ip_rules       = var.allowed_ipv4
    bypass         = ["None"]
  }
  blob_properties {
    delete_retention_policy { days = 7 }
    container_delete_retention_policy { days = 7 }
  }
  tags = { package = "AR-01-LR", environment = "lab" }
}
resource "azurerm_storage_container" "offsite" {
  name                  = "offsite"
  storage_account_id    = azurerm_storage_account.offsite.id
  container_access_type = "private"
}
# Unlocked in the lab so that teardown remains possible. A locked policy cannot
# be shortened or removed; locking is a production decision (LR-ADR-05).
resource "azurerm_storage_container_immutability_policy" "offsite" {
  storage_container_resource_manager_id = azurerm_storage_container.offsite.id
  immutability_period_in_days           = var.retention_days
  protected_append_writes_enabled       = false
  locked                                = false
}
resource "azurerm_role_assignment" "uploader" {
  scope                = azurerm_storage_container.offsite.id
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = var.uploader_principal_id
}

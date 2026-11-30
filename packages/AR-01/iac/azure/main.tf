locals {
  probe    = var.deploy_probe
  probe_ip = "10.77.10.10"
  tags     = { package = "AR-01", environment = "lab" }

  # Deny-all rules are kept. Azure accepts priorities 100-4096 only, so the
  # deny-all rules sit at 4096 and the probe
  # allows at 100/101: HTTPS to the private endpoint subnet and HTTP to the
  # instance metadata service (managed identity token). Platform default rules
  # (65000+) remain below the deny-all.
  nsg_rules = concat(
    local.probe ? [
      { name = "allow-out-blob-pe", priority = 100, direction = "Outbound", access = "Allow", protocol = "Tcp", port = "443", source = "10.77.10.0/24", destination = "10.77.20.0/24" },
      { name = "allow-out-imds", priority = 101, direction = "Outbound", access = "Allow", protocol = "Tcp", port = "80", source = "10.77.10.0/24", destination = "169.254.169.254/32" },
    ] : [],
    [
      { name = "deny-inbound", priority = 4096, direction = "Inbound", access = "Deny", protocol = "*", port = "*", source = "*", destination = "*" },
      { name = "deny-outbound", priority = 4096, direction = "Outbound", access = "Deny", protocol = "*", port = "*", source = "*", destination = "*" },
    ]
  )
}

resource "azurerm_resource_group" "lab" {
  name     = "${var.name}-rg"
  location = var.region
  tags     = local.tags
}
resource "azurerm_virtual_network" "lab" {
  name                = "${var.name}-vnet"
  location            = azurerm_resource_group.lab.location
  resource_group_name = azurerm_resource_group.lab.name
  address_space       = ["10.77.0.0/16"]
}
resource "azurerm_subnet" "recovery" {
  name                            = "recovery"
  resource_group_name             = azurerm_resource_group.lab.name
  virtual_network_name            = azurerm_virtual_network.lab.name
  address_prefixes                = ["10.77.10.0/24"]
  default_outbound_access_enabled = false
}
resource "azurerm_network_security_group" "closed" {
  name                = "${var.name}-closed"
  location            = azurerm_resource_group.lab.location
  resource_group_name = azurerm_resource_group.lab.name
  dynamic "security_rule" {
    for_each = { for r in local.nsg_rules : r.name => r }
    content {
      name                       = security_rule.value.name
      priority                   = security_rule.value.priority
      direction                  = security_rule.value.direction
      access                     = security_rule.value.access
      protocol                   = security_rule.value.protocol
      source_port_range          = "*"
      destination_port_range     = security_rule.value.port
      source_address_prefix      = security_rule.value.source
      destination_address_prefix = security_rule.value.destination
    }
  }
}
resource "azurerm_subnet_network_security_group_association" "closed" {
  subnet_id                 = azurerm_subnet.recovery.id
  network_security_group_id = azurerm_network_security_group.closed.id
}
resource "azurerm_route_table" "closed" {
  name                          = "${var.name}-routes"
  location                      = azurerm_resource_group.lab.location
  resource_group_name           = azurerm_resource_group.lab.name
  bgp_route_propagation_enabled = false
  route {
    name           = "discard-default"
    address_prefix = "0.0.0.0/0"
    next_hop_type  = "None"
  }
}
resource "azurerm_subnet_route_table_association" "closed" {
  subnet_id      = azurerm_subnet.recovery.id
  route_table_id = azurerm_route_table.closed.id
}
resource "azurerm_private_dns_zone" "lab" {
  name                = "ar01.test"
  resource_group_name = azurerm_resource_group.lab.name
}
resource "azurerm_private_dns_zone_virtual_network_link" "lab" {
  name                  = "lab"
  resource_group_name   = azurerm_resource_group.lab.name
  private_dns_zone_name = azurerm_private_dns_zone.lab.name
  virtual_network_id    = azurerm_virtual_network.lab.id
  registration_enabled  = false
}
# 1.0.0 placeholder kept. With deploy_probe=true the probe NIC owns this address.
resource "azurerm_private_dns_a_record" "placeholder" {
  name                = "recovery"
  zone_name           = azurerm_private_dns_zone.lab.name
  resource_group_name = azurerm_resource_group.lab.name
  ttl                 = 60
  records             = [local.probe_ip]
}
# Storage account: public network and shared key stay disabled. Without the
# probe, no data plane path exists. With the probe, the only path is the
# private endpoint below.
resource "azurerm_storage_account" "vault" {
  name                            = var.storage_name
  resource_group_name             = azurerm_resource_group.lab.name
  location                        = azurerm_resource_group.lab.location
  account_tier                    = "Standard"
  account_replication_type        = "LRS"
  min_tls_version                 = "TLS1_2"
  https_traffic_only_enabled      = true
  public_network_access_enabled   = false
  allow_nested_items_to_be_public = false
  shared_access_key_enabled       = false
  default_to_oauth_authentication = true
  blob_properties {
    versioning_enabled = true
    delete_retention_policy { days = 7 }
    container_delete_retention_policy { days = 7 }
  }
  tags = local.tags
}

# 1.0.0: management policy through Azure Resource Manager.
resource "azurerm_storage_management_policy" "vault" {
  storage_account_id = azurerm_storage_account.vault.id
  rule {
    name    = "expire-old-versions"
    enabled = true
    filters {
      blob_types = ["blockBlob"]
    }
    actions {
      version {
        delete_after_days_since_creation = var.noncurrent_version_days
      }
    }
  }
}

# ------------------------------------------------------------------ 1.0.0 probe
resource "azurerm_subnet" "endpoints" {
  count                = local.probe ? 1 : 0
  name                 = "endpoints"
  resource_group_name  = azurerm_resource_group.lab.name
  virtual_network_name = azurerm_virtual_network.lab.name
  address_prefixes     = ["10.77.20.0/24"]
}
resource "azurerm_private_dns_zone" "blob" {
  count               = local.probe ? 1 : 0
  name                = "privatelink.blob.core.windows.net"
  resource_group_name = azurerm_resource_group.lab.name
}
resource "azurerm_private_dns_zone_virtual_network_link" "blob" {
  count                 = local.probe ? 1 : 0
  name                  = "blob"
  resource_group_name   = azurerm_resource_group.lab.name
  private_dns_zone_name = azurerm_private_dns_zone.blob[0].name
  virtual_network_id    = azurerm_virtual_network.lab.id
  registration_enabled  = false
}
resource "azurerm_private_endpoint" "blob" {
  count               = local.probe ? 1 : 0
  name                = "${var.name}-blob-pe"
  location            = azurerm_resource_group.lab.location
  resource_group_name = azurerm_resource_group.lab.name
  subnet_id           = azurerm_subnet.endpoints[0].id
  private_service_connection {
    name                           = "blob"
    private_connection_resource_id = azurerm_storage_account.vault.id
    subresource_names              = ["blob"]
    is_manual_connection           = false
  }
  private_dns_zone_group {
    name                 = "blob"
    private_dns_zone_ids = [azurerm_private_dns_zone.blob[0].id]
  }
  tags = local.tags
}
# Created through Azure Resource Manager (storage_account_id), not the data plane.
resource "azurerm_storage_container" "probe" {
  count                 = local.probe ? 1 : 0
  name                  = "probe"
  storage_account_id    = azurerm_storage_account.vault.id
  container_access_type = "private"
}
# 1.0.0: user-assigned identity, so the data role exists before the VM
# boots (no RBAC propagation race) and its IDs are known independently of the VM.
resource "azurerm_user_assigned_identity" "probe" {
  count               = local.probe ? 1 : 0
  name                = "${var.name}-probe-id"
  location            = azurerm_resource_group.lab.location
  resource_group_name = azurerm_resource_group.lab.name
  tags                = local.tags
}
resource "azurerm_network_interface" "probe" {
  count               = local.probe ? 1 : 0
  name                = "${var.name}-probe-nic"
  location            = azurerm_resource_group.lab.location
  resource_group_name = azurerm_resource_group.lab.name
  ip_configuration {
    name                          = "primary"
    subnet_id                     = azurerm_subnet.recovery.id
    private_ip_address_allocation = "Static"
    private_ip_address            = local.probe_ip
  }
  tags = local.tags
}
resource "azurerm_linux_virtual_machine" "probe" {
  count                           = local.probe ? 1 : 0
  name                            = "${var.name}-probe"
  resource_group_name             = azurerm_resource_group.lab.name
  location                        = azurerm_resource_group.lab.location
  size                            = var.probe_vm_size
  admin_username                  = "ar01admin"
  disable_password_authentication = true
  network_interface_ids           = [azurerm_network_interface.probe[0].id]

  custom_data = base64encode(templatefile("${path.module}/../shared/probe/boot.sh.tftpl", {
    probe_gz_b64   = base64gzip(file("${path.module}/../shared/probe/probe.py"))
    cloud          = "azure"
    zone           = azurerm_private_dns_zone.lab.name
    expect_name    = "recovery.${azurerm_private_dns_zone.lab.name}"
    expect_ip      = local.probe_ip
    bucket         = ""
    account        = azurerm_storage_account.vault.name
    container      = azurerm_storage_container.probe[0].name
    region         = var.region
    client_id      = azurerm_user_assigned_identity.probe[0].client_id
    egress_targets = "1.1.1.1:443,9.9.9.9:443"
  }))

  admin_ssh_key {
    username   = "ar01admin"
    public_key = var.probe_admin_ssh_public_key
  }
  os_disk {
    caching              = "ReadWrite"
    storage_account_type = "Standard_LRS"
  }
  source_image_reference {
    publisher = "Canonical"
    offer     = "ubuntu-24_04-lts"
    sku       = "server"
    version   = "latest"
  }
  identity {
    type         = "UserAssigned"
    identity_ids = [azurerm_user_assigned_identity.probe[0].id]
  }
  # Managed boot diagnostics: serial log is read through the control plane.
  boot_diagnostics {}
  tags       = local.tags
  depends_on = [azurerm_role_assignment.probe_blob]
}
resource "azurerm_role_assignment" "probe_blob" {
  count                = local.probe ? 1 : 0
  scope                = "${azurerm_storage_account.vault.id}/blobServices/default/containers/${azurerm_storage_container.probe[0].name}"
  role_definition_name = "Storage Blob Data Contributor"
  principal_id         = azurerm_user_assigned_identity.probe[0].principal_id
  principal_type       = "ServicePrincipal"
}

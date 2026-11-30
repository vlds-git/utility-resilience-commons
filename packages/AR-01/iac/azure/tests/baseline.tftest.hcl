# Mock provider: no Azure API is called and no resource is created. AzureRM
# validates resource-ID formats even with mocks, so IDs referenced by other
# resources get Azure-shaped placeholder values.
mock_provider "azurerm" {
  mock_resource "azurerm_resource_group" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/ar01lab-rg"
    }
  }
  mock_resource "azurerm_virtual_network" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/ar01lab-rg/providers/Microsoft.Network/virtualNetworks/ar01lab-vnet"
    }
  }
  mock_resource "azurerm_subnet" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/ar01lab-rg/providers/Microsoft.Network/virtualNetworks/ar01lab-vnet/subnets/recovery"
    }
  }
  mock_resource "azurerm_network_security_group" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/ar01lab-rg/providers/Microsoft.Network/networkSecurityGroups/ar01lab-closed"
    }
  }
  mock_resource "azurerm_route_table" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/ar01lab-rg/providers/Microsoft.Network/routeTables/ar01lab-routes"
    }
  }
  mock_resource "azurerm_private_dns_zone" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/ar01lab-rg/providers/Microsoft.Network/privateDnsZones/ar01.test"
    }
  }
  mock_resource "azurerm_network_interface" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/ar01lab-rg/providers/Microsoft.Network/networkInterfaces/ar01lab-probe-nic"
    }
  }
  mock_resource "azurerm_storage_account" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/ar01lab-rg/providers/Microsoft.Storage/storageAccounts/ar01replaceunique"
    }
  }
  mock_resource "azurerm_storage_container" {
    defaults = {
      id = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/ar01lab-rg/providers/Microsoft.Storage/storageAccounts/ar01replaceunique/blobServices/default/containers/probe"
    }
  }
  mock_resource "azurerm_user_assigned_identity" {
    defaults = {
      id           = "/subscriptions/00000000-0000-0000-0000-000000000000/resourceGroups/ar01lab-rg/providers/Microsoft.ManagedIdentity/userAssignedIdentities/ar01lab-probe-id"
      principal_id = "11111111-1111-1111-1111-111111111111"
      client_id    = "22222222-2222-2222-2222-222222222222"
      tenant_id    = "33333333-3333-3333-3333-333333333333"
    }
  }
}
variables {
  name            = "ar01lab"
  ack_lab_only    = true
  storage_name    = "ar01replaceunique"
  subscription_id = "00000000-0000-0000-0000-000000000000"
}
run "closed_foundation" {
  command = plan
  assert {
    condition     = azurerm_subnet.recovery.default_outbound_access_enabled == false
    error_message = "Outbound access must be disabled"
  }
  assert {
    condition     = alltrue([for r in azurerm_network_security_group.closed.security_rule : r.access == "Deny"])
    error_message = "Network rules must deny"
  }
  assert {
    condition     = azurerm_storage_account.vault.public_network_access_enabled == false && azurerm_storage_account.vault.shared_access_key_enabled == false
    error_message = "Storage public network and shared key must be disabled"
  }
  assert {
    condition     = azurerm_storage_account.vault.blob_properties[0].versioning_enabled
    error_message = "Versioning required"
  }
  assert {
    condition     = length(azurerm_linux_virtual_machine.probe) == 0 && length(azurerm_private_endpoint.blob) == 0
    error_message = "Probe resources must not exist unless deploy_probe=true"
  }
  assert {
    condition     = azurerm_storage_management_policy.vault.rule[0].actions[0].version[0].delete_after_days_since_creation == 30
    error_message = "Noncurrent versions must expire"
  }
}
run "reject_unacknowledged_lab" {
  command = plan
  variables { ack_lab_only = false }
  expect_failures = [var.ack_lab_only]
}
run "reject_invalid_name" {
  command = plan
  variables { name = "bad name" }
  expect_failures = [var.name]
}
run "reject_probe_without_key" {
  command = plan
  variables { deploy_probe = true }
  expect_failures = [var.probe_admin_ssh_public_key]
}
run "probe_plan_is_private" {
  command = plan
  variables {
    deploy_probe               = true
    probe_admin_ssh_public_key = "ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAABgQCd2GXUCh6OClpOHiQ9jhs/2w1ys1+3RrSAYnwkcrxFSNXJRxqD7AuUwHHGbSKsfV47oowldOzczozIlEZc0C9zqyJcvbC3eRGiAFDe3lUoByB+FZc0VpGy5PX4myPPFkMu7SatbeN1QWTVf2bjKzf/QnlxwT4MMTzDz9KZy56c2usHjY6tuIQL+Hj72oRVJeDYUZ1jESo3KTqMrQAb9jvvrSboaR47wQVxcu3GgY2cFH4KQjaErrWBhZlKSG5hKQj9ycX8qiXjRR749imVVQRaEm2q0JdujwRCHqLHa2D8afCaHqyPqwNG/s6aVtEmLWnr/DlnR68X2H82As36k3Q2rYde+dlH0gV1Qr9g6mkE/uH2+WvWk6rFdgR0GdBqXgcAqb//LFMRAPdw96FEAycL/TENPe1eSA9+aTuKVkXibyoM4uckfTGqBa04R1rRIHNCfSJ+H5onVWekWLTdCjNI3axsncQ1nsGRpbiDcf2Bq+zPIJanTbVZM0fZ+js2USU= ar01-test-fixture-public-key-only"
  }
  assert {
    condition     = alltrue([for r in azurerm_network_security_group.closed.security_rule : r.access == "Deny" || (r.direction == "Outbound" && r.priority < 4096 && contains(["10.77.20.0/24", "169.254.169.254/32"], r.destination_address_prefix))])
    error_message = "Only narrow outbound allows to the private endpoint subnet and IMDS are permitted"
  }
  assert {
    condition     = length([for r in azurerm_network_security_group.closed.security_rule : r if r.direction == "Inbound" && r.access == "Allow"]) == 0
    error_message = "No inbound allow rule"
  }
  assert {
    condition     = azurerm_network_interface.probe[0].ip_configuration[0].private_ip_address == "10.77.10.10"
    error_message = "Probe must own the address published in the private zone"
  }
  assert {
    condition     = azurerm_storage_account.vault.public_network_access_enabled == false
    error_message = "Probe must reach storage only through the private endpoint"
  }
  assert {
    condition     = length(azurerm_private_endpoint.blob[0].private_service_connection[0].subresource_names) == 1 && contains(azurerm_private_endpoint.blob[0].private_service_connection[0].subresource_names, "blob")
    error_message = "Private endpoint must target the blob subresource"
  }
  assert {
    condition     = azurerm_role_assignment.probe_blob[0].role_definition_name == "Storage Blob Data Contributor"
    error_message = "Data role must be scoped to the probe container"
  }
}
run "probe_apply_with_mocks" {
  command = apply
  variables {
    deploy_probe               = true
    probe_admin_ssh_public_key = "ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAABgQCd2GXUCh6OClpOHiQ9jhs/2w1ys1+3RrSAYnwkcrxFSNXJRxqD7AuUwHHGbSKsfV47oowldOzczozIlEZc0C9zqyJcvbC3eRGiAFDe3lUoByB+FZc0VpGy5PX4myPPFkMu7SatbeN1QWTVf2bjKzf/QnlxwT4MMTzDz9KZy56c2usHjY6tuIQL+Hj72oRVJeDYUZ1jESo3KTqMrQAb9jvvrSboaR47wQVxcu3GgY2cFH4KQjaErrWBhZlKSG5hKQj9ycX8qiXjRR749imVVQRaEm2q0JdujwRCHqLHa2D8afCaHqyPqwNG/s6aVtEmLWnr/DlnR68X2H82As36k3Q2rYde+dlH0gV1Qr9g6mkE/uH2+WvWk6rFdgR0GdBqXgcAqb//LFMRAPdw96FEAycL/TENPe1eSA9+aTuKVkXibyoM4uckfTGqBa04R1rRIHNCfSJ+H5onVWekWLTdCjNI3axsncQ1nsGRpbiDcf2Bq+zPIJanTbVZM0fZ+js2USU= ar01-test-fixture-public-key-only"
  }
  assert {
    condition     = endswith(azurerm_role_assignment.probe_blob[0].scope, "/blobServices/default/containers/probe")
    error_message = "Role assignment must be scoped to the probe container"
  }
  assert {
    condition     = output.collect_command != null
    error_message = "Collect command must be produced when the probe exists"
  }
  assert {
    condition     = azurerm_role_assignment.probe_blob[0].principal_id == azurerm_user_assigned_identity.probe[0].principal_id
    error_message = "Data role must be granted to the probe identity"
  }
}
run "reject_unbounded_version_history" {
  command = plan
  variables { noncurrent_version_days = 0 }
  expect_failures = [var.noncurrent_version_days]
}

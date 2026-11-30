# Mock provider: no Azure API is called and no resource is created.
mock_provider "azurerm" {}
variables {
  ack_lab_only          = true
  subscription_id       = "00000000-0000-0000-0000-000000000000"
  storage_name          = "ar01lrreplaceunique"
  allowed_ipv4          = ["203.0.113.10"]
  uploader_principal_id = "11111111-2222-3333-4444-555555555555"
}
run "immutable_offsite_copy" {
  command = plan
  assert {
    condition     = azurerm_storage_account.offsite.shared_access_key_enabled == false && azurerm_storage_account.offsite.allow_nested_items_to_be_public == false
    error_message = "No shared key and no anonymous access"
  }
  assert {
    condition     = azurerm_storage_account.offsite.network_rules[0].default_action == "Deny"
    error_message = "Public endpoint must default to deny"
  }
  assert {
    condition     = azurerm_storage_container_immutability_policy.offsite.locked == false && azurerm_storage_container_immutability_policy.offsite.immutability_period_in_days == 1
    error_message = "Lab retention policy must be unlocked and short"
  }
}
run "reject_open_network" {
  command = plan
  variables { allowed_ipv4 = ["0.0.0.0/0"] }
  expect_failures = [var.allowed_ipv4]
}
run "reject_empty_network" {
  command = plan
  variables { allowed_ipv4 = [] }
  expect_failures = [var.allowed_ipv4]
}
run "reject_long_lab_retention" {
  command = plan
  variables { retention_days = 365 }
  expect_failures = [var.retention_days]
}

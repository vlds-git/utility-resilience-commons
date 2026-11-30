terraform {
  required_version = "= 1.13.5"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "= 4.44.0"
    }
  }
}

# 1.0.0: the storage account disables shared keys and public network
# access. The provider must therefore use Entra ID for any storage call and must
# not try to reach the blob/queue data plane from the Terraform runner.
provider "azurerm" {
  features {
    storage {
      data_plane_available = false
    }
  }
  subscription_id                 = var.subscription_id
  resource_provider_registrations = "none"
  storage_use_azuread             = true
}

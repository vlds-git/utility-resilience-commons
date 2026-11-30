terraform {
  required_version = "= 1.13.5"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "= 4.44.0"
    }
  }
}
# Same provider posture as AR-01 1.0.0: Entra ID only, no data plane
# calls from the Terraform runner.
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

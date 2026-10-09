terraform {
  required_version = ">= 1.7.0"
  required_providers {
    azurerm = {
      source  = "hashicorp/azurerm"
      version = "~> 3.116"
    }
  }

  # Remote state is recommended once you're past solo learning/experiments.
  # Uncomment and fill in after creating a storage account + container:
  #   az group create -n tfstate-rg -l southeastasia
  #   az storage account create -n <uniqueName> -g tfstate-rg -l southeastasia --sku Standard_LRS
  #   az storage container create -n tfstate --account-name <uniqueName>
  #
  # backend "azurerm" {
  #   resource_group_name  = "tfstate-rg"
  #   storage_account_name = "<uniqueName>"
  #   container_name       = "tfstate"
  #   key                  = "ph-tax-orchestrator.tfstate"
  # }
}

provider "azurerm" {
  features {}
}

module "ph_tax_azure" {
  source = "../../modules/azure"

  project_name        = var.project_name
  environment         = var.environment
  location            = var.location
  container_image     = var.container_image
  deploy_azure_openai = var.deploy_azure_openai
}

output "backend_fqdn" {
  value = module.ph_tax_azure.backend_fqdn
}

output "frontend_default_hostname" {
  value = module.ph_tax_azure.frontend_default_hostname
}

output "acr_login_server" {
  value = module.ph_tax_azure.acr_login_server
}

output "azure_openai_endpoint" {
  value = module.ph_tax_azure.azure_openai_endpoint
}

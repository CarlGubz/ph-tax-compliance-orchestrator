/*
  Azure infrastructure for the PH Tax Compliance Orchestrator.

  Provisions:
    - Resource Group
    - Log Analytics workspace (Container Apps requires one)
    - Azure Container Registry (ACR) to hold the backend image
    - Container Apps Environment + Container App (backend, with a
      system-assigned managed identity)
    - (optional) Azure OpenAI account + model deployment, with the
      Container App's managed identity granted the
      "Cognitive Services OpenAI User" role — so the backend can call
      Azure OpenAI with NO API key stored anywhere.
    - Static Web App for the frontend

  This module is intentionally readable end-to-end for someone learning
  Terraform: every resource is declared directly here rather than split
  into sub-modules, and comments explain *why*, not just *what*.
*/

locals {
  name_prefix = "${var.project_name}-${var.environment}"
  # Storage/ACR names must be globally unique and alphanumeric only.
  unique_suffix = substr(md5("${var.project_name}-${var.environment}-${var.location}"), 0, 6)
}

resource "azurerm_resource_group" "this" {
  name     = "rg-${local.name_prefix}"
  location = var.location
  tags     = var.tags
}

resource "azurerm_log_analytics_workspace" "this" {
  name                = "law-${local.name_prefix}"
  location            = azurerm_resource_group.this.location
  resource_group_name = azurerm_resource_group.this.name
  sku                 = "PerGB2018"
  retention_in_days    = 30
  tags                = var.tags
}

resource "azurerm_container_registry" "this" {
  name                = "acr${var.project_name}${var.environment}${local.unique_suffix}"
  resource_group_name = azurerm_resource_group.this.name
  location            = azurerm_resource_group.this.location
  sku                 = "Basic"
  admin_enabled       = true # simplest path for local `docker push`; disable + use RBAC for production
  tags                = var.tags
}

resource "azurerm_container_app_environment" "this" {
  name                       = "cae-${local.name_prefix}"
  location                   = azurerm_resource_group.this.location
  resource_group_name        = azurerm_resource_group.this.name
  log_analytics_workspace_id = azurerm_log_analytics_workspace.this.id
  tags                       = var.tags
}

resource "azurerm_container_app" "backend" {
  name                         = "ca-${local.name_prefix}-backend"
  container_app_environment_id = azurerm_container_app_environment.this.id
  resource_group_name          = azurerm_resource_group.this.name
  revision_mode                = "Single"
  tags                         = var.tags

  identity {
    type = "SystemAssigned"
  }

  registry {
    server               = azurerm_container_registry.this.login_server
    username              = azurerm_container_registry.this.admin_username
    password_secret_name  = "acr-password"
  }

  secret {
    name  = "acr-password"
    value = azurerm_container_registry.this.admin_password
  }

  template {
    min_replicas = var.min_replicas
    max_replicas = var.max_replicas

    container {
      name   = "backend"
      image  = var.container_image
      cpu    = 0.5
      memory = "1Gi"

      env {
        name  = "ENVIRONMENT"
        value = "azure"
      }
      env {
        name  = "MODEL_PROVIDER"
        value = var.deploy_azure_openai ? "azure_openai" : "local"
      }
      dynamic "env" {
        for_each = var.deploy_azure_openai ? [1] : []
        content {
          name  = "AZURE_OPENAI_ENDPOINT"
          value = azurerm_cognitive_account.openai[0].endpoint
        }
      }
      dynamic "env" {
        for_each = var.deploy_azure_openai ? [1] : []
        content {
          name  = "AZURE_OPENAI_DEPLOYMENT"
          value = azurerm_cognitive_deployment.openai_model[0].name
        }
      }
    }
  }

  ingress {
    external_enabled = true
    target_port       = 8000
    traffic_weight {
      percentage      = 100
      latest_revision = true
    }
  }
}

# ---------------------------------------------------------------------------
# Optional Azure OpenAI account + deployment, wired to the Container App via
# managed identity (no static key needed).
# ---------------------------------------------------------------------------
resource "azurerm_cognitive_account" "openai" {
  count               = var.deploy_azure_openai ? 1 : 0
  name                = "aoai-${local.name_prefix}"
  location            = var.location
  resource_group_name = azurerm_resource_group.this.name
  kind                = "OpenAI"
  sku_name            = "S0"
  custom_subdomain_name = "aoai-${local.name_prefix}-${local.unique_suffix}"
  tags                = var.tags
}

resource "azurerm_cognitive_deployment" "openai_model" {
  count                = var.deploy_azure_openai ? 1 : 0
  name                 = var.azure_openai_model_name
  cognitive_account_id = azurerm_cognitive_account.openai[0].id

  model {
    format  = "OpenAI"
    name    = var.azure_openai_model_name
    version = var.azure_openai_model_version
  }

  sku {
    name     = "Standard"
    capacity = 10
  }
}

resource "azurerm_role_assignment" "backend_to_openai" {
  count                = var.deploy_azure_openai ? 1 : 0
  scope                = azurerm_cognitive_account.openai[0].id
  role_definition_name = "Cognitive Services OpenAI User"
  principal_id         = azurerm_container_app.backend.identity[0].principal_id
}

# ---------------------------------------------------------------------------
# Frontend static site
# ---------------------------------------------------------------------------
resource "azurerm_static_web_app" "frontend" {
  name                = "stapp-${local.name_prefix}-frontend"
  resource_group_name = azurerm_resource_group.this.name
  location            = var.location
  sku_tier            = "Free"
  sku_size            = "Free"
  tags                = var.tags
}

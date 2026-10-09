output "resource_group_name" {
  value = azurerm_resource_group.this.name
}

output "acr_login_server" {
  value = azurerm_container_registry.this.login_server
}

output "backend_fqdn" {
  description = "Public HTTPS hostname of the backend Container App."
  value       = azurerm_container_app.backend.latest_revision_fqdn
}

output "backend_identity_principal_id" {
  value = azurerm_container_app.backend.identity[0].principal_id
}

output "azure_openai_endpoint" {
  value = var.deploy_azure_openai ? azurerm_cognitive_account.openai[0].endpoint : null
}

output "azure_openai_deployment_name" {
  value = var.deploy_azure_openai ? azurerm_cognitive_deployment.openai_model[0].name : null
}

output "frontend_default_hostname" {
  value = azurerm_static_web_app.frontend.default_host_name
}

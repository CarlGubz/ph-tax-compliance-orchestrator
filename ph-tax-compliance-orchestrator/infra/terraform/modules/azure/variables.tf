variable "project_name" {
  description = "Short name used to prefix all resources, e.g. 'phtax'."
  type        = string
  default     = "phtax"
}

variable "environment" {
  description = "Deployment environment label, e.g. 'dev', 'prod'."
  type        = string
  default     = "dev"
}

variable "location" {
  description = "Azure region, e.g. 'eastasia' (closest region to the Philippines with full service availability; use 'southeastasia' as an alternative)."
  type        = string
  default     = "southeastasia"
}

variable "container_image" {
  description = "Full image reference for the backend container (e.g. <acr>.azurecr.io/ph-tax-backend:latest). Leave default to deploy a placeholder image on first apply, then update after pushing your build."
  type        = string
  default     = "mcr.microsoft.com/azuredocs/containerapps-helloworld:latest"
}

variable "deploy_azure_openai" {
  description = "Whether to provision an Azure OpenAI account + gpt-4o-mini deployment in this module. Set to false if you already have one and just want to pass its details in via app settings."
  type        = bool
  default     = true
}

variable "azure_openai_model_name" {
  description = "Azure OpenAI model to deploy (must be available in the chosen region)."
  type        = string
  default     = "gpt-4o-mini"
}

variable "azure_openai_model_version" {
  type    = string
  default = "2024-07-18"
}

variable "min_replicas" {
  type    = number
  default = 1
}

variable "max_replicas" {
  type    = number
  default = 3
}

variable "tags" {
  description = "Common resource tags."
  type        = map(string)
  default = {
    project = "ph-tax-compliance-orchestrator"
  }
}

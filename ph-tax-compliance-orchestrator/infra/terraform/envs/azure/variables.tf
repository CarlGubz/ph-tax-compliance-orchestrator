variable "project_name" {
  type    = string
  default = "phtax"
}

variable "environment" {
  type    = string
  default = "dev"
}

variable "location" {
  type    = string
  default = "southeastasia"
}

variable "container_image" {
  type    = string
  default = "mcr.microsoft.com/azuredocs/containerapps-helloworld:latest"
}

variable "deploy_azure_openai" {
  type    = bool
  default = true
}

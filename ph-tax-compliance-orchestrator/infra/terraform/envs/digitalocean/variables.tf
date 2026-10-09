variable "project_name" {
  type    = string
  default = "phtax"
}

variable "environment" {
  type    = string
  default = "dev"
}

variable "region" {
  type    = string
  default = "sgp1"
}

variable "github_repo" {
  description = "e.g. 'yourname/ph-tax-compliance-orchestrator'"
  type        = string
}

variable "github_branch" {
  type    = string
  default = "main"
}

variable "openai_api_key" {
  type      = string
  default   = ""
  sensitive = true
}

variable "api_auth_key" {
  type      = string
  default   = ""
  sensitive = true
}

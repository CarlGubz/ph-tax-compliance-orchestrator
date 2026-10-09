variable "project_name" {
  type    = string
  default = "phtax"
}

variable "environment" {
  type    = string
  default = "dev"
}

variable "region" {
  description = "DigitalOcean region slug. sgp1 (Singapore) is closest to the Philippines."
  type        = string
  default     = "sgp1"
}

variable "github_repo" {
  description = "GitHub repo in 'owner/name' form that App Platform will build from."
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
  description = "Optional shared secret the frontend must send as X-API-Key."
  type        = string
  default     = ""
  sensitive   = true
}

variable "backend_instance_size_slug" {
  type    = string
  default = "apps-s-1vcpu-1gb"
}

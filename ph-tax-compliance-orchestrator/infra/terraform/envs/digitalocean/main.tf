terraform {
  required_version = ">= 1.7.0"
  required_providers {
    digitalocean = {
      source  = "digitalocean/digitalocean"
      version = "~> 2.42"
    }
  }

  # Remote state (DigitalOcean Spaces, S3-compatible):
  # backend "s3" {
  #   endpoint                    = "sgp1.digitaloceanspaces.com"
  #   region                      = "us-east-1" # required by the S3 backend, ignored by Spaces
  #   bucket                      = "<yourSpaceName>"
  #   key                         = "ph-tax-orchestrator.tfstate"
  #   skip_credentials_validation = true
  #   skip_metadata_api_check     = true
  #   skip_requesting_account_id  = true
  # }
}

variable "do_token" {
  description = "DigitalOcean API token. Prefer the DIGITALOCEAN_TOKEN env var over a tfvars file."
  type        = string
  sensitive   = true
}

provider "digitalocean" {
  token = var.do_token
}

module "ph_tax_do" {
  source = "../../modules/digitalocean"

  project_name   = var.project_name
  environment    = var.environment
  region         = var.region
  github_repo    = var.github_repo
  github_branch  = var.github_branch
  openai_api_key = var.openai_api_key
  api_auth_key   = var.api_auth_key
}

output "app_live_url" {
  value = module.ph_tax_do.app_live_url
}

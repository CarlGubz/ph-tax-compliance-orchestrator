/*
  DigitalOcean infrastructure for the PH Tax Compliance Orchestrator.

  DigitalOcean App Platform is a PaaS: Terraform describes the desired
  app spec (build source, routes, env vars) and DO handles the
  build/deploy/TLS/scaling itself — there is no VPC, load balancer, or
  container registry to manage directly, which makes it the fastest of
  the three clouds to stand this project up on, and a good "second"
  cloud to compare against Azure/AWS while learning Terraform.
*/

locals {
  name_prefix = "${var.project_name}-${var.environment}"
}

resource "digitalocean_app" "this" {
  spec {
    name   = local.name_prefix
    region = var.region

    service {
      name               = "backend"
      dockerfile_path    = "deploy/docker/Dockerfile.backend"
      source_dir         = "/"
      instance_count     = 1
      instance_size_slug = var.backend_instance_size_slug

      github {
        repo           = var.github_repo
        branch         = var.github_branch
        deploy_on_push = true
      }

      http_port = 8000

      routes {
        path = "/api"
      }

      env {
        key   = "ENVIRONMENT"
        value = "digitalocean"
        scope = "RUN_TIME"
      }
      env {
        key   = "MODEL_PROVIDER"
        value = "openai"
        scope = "RUN_TIME"
      }
      env {
        key   = "OPENAI_MODEL"
        value = "gpt-4o-mini"
        scope = "RUN_TIME"
      }
      env {
        key   = "OPENAI_API_KEY"
        value = var.openai_api_key
        type  = "SECRET"
        scope = "RUN_TIME"
      }
      env {
        key   = "API_AUTH_KEY"
        value = var.api_auth_key
        type  = "SECRET"
        scope = "RUN_TIME"
      }

      health_check {
        http_path = "/api/health"
      }
    }

    static_site {
      name        = "frontend"
      source_dir  = "frontend/public"

      github {
        repo           = var.github_repo
        branch         = var.github_branch
        deploy_on_push = true
      }

      routes {
        path = "/"
      }
    }
  }
}

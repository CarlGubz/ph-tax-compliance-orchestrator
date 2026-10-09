terraform {
  required_version = ">= 1.7.0"
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.60"
    }
  }

  # Remote state (recommended once past solo learning/experiments):
  #   aws s3 mb s3://<uniqueBucketName> --region ap-southeast-1
  #   aws dynamodb create-table --table-name tfstate-locks \
  #     --attribute-definitions AttributeName=LockID,AttributeType=S \
  #     --key-schema AttributeName=LockID,KeyType=HASH \
  #     --billing-mode PAY_PER_REQUEST --region ap-southeast-1
  #
  # backend "s3" {
  #   bucket         = "<uniqueBucketName>"
  #   key            = "ph-tax-orchestrator.tfstate"
  #   region         = "ap-southeast-1"
  #   dynamodb_table = "tfstate-locks"
  #   encrypt        = true
  # }
}

provider "aws" {
  region = var.aws_region
}

module "ph_tax_aws" {
  source = "../../modules/aws"

  project_name    = var.project_name
  environment     = var.environment
  aws_region      = var.aws_region
  container_image = var.container_image
  openai_api_key  = var.openai_api_key
}

output "alb_dns_name" {
  value = module.ph_tax_aws.alb_dns_name
}

output "ecr_repository_url" {
  value = module.ph_tax_aws.ecr_repository_url
}

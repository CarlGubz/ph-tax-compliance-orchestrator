variable "project_name" {
  type    = string
  default = "phtax"
}

variable "environment" {
  type    = string
  default = "dev"
}

variable "aws_region" {
  description = "AWS region. ap-southeast-1 (Singapore) is the closest region to the Philippines."
  type        = string
  default     = "ap-southeast-1"
}

variable "vpc_cidr" {
  type    = string
  default = "10.20.0.0/16"
}

variable "container_port" {
  type    = number
  default = 8000
}

variable "container_image" {
  description = "Image to run on first apply. A public placeholder is used by default; update the ECS service after you push your own image to the ECR repo this module creates."
  type        = string
  default     = "public.ecr.aws/docker/library/httpd:latest"
}

variable "desired_count" {
  type    = number
  default = 1
}

variable "cpu" {
  type    = string
  default = "512"
}

variable "memory" {
  type    = string
  default = "1024"
}

variable "openai_api_key" {
  description = "OpenAI API key, stored in Secrets Manager. Leave empty and set MODEL_PROVIDER=local to skip using OpenAI entirely."
  type        = string
  default     = ""
  sensitive   = true
}

variable "tags" {
  type = map(string)
  default = {
    project = "ph-tax-compliance-orchestrator"
  }
}

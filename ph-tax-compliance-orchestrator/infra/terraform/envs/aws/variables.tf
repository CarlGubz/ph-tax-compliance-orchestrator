variable "project_name" {
  type    = string
  default = "phtax"
}

variable "environment" {
  type    = string
  default = "dev"
}

variable "aws_region" {
  type    = string
  default = "ap-southeast-1"
}

variable "container_image" {
  type    = string
  default = "public.ecr.aws/docker/library/httpd:latest"
}

variable "openai_api_key" {
  type      = string
  default   = ""
  sensitive = true
}

output "alb_dns_name" {
  description = "Public URL for the backend (prefix with http://, suffix with /api)."
  value       = aws_lb.this.dns_name
}

output "ecr_repository_url" {
  value = aws_ecr_repository.backend.repository_url
}

output "ecs_cluster_name" {
  value = aws_ecs_cluster.this.name
}

output "ecs_service_name" {
  value = aws_ecs_service.backend.name
}

output "vpc_id" {
  value = aws_vpc.this.id
}

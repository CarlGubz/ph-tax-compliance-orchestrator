output "app_live_url" {
  value = digitalocean_app.this.live_url
}

output "app_id" {
  value = digitalocean_app.this.id
}

output "app_default_ingress" {
  value = digitalocean_app.this.default_ingress
}

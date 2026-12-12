output "application_url" {
  value = "http://127.0.0.1:${var.host_port}/"
}

output "container_id" {
  value = docker_container.app.id
}

output "network_name" {
  value = docker_network.app.name
}

output "volume_name" {
  value = docker_volume.data.name
}

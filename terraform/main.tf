terraform {
  required_version = ">= 1.6"
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.6"
    }
  }
}

provider "docker" {
  host = var.docker_host
}

resource "docker_image" "app" {
  name = "${var.resource_prefix}:2.0"
  build {
    context = abspath("${path.module}/..")
  }
}

resource "docker_network" "app" {
  name = "${var.resource_prefix}-network"
}

resource "docker_volume" "data" {
  name = "${var.resource_prefix}-data"
}

resource "docker_container" "app" {
  name  = var.resource_prefix
  image = docker_image.app.image_id

  networks_advanced {
    name = docker_network.app.name
  }

  mounts {
    target = "/data"
    source = docker_volume.data.name
    type   = "volume"
  }

  ports {
    internal = 8000
    external = var.host_port
    ip       = "127.0.0.1"
  }
}

variable "docker_host" {
  description = "Local Docker Engine endpoint."
  type        = string
  default     = "npipe:////./pipe/docker_engine"
}

variable "resource_prefix" {
  description = "Unique prefix reserved for this assignment's Terraform resources."
  type        = string
  default     = "studenthub-assignment-tf"
}

variable "host_port" {
  description = "Local port reserved for the Terraform deployment."
  type        = number
  default     = 8001
  validation {
    condition     = var.host_port >= 1024 && var.host_port <= 65535 && var.host_port != 8000 && floor(var.host_port) == var.host_port
    error_message = "Choose a whole-number port between 1024 and 65535 other than 8000."
  }
}

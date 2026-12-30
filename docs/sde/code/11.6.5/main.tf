terraform {
  required_version = "~> 1.15.0"
}

variable "worker_slots" {
  type    = number
  default = 2
}

resource "terraform_data" "freight" {
  input = {
    pool         = "freight"
    worker_slots = var.worker_slots
  }
}

output "deployment_input" {
  value = terraform_data.freight.output
}

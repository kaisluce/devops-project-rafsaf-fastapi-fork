variable "cluster_name" {
  description = "Name of the kind cluster"
  type        = string
  default     = "tf-dev"
}

variable "environment" {
  description = "Environment name, also used as the namespace name"
  type        = string
  default     = "dev"
}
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

variable "owner" {
  description = "Owner label of the environment"
  type        = string
  default     = "kaisluce"
}

variable "expires" {
  description = "Date after which the environment can be deleted (YYYY-MM-DD)"
  type        = string
  default     = "2026-12-31"
}
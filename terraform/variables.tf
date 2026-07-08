variable "aws_region" {
  description = "AWS region for all resources."
  type        = string
  default     = "us-east-1"
}

variable "environment" {
  description = "Deployment environment (dev, prod)."
  type        = string
  default     = "dev"
}

variable "name_prefix" {
  description = "Prefix applied to resource names."
  type        = string
  default     = "finops-analytics"
}

variable "cur_time_unit" {
  description = "Granularity of the Cost and Usage Report."
  type        = string
  default     = "DAILY"
}

variable "db_instance_class" {
  description = "RDS instance class for the analytics store."
  type        = string
  default     = "db.t3.medium"
}

variable "db_allocated_storage" {
  description = "Allocated storage (GiB) for the analytics database."
  type        = number
  default     = 50
}

variable "db_username" {
  description = "Master username for the analytics database."
  type        = string
  default     = "finops"
}

variable "db_password" {
  description = "Master password for the analytics database (inject via secret)."
  type        = string
  sensitive   = true
}

variable "tags" {
  description = "Additional tags applied to all resources."
  type        = map(string)
  default     = {}
}

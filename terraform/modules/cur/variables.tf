variable "name_prefix" {
  description = "Prefix for CUR resource names."
  type        = string
}

variable "time_unit" {
  description = "CUR granularity (HOURLY, DAILY, MONTHLY)."
  type        = string
  default     = "DAILY"
}

variable "region" {
  description = "Region for the CUR S3 bucket."
  type        = string
  default     = "us-east-1"
}

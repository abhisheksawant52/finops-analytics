provider "aws" {
  region = var.aws_region

  default_tags {
    tags = {
      Project     = "finops-analytics"
      Environment = var.environment
      ManagedBy   = "terraform"
    }
  }
}

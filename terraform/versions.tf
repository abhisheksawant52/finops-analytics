terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
  }

  # Remote state backend. Configure per environment and uncomment.
  # backend "s3" {
  #   bucket         = "finops-analytics-tfstate"
  #   key            = "finops-analytics/terraform.tfstate"
  #   region         = "us-east-1"
  #   dynamodb_table = "finops-analytics-tflock"
  #   encrypt        = true
  # }
}

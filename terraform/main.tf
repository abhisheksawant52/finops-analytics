locals {
  name = "${var.name_prefix}-${var.environment}"
}

# --- CUR ingestion (S3 + Cost and Usage Report + Glue/Athena) --------------
module "cur" {
  source = "./modules/cur"

  name_prefix = local.name
  time_unit   = var.cur_time_unit
}

# --- Analytics warehouse (RDS PostgreSQL) ----------------------------------
module "warehouse" {
  source = "./modules/warehouse"

  name_prefix       = local.name
  instance_class    = var.db_instance_class
  allocated_storage = var.db_allocated_storage
  db_username       = var.db_username
  db_password       = var.db_password
}

# --- Athena workgroup for querying CUR in place ----------------------------
resource "aws_athena_workgroup" "finops" {
  name = "${local.name}-athena"

  configuration {
    enforce_workgroup_configuration    = true
    publish_cloudwatch_metrics_enabled = true

    result_configuration {
      output_location = "s3://${module.cur.athena_results_bucket}/query-results/"
    }
  }
}

# --- Observability ----------------------------------------------------------
resource "aws_cloudwatch_log_group" "ingestion" {
  name              = "/finops-analytics/${var.environment}/ingestion"
  retention_in_days = 30
  tags              = var.tags
}

resource "aws_cloudwatch_metric_alarm" "daily_spend_spike" {
  alarm_name          = "${local.name}-daily-spend-spike"
  comparison_operator = "GreaterThanThreshold"
  evaluation_periods  = 1
  metric_name         = "EstimatedCharges"
  namespace           = "AWS/Billing"
  period              = 21600
  statistic           = "Maximum"
  threshold           = 10000
  alarm_description   = "Alerts when estimated AWS charges exceed the budget threshold."
  treat_missing_data  = "notBreaching"

  dimensions = {
    Currency = "USD"
  }
}

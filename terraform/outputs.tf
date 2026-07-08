output "cur_report_bucket" {
  description = "S3 bucket receiving AWS Cost and Usage Reports."
  value       = module.cur.report_bucket
}

output "glue_database" {
  description = "Glue catalog database holding the CUR table."
  value       = module.cur.glue_database
}

output "athena_workgroup" {
  description = "Athena workgroup for ad-hoc CUR queries."
  value       = aws_athena_workgroup.finops.name
}

output "warehouse_endpoint" {
  description = "Connection endpoint for the analytics database."
  value       = module.warehouse.endpoint
}

output "ingestion_log_group" {
  description = "CloudWatch log group for the ingestion pipeline."
  value       = aws_cloudwatch_log_group.ingestion.name
}

output "report_bucket" {
  description = "S3 bucket holding CUR exports."
  value       = aws_s3_bucket.reports.id
}

output "athena_results_bucket" {
  description = "S3 bucket for Athena query results."
  value       = aws_s3_bucket.athena_results.id
}

output "glue_database" {
  description = "Glue catalog database name."
  value       = aws_glue_catalog_database.finops.name
}

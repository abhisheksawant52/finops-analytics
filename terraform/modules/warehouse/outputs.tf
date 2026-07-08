output "endpoint" {
  description = "Connection endpoint for the analytics database."
  value       = aws_db_instance.analytics.endpoint
}

output "db_name" {
  description = "Database name."
  value       = aws_db_instance.analytics.db_name
}

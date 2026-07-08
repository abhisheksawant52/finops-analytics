aws_region           = "us-east-1"
environment          = "prod"
name_prefix          = "finops-analytics"
cur_time_unit        = "DAILY"
db_instance_class    = "db.r6g.large"
db_allocated_storage = 200
db_username          = "finops"
# db_password provided via TF_VAR_db_password

tags = {
  Owner = "platform-team"
}

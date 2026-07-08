aws_region           = "us-east-1"
environment          = "dev"
name_prefix          = "finops-analytics"
cur_time_unit        = "DAILY"
db_instance_class    = "db.t3.medium"
db_allocated_storage = 50
db_username          = "finops"
# db_password provided via TF_VAR_db_password

tags = {
  Owner = "platform-team"
}

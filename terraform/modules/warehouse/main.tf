resource "aws_db_subnet_group" "this" {
  count      = length(var.subnet_ids) > 0 ? 1 : 0
  name       = "${var.name_prefix}-warehouse"
  subnet_ids = var.subnet_ids
}

resource "aws_db_instance" "analytics" {
  identifier        = "${var.name_prefix}-warehouse"
  engine            = "postgres"
  engine_version    = var.engine_version
  instance_class    = var.instance_class
  allocated_storage = var.allocated_storage
  storage_type      = "gp3"
  storage_encrypted = true

  db_name  = "finops"
  username = var.db_username
  password = var.db_password
  port     = 5432

  db_subnet_group_name = length(var.subnet_ids) > 0 ? aws_db_subnet_group.this[0].name : null
  multi_az             = var.multi_az
  publicly_accessible  = false
  skip_final_snapshot  = true

  backup_retention_period = var.backup_retention_period
  deletion_protection     = var.deletion_protection
}

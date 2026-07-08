data "aws_caller_identity" "current" {}

# S3 bucket that AWS delivers Cost and Usage Reports into.
resource "aws_s3_bucket" "reports" {
  bucket = "${var.name_prefix}-cur-reports"
}

resource "aws_s3_bucket" "athena_results" {
  bucket = "${var.name_prefix}-athena-results"
}

resource "aws_s3_bucket_public_access_block" "reports" {
  bucket                  = aws_s3_bucket.reports.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_server_side_encryption_configuration" "reports" {
  bucket = aws_s3_bucket.reports.id

  rule {
    apply_server_side_encryption_by_default {
      sse_algorithm = "AES256"
    }
  }
}

# Policy allowing the AWS billing service to write CUR objects.
data "aws_iam_policy_document" "cur_delivery" {
  statement {
    sid    = "AllowCURDelivery"
    effect = "Allow"

    principals {
      type        = "Service"
      identifiers = ["billingreports.amazonaws.com"]
    }

    actions   = ["s3:GetBucketAcl", "s3:GetBucketPolicy", "s3:PutObject"]
    resources = [aws_s3_bucket.reports.arn, "${aws_s3_bucket.reports.arn}/*"]

    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [data.aws_caller_identity.current.account_id]
    }
  }
}

resource "aws_s3_bucket_policy" "reports" {
  bucket = aws_s3_bucket.reports.id
  policy = data.aws_iam_policy_document.cur_delivery.json
}

resource "aws_cur_report_definition" "this" {
  report_name                = "${var.name_prefix}-cur"
  time_unit                  = var.time_unit
  format                     = "Parquet"
  compression                = "Parquet"
  additional_schema_elements = ["RESOURCES"]
  s3_bucket                  = aws_s3_bucket.reports.id
  s3_region                  = var.region
  s3_prefix                  = "cur"
  additional_artifacts       = ["ATHENA"]
  report_versioning          = "OVERWRITE_REPORT"
}

# Glue catalog so the CUR parquet is queryable via Athena.
resource "aws_glue_catalog_database" "finops" {
  name = replace("${var.name_prefix}_cur", "-", "_")
}

resource "aws_glue_catalog_table" "cur" {
  name          = "cost_and_usage"
  database_name = aws_glue_catalog_database.finops.name
  table_type    = "EXTERNAL_TABLE"

  parameters = {
    classification = "parquet"
  }

  storage_descriptor {
    location      = "s3://${aws_s3_bucket.reports.id}/cur/"
    input_format  = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetInputFormat"
    output_format = "org.apache.hadoop.hive.ql.io.parquet.MapredParquetOutputFormat"

    ser_de_info {
      serialization_library = "org.apache.hadoop.hive.ql.io.parquet.serde.ParquetHiveSerDe"
    }

    columns {
      name = "line_item_usage_start_date"
      type = "timestamp"
    }
    columns {
      name = "line_item_unblended_cost"
      type = "double"
    }
    columns {
      name = "product_product_name"
      type = "string"
    }
  }
}

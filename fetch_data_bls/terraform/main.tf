terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.0"
    }
    archive = {
      source  = "hashicorp/archive"
      version = "~> 2.0"
    }
  }
}

provider "aws" {
  region = var.aws_region
}

# ---------------------------------------------------------------------------
# 1. REMOVED THE DATA SOURCE BLOCK TO BYPASS LOOKUP ERRORS Completely
# ---------------------------------------------------------------------------

# 2. SQS Queue
resource "aws_sqs_queue" "s3_event_queue" {
  name                      = "rearc-s3-json-landing-queue"
  receive_wait_time_seconds = 10
}

# SQS Queue Policy to allow S3 notifications
resource "aws_sqs_queue_policy" "s3_sqs_policy" {
  queue_url = aws_sqs_queue.s3_event_queue.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect    = "Allow"
        Principal = { Service = "s3.amazonaws.com" }
        Action    = "sqs:SendMessage"
        Resource  = aws_sqs_queue.s3_event_queue.arn
        Condition = {
          # Hardcoded the expected bucket ARN format to avoid data lookup dependencies
          ArnEquals = { "aws:SourceArn" = "arn:aws:s3:::${var.bucket_name}" }
        }
      }
    ]
  })
}

# 3. S3 Bucket Notification linked to the existing bucket name string
resource "aws_s3_bucket_notification" "bucket_notification" {
  bucket = var.bucket_name # Directly uses the string variable from variables.tf

  queue {
    queue_arn     = aws_sqs_queue.s3_event_queue.arn
    events        = ["s3:ObjectCreated:*"]
    filter_prefix = "raw/datausa/"
    filter_suffix = ".json"
  }

  depends_on = [aws_sqs_queue_policy.s3_sqs_policy]
}

# 4. IAM Execution Role for Lambdas
resource "aws_iam_role" "lambda_execution_role" {
  name = "rearc_quest_lambda_execution_role"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Action    = "sts:AssumeRole"
      Effect    = "Allow"
      Principal = { Service = "lambda.amazonaws.com" }
    }]
  })
}

resource "aws_iam_role_policy" "lambda_permissions" {
  name = "rearc_quest_lambda_permissions"
  role = aws_iam_role.lambda_execution_role.id

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect   = "Allow"
        Action   = ["s3:PutObject", "s3:GetObject", "s3:ListBucket"]
        # Constructed the resource ARNs manually via string interpolation
        Resource = [
          "arn:aws:s3:::${var.bucket_name}",
          "arn:aws:s3:::${var.bucket_name}/*"
        ]
      },
      {
        Effect   = "Allow"
        Action   = ["sqs:ReceiveMessage", "sqs:DeleteMessage", "sqs:GetQueueAttributes"]
        Resource = [aws_sqs_queue.s3_event_queue.arn]
      },
      {
        Effect   = "Allow"
        Action   = ["logs:CreateLogGroup", "logs:CreateLogStream", "logs:PutLogEvents"]
        Resource = "arn:aws:logs:*:*:*"
      }
    ]
  })
}

# 5. Archive the 'src' directory
data "archive_file" "lambda_zip" {
  type        = "zip"
  source_dir  = "${path.module}/../src"
  output_path = "${path.module}/lambda_package.zip"
}

# 6. Ingestion Lambda
resource "aws_lambda_function" "ingest_lambda" {
  filename         = data.archive_file.lambda_zip.output_path
  source_code_hash = data.archive_file.lambda_zip.output_base64sha256
  function_name    = "rearc-quest-data-ingestor"
  role             = aws_iam_role.lambda_execution_role.arn
  handler          = "lambda_function.lambda_handler"
  runtime          = "python3.11"
  timeout          = 180

  environment {
    variables = {
      BUCKET_NAME = var.bucket_name # Directly uses the string variable
    }
  }
}
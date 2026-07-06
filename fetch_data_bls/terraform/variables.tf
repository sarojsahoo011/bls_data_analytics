variable "aws_region" {
  type    = string
  default = "us-east-2"
}

variable "bucket_name" {
  type    = string
  default = "saroj-s3-input-files" # Change to a globally unique name
}
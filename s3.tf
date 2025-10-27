resource "aws_s3_bucket" "my-tf-lavan-upload" {
  bucket = "lavan-upload"

  tags = {
    Name        = "Files uploaded from project Terraform"
    Environment = "Dev"
  }
}

resource "aws_s3_object" "templates_used" {
  bucket = aws_s3_bucket.my-tf-lavan-upload.bucket
  for_each = fileset("../Terraform/templates", "**")
  key    = "templates/${each.key}"
  source = "../Terraform/templates/${each.key}"
}
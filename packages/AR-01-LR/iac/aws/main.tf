# AR-01-LR offsite copy: one immutable, encrypted, versioned bucket that the
# on-premises backup job writes to through a role without delete rights.
# Not in the P1 bootstrap path (LR-ADR-06).
resource "aws_s3_bucket" "offsite" {
  bucket              = var.bucket_name
  object_lock_enabled = true
  force_destroy       = false
}
resource "aws_s3_bucket_public_access_block" "offsite" {
  bucket                  = aws_s3_bucket.offsite.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
resource "aws_s3_bucket_ownership_controls" "offsite" {
  bucket = aws_s3_bucket.offsite.id
  rule { object_ownership = "BucketOwnerEnforced" }
}
resource "aws_s3_bucket_versioning" "offsite" {
  bucket = aws_s3_bucket.offsite.id
  versioning_configuration { status = "Enabled" }
}
resource "aws_s3_bucket_server_side_encryption_configuration" "offsite" {
  bucket = aws_s3_bucket.offsite.id
  rule {
    apply_server_side_encryption_by_default { sse_algorithm = "AES256" }
  }
}
resource "aws_s3_bucket_object_lock_configuration" "offsite" {
  bucket = aws_s3_bucket.offsite.id
  rule {
    default_retention {
      mode = var.lock_mode
      days = var.retention_days
    }
  }
  depends_on = [aws_s3_bucket_versioning.offsite]
}
resource "aws_s3_bucket_lifecycle_configuration" "offsite" {
  bucket = aws_s3_bucket.offsite.id
  rule {
    id     = "expire-noncurrent-after-retention"
    status = "Enabled"
    filter {}
    noncurrent_version_expiration {
      noncurrent_days = var.retention_days + 7
    }
    abort_incomplete_multipart_upload {
      days_after_initiation = 1
    }
  }
}
resource "aws_iam_role" "uploader" {
  name = "${var.name}-offsite-uploader"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect    = "Allow"
      Principal = { AWS = var.uploader_principal_arn }
      Action    = "sts:AssumeRole"
    }]
  })
}
# Write and verify; no delete, no retention change, no bypass.
resource "aws_iam_role_policy" "uploader" {
  name = "offsite-write-verify"
  role = aws_iam_role.uploader.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Sid      = "WriteAndVerifyObjects"
        Effect   = "Allow"
        Action   = ["s3:PutObject", "s3:GetObject", "s3:GetObjectVersion"]
        Resource = ["${aws_s3_bucket.offsite.arn}/*"]
      },
      {
        Sid      = "ListForVerification"
        Effect   = "Allow"
        Action   = ["s3:ListBucket", "s3:ListBucketVersions"]
        Resource = [aws_s3_bucket.offsite.arn]
      },
    ]
  })
}
resource "aws_s3_bucket_policy" "offsite" {
  bucket = aws_s3_bucket.offsite.id
  policy = jsonencode({
    Version   = "2012-10-17"
    Statement = local.offsite_statements
  })
  depends_on = [aws_s3_bucket_public_access_block.offsite]
}
locals {
  offsite_statements = [
    {
      Sid       = "DenyInsecureTransport"
      Effect    = "Deny"
      Principal = "*"
      Action    = "s3:*"
      Resource  = [aws_s3_bucket.offsite.arn, "${aws_s3_bucket.offsite.arn}/*"]
      Condition = { Bool = { "aws:SecureTransport" = "false" } }
    },
    {
      Sid       = "DenyDestructiveActionsToUploader"
      Effect    = "Deny"
      Principal = { AWS = aws_iam_role.uploader.arn }
      Resource  = [aws_s3_bucket.offsite.arn, "${aws_s3_bucket.offsite.arn}/*"]
      Action = [
        "s3:DeleteObject",
        "s3:DeleteObjectVersion",
        "s3:BypassGovernanceRetention",
        "s3:PutObjectRetention",
        "s3:PutObjectLegalHold",
        "s3:PutBucketObjectLockConfiguration",
        "s3:PutBucketPolicy",
      ]
    },
  ]
}

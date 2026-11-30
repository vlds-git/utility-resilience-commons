output "offsite_bucket" { value = aws_s3_bucket.offsite.id }
output "uploader_role_arn" { value = aws_iam_role.uploader.arn }
output "scope" { value = "LAB ONLY: offsite immutable copy for synthetic data; not in the P1 bootstrap path" }

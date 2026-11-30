# Mock provider: no AWS API is called and no resource is created.
mock_provider "aws" {}
variables {
  ack_lab_only           = true
  account_id             = "000000000000"
  bucket_name            = "ar01lr-replace-unique"
  uploader_principal_arn = "arn:aws:iam::000000000000:role/backup-uploader"
}
run "immutable_offsite_copy" {
  command = plan
  assert {
    condition     = aws_s3_bucket.offsite.object_lock_enabled && aws_s3_bucket.offsite.force_destroy == false
    error_message = "Object Lock required and no forced deletion"
  }
  assert {
    condition     = aws_s3_bucket_object_lock_configuration.offsite.rule[0].default_retention[0].mode == "GOVERNANCE"
    error_message = "Lab uses GOVERNANCE mode only"
  }
  assert {
    condition     = aws_s3_bucket_public_access_block.offsite.block_public_policy && aws_s3_bucket_public_access_block.offsite.restrict_public_buckets
    error_message = "No public access"
  }
  assert {
    condition     = aws_s3_bucket_versioning.offsite.versioning_configuration[0].status == "Enabled"
    error_message = "Versioning is required by Object Lock"
  }
}
run "uploader_cannot_destroy" {
  command = apply
  assert {
    condition     = !strcontains(aws_iam_role_policy.uploader.policy, "Delete") && !strcontains(aws_iam_role_policy.uploader.policy, "Bypass")
    error_message = "Uploader must not delete or bypass retention"
  }
  assert {
    condition     = strcontains(aws_s3_bucket_policy.offsite.policy, "s3:BypassGovernanceRetention")
    error_message = "Bucket policy must explicitly deny bypass to the uploader"
  }
}
run "reject_compliance_mode" {
  command = plan
  variables { lock_mode = "COMPLIANCE" }
  expect_failures = [var.lock_mode]
}
run "reject_long_lab_retention" {
  command = plan
  variables { retention_days = 365 }
  expect_failures = [var.retention_days]
}
run "reject_unacknowledged_lab" {
  command = plan
  variables { ack_lab_only = false }
  expect_failures = [var.ack_lab_only]
}

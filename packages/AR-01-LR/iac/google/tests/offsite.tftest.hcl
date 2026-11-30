# Mock provider: no Google API is called and no resource is created.
mock_provider "google" {}
variables {
  ack_lab_only    = true
  project_id      = "replace-with-lab-project"
  bucket_name     = "ar01lr-replace-unique"
  uploader_member = "serviceAccount:backup@replace-with-lab-project.iam.gserviceaccount.com"
}
run "immutable_offsite_copy" {
  command = plan
  assert {
    condition     = google_storage_bucket.offsite.public_access_prevention == "enforced" && google_storage_bucket.offsite.uniform_bucket_level_access
    error_message = "No public access"
  }
  assert {
    condition     = google_storage_bucket.offsite.retention_policy[0].is_locked == false
    error_message = "Lab retention policy must stay unlocked"
  }
  assert {
    condition     = google_storage_bucket_iam_member.uploader_create.role == "roles/storage.objectCreator"
    error_message = "Uploader creates objects only (no delete/overwrite)"
  }
}
run "reject_invalid_member" {
  command = plan
  variables { uploader_member = "backup@example.org" }
  expect_failures = [var.uploader_member]
}
run "reject_long_lab_retention" {
  command = plan
  variables { retention_days = 365 }
  expect_failures = [var.retention_days]
}

# AR-01-LR offsite copy on Google Cloud: bucket retention policy (unlocked in
# the lab). Versioning is not enabled: the retention policy itself prevents
# deletion and replacement of objects until they age out (S19).
# Not in the P1 bootstrap path (LR-ADR-06).
resource "google_storage_bucket" "offsite" {
  name                        = var.bucket_name
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false
  versioning { enabled = false }
  retention_policy {
    retention_period = var.retention_days * 86400
    is_locked        = false
  }
  labels = { package = "ar-01-lr", environment = "lab" }
}
# Create objects (no delete/overwrite) and read them back for verification.
resource "google_storage_bucket_iam_member" "uploader_create" {
  bucket = google_storage_bucket.offsite.name
  role   = "roles/storage.objectCreator"
  member = var.uploader_member
}
resource "google_storage_bucket_iam_member" "uploader_read" {
  bucket = google_storage_bucket.offsite.name
  role   = "roles/storage.objectViewer"
  member = var.uploader_member
}

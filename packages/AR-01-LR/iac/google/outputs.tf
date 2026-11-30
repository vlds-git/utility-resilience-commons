output "offsite_bucket" { value = google_storage_bucket.offsite.name }
output "scope" { value = "LAB ONLY: offsite immutable copy for synthetic data; not in the P1 bootstrap path" }

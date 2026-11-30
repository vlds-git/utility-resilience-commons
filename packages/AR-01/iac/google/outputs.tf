output "network_id" { value = google_compute_network.lab.id }
output "private_zone" { value = google_dns_managed_zone.lab.dns_name }
output "empty_vault" { value = google_storage_bucket.vault.name }
output "scope" { value = "LAB ONLY: synthetic probe at most; no production restore, no OT isolation" }

output "probe_enabled" { value = var.deploy_probe }
output "probe_instance" { value = var.deploy_probe ? google_compute_instance.probe[0].name : null }
output "collect_command" {
  description = "Read-only control-plane command used by scripts/lab.sh collect."
  value       = var.deploy_probe ? "gcloud compute instances get-serial-port-output ${google_compute_instance.probe[0].name} --zone ${google_compute_instance.probe[0].zone} --project ${var.project_id} --port 1" : null
}

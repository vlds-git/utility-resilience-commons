# Mock provider: no Google API is called and no resource is created.
mock_provider "google" {}
variables {
  name         = "ar01lab"
  ack_lab_only = true
  storage_name = "ar01replaceunique"
  project_id   = "replace-with-lab-project"
}
run "closed_foundation" {
  command = plan
  assert {
    condition     = google_compute_network.lab.delete_default_routes_on_create && !google_compute_network.lab.auto_create_subnetworks
    error_message = "No automatic network or default routes"
  }
  assert {
    condition     = google_compute_firewall.deny_egress.direction == "EGRESS" && length(google_compute_firewall.deny_egress.deny) == 1
    error_message = "Egress deny required"
  }
  assert {
    condition     = google_dns_managed_zone.lab.visibility == "private"
    error_message = "DNS must be private"
  }
  assert {
    condition     = google_storage_bucket.vault.public_access_prevention == "enforced" && google_storage_bucket.vault.uniform_bucket_level_access
    error_message = "No public bucket access"
  }
  assert {
    condition     = google_storage_bucket.vault.versioning[0].enabled
    error_message = "Versioning required"
  }
  assert {
    condition     = google_compute_subnetwork.recovery.private_ip_google_access == false && length(keys(google_compute_route.private_googleapis)) == 0
    error_message = "No Google API path unless deploy_probe=true"
  }
  assert {
    condition     = alltrue([for a in google_storage_bucket.vault.lifecycle_rule[0].action : a.type == "Delete"])
    error_message = "Noncurrent versions must expire"
  }
}
run "reject_unacknowledged_lab" {
  command = plan
  variables { ack_lab_only = false }
  expect_failures = [var.ack_lab_only]
}
run "reject_invalid_name" {
  command = plan
  variables { name = "bad name" }
  expect_failures = [var.name]
}
run "reject_invalid_zone_suffix" {
  command = plan
  variables { probe_zone_suffix = "us-central1-a" }
  expect_failures = [var.probe_zone_suffix]
}
run "probe_plan_is_private" {
  command = plan
  variables { deploy_probe = true }
  assert {
    condition     = length(google_compute_instance.probe[0].network_interface[0].access_config) == 0
    error_message = "Probe must not have an external IP"
  }
  assert {
    condition     = google_compute_instance.probe[0].network_interface[0].network_ip == "10.77.10.10"
    error_message = "Probe must own the published address"
  }
  assert {
    condition     = toset([for r in google_compute_route.private_googleapis : r.dest_range]) == toset(["199.36.153.8/30", "34.126.0.0/18"])
    error_message = "Only the Private Google Access ranges may be routed"
  }
  assert {
    condition     = google_compute_firewall.allow_egress_pga[0].priority < google_compute_firewall.deny_egress.priority && length(google_compute_firewall.allow_egress_pga[0].destination_ranges) == 2 && contains(google_compute_firewall.allow_egress_pga[0].destination_ranges, "199.36.153.8/30")
    error_message = "Egress allow limited to the PGA range and evaluated before deny"
  }
  assert {
    condition     = google_compute_instance.probe[0].shielded_instance_config[0].enable_secure_boot
    error_message = "Shielded VM secure boot required"
  }
}
run "probe_apply_with_mocks" {
  command = apply
  variables { deploy_probe = true }
  assert {
    condition     = output.collect_command != null
    error_message = "Collect command must be produced when the probe exists"
  }
}
run "reject_unbounded_version_history" {
  command = plan
  variables { noncurrent_version_days = 0 }
  expect_failures = [var.noncurrent_version_days]
}

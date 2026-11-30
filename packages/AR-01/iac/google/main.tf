locals {
  probe    = var.deploy_probe
  probe_ip = "10.77.10.10"
  # Ranges listed by Google for Private Google Access with private.googleapis.com
  # (custom routing). Consulted 2026-11-11; see references S16. Re-check before apply.
  pga_ranges = ["199.36.153.8/30", "34.126.0.0/18"]
}

resource "google_compute_network" "lab" {
  name                            = var.name
  auto_create_subnetworks         = false
  delete_default_routes_on_create = true
  routing_mode                    = "REGIONAL"
}
resource "google_compute_subnetwork" "recovery" {
  name                     = "${var.name}-recovery"
  network                  = google_compute_network.lab.id
  region                   = var.region
  ip_cidr_range            = "10.77.10.0/24"
  private_ip_google_access = local.probe
  stack_type               = "IPV4_ONLY"
  dynamic "log_config" {
    for_each = var.enable_flow_logs ? [1] : []
    content {
      aggregation_interval = "INTERVAL_5_MIN"
      flow_sampling        = 0.5
      metadata             = "INCLUDE_ALL_METADATA"
    }
  }
}
resource "google_compute_firewall" "deny_ingress" {
  name          = "${var.name}-deny-ingress"
  network       = google_compute_network.lab.name
  direction     = "INGRESS"
  priority      = 100
  source_ranges = ["0.0.0.0/0"]
  deny { protocol = "all" }
  log_config { metadata = "INCLUDE_ALL_METADATA" }
}
resource "google_compute_firewall" "deny_egress" {
  name               = "${var.name}-deny-egress"
  network            = google_compute_network.lab.name
  direction          = "EGRESS"
  priority           = 100
  destination_ranges = ["0.0.0.0/0"]
  deny { protocol = "all" }
  log_config { metadata = "INCLUDE_ALL_METADATA" }
}
resource "google_dns_managed_zone" "lab" {
  name       = "${var.name}-dns"
  dns_name   = "ar01.test."
  visibility = "private"
  private_visibility_config {
    networks { network_url = google_compute_network.lab.id }
  }
}
# 1.0.0 placeholder kept. With deploy_probe=true the probe instance owns it.
resource "google_dns_record_set" "placeholder" {
  name         = "recovery.ar01.test."
  type         = "A"
  ttl          = 60
  managed_zone = google_dns_managed_zone.lab.name
  rrdatas      = [local.probe_ip]
}
resource "google_storage_bucket" "vault" {
  name                        = var.storage_name
  location                    = var.region
  uniform_bucket_level_access = true
  public_access_prevention    = "enforced"
  force_destroy               = false
  versioning { enabled = true }
  # 1.0.0: remove noncurrent versions after a bounded period.
  lifecycle_rule {
    condition {
      days_since_noncurrent_time = var.noncurrent_version_days
      with_state                 = "ARCHIVED"
    }
    action {
      type = "Delete"
    }
  }
  labels = { package = "ar-01", environment = "lab" }
}

# ------------------------------------------------------------------ 1.0.0 probe
# Private Google Access with default routes removed: routes only to the PGA
# ranges, a DNS override of googleapis.com, and an egress allow limited to those
# ranges on TCP 443 for the probe service account.
resource "google_compute_route" "private_googleapis" {
  for_each         = local.probe ? toset(local.pga_ranges) : toset([])
  name             = "${var.name}-pga-${replace(replace(each.value, ".", "-"), "/", "-")}"
  network          = google_compute_network.lab.name
  dest_range       = each.value
  next_hop_gateway = "default-internet-gateway"
  priority         = 1000
}
resource "google_dns_managed_zone" "googleapis" {
  count      = local.probe ? 1 : 0
  name       = "${var.name}-googleapis"
  dns_name   = "googleapis.com."
  visibility = "private"
  private_visibility_config {
    networks { network_url = google_compute_network.lab.id }
  }
}
resource "google_dns_record_set" "googleapis_a" {
  count        = local.probe ? 1 : 0
  name         = "private.googleapis.com."
  type         = "A"
  ttl          = 300
  managed_zone = google_dns_managed_zone.googleapis[0].name
  rrdatas      = ["199.36.153.8", "199.36.153.9", "199.36.153.10", "199.36.153.11"]
}
resource "google_dns_record_set" "googleapis_cname" {
  count        = local.probe ? 1 : 0
  name         = "*.googleapis.com."
  type         = "CNAME"
  ttl          = 300
  managed_zone = google_dns_managed_zone.googleapis[0].name
  rrdatas      = ["private.googleapis.com."]
}
resource "google_service_account" "probe" {
  count        = local.probe ? 1 : 0
  account_id   = "${var.name}-probe"
  display_name = "AR-01 synthetic probe (lab only)"
}
resource "google_compute_firewall" "allow_egress_pga" {
  count                   = local.probe ? 1 : 0
  name                    = "${var.name}-allow-pga"
  network                 = google_compute_network.lab.name
  direction               = "EGRESS"
  priority                = 90
  destination_ranges      = local.pga_ranges
  target_service_accounts = [google_service_account.probe[0].email]
  allow {
    protocol = "tcp"
    ports    = ["443"]
  }
  log_config { metadata = "INCLUDE_ALL_METADATA" }
}
# Bucket-level grant (dedicated lab bucket). Object-prefix IAM conditions were
# not added to keep the example readable; see ADR-09 consequences.
resource "google_storage_bucket_iam_member" "probe" {
  count  = local.probe ? 1 : 0
  bucket = google_storage_bucket.vault.name
  role   = "roles/storage.objectUser"
  member = "serviceAccount:${google_service_account.probe[0].email}"
}
resource "google_compute_instance" "probe" {
  count        = local.probe ? 1 : 0
  name         = "${var.name}-probe"
  machine_type = var.probe_machine_type
  zone         = "${var.region}-${var.probe_zone_suffix}"
  boot_disk {
    initialize_params {
      image = "debian-cloud/debian-12"
      size  = 10
    }
  }
  # No access_config block: no external IP address.
  network_interface {
    subnetwork = google_compute_subnetwork.recovery.id
    network_ip = local.probe_ip
  }
  service_account {
    email  = google_service_account.probe[0].email
    scopes = ["cloud-platform"]
  }
  shielded_instance_config {
    enable_secure_boot          = true
    enable_vtpm                 = true
    enable_integrity_monitoring = true
  }
  metadata = {
    block-project-ssh-keys = "TRUE"
    enable-oslogin         = "TRUE"
    serial-port-enable     = "FALSE"
  }

  metadata_startup_script = templatefile("${path.module}/../shared/probe/boot.sh.tftpl", {
    probe_gz_b64   = base64gzip(file("${path.module}/../shared/probe/probe.py"))
    cloud          = "google"
    zone           = trimsuffix(google_dns_managed_zone.lab.dns_name, ".")
    expect_name    = trimsuffix(google_dns_record_set.placeholder.name, ".")
    expect_ip      = local.probe_ip
    bucket         = google_storage_bucket.vault.name
    account        = ""
    container      = ""
    region         = var.region
    client_id      = ""
    egress_targets = "1.1.1.1:443,9.9.9.9:443"
  })

  labels     = { package = "ar-01", environment = "lab" }
  depends_on = [google_storage_bucket_iam_member.probe, google_compute_firewall.allow_egress_pga]
}

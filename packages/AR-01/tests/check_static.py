#!/usr/bin/env python3
"""Bounded HCL invariant checks for AR-01 1.0.0.

Not a Terraform evaluator, schema validator or cloud security scanner. It parses
the HCL with python-hcl2 and asserts project-specific invariants (closed by
default, probe resources gated, narrow exceptions only). Each cloud also gets
in-memory unsafe mutations that must be detected.
"""
import argparse
import copy
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import hcl2

ROOT = Path(__file__).resolve().parents[1]
GATE = "${local.probe ? 1 : 0}"
FORBIDDEN_TYPES = ("azurerm_public_ip", "azurerm_nat_gateway", "azurerm_virtual_network_gateway",
                   "azurerm_virtual_network_peering", "azurerm_bastion_host", "aws_internet_gateway",
                   "aws_egress_only_internet_gateway", "aws_nat_gateway", "aws_eip",
                   "aws_vpn_gateway", "aws_vpc_peering_connection", "aws_ec2_transit_gateway",
                   "aws_route", "aws_security_group_rule", "aws_vpc_security_group_ingress_rule",
                   "google_compute_address", "google_compute_router", "google_compute_router_nat",
                   "google_compute_vpn_gateway", "google_compute_network_peering")
COMPUTE = ("azurerm_linux_virtual_machine", "aws_instance", "google_compute_instance")

def load(folder):
    model = {"resource": {}, "locals": {}, "provider": {}, "data": {}}
    for p in sorted(folder.glob("*.tf")):
        obj = hcl2.load(p.open())
        for entry in obj.get("resource", []):
            for typ, items in entry.items():
                for name, cfg in items.items():
                    model["resource"][f"{typ}.{name}"] = cfg
        for entry in obj.get("data", []):
            for typ, items in entry.items():
                for name, cfg in items.items():
                    model["data"][f"{typ}.{name}"] = cfg
        for entry in obj.get("locals", []):
            model["locals"].update(entry)
        for entry in obj.get("provider", []):
            model["provider"].update(entry)
    for p in folder.rglob("*.tftest.hcl"):
        hcl2.load(p.open())
    return model

def common(m):
    r = m["resource"]
    c = {}
    c["no-forbidden-network-types"] = not any(k.split(".")[0] in FORBIDDEN_TYPES for k in r)
    compute = [k for k in r if k.split(".")[0] in COMPUTE]
    c["compute-only-when-deploy_probe"] = all(r[k].get("count") == GATE for k in compute)
    return c

def nsg_rule_entries(text):
    return [dict(re.findall(r"'?\"?(\w+)'?\"?: '?\"?([^,'\"}]+)", obj))
            for obj in re.findall(r"\{[^{}]*\}", text)]

def azure(m):
    r, loc, prov = m["resource"], m["locals"], m["provider"]
    g = r.get
    c = {}
    c["no-default-outbound"] = g("azurerm_subnet.recovery")["default_outbound_access_enabled"] is False
    rules = nsg_rule_entries(loc["nsg_rules"])
    denies = [x for x in rules if x.get("access") == "Deny"]
    allows = [x for x in rules if x.get("access") == "Allow"]
    c["nsg-deny-in-and-out-4096"] = {(x["direction"], x["priority"]) for x in denies} == {
        ("Inbound", "4096"), ("Outbound", "4096")} and all(x["destination"] == "*" for x in denies)
    c["nsg-allows-narrow-outbound-only"] = all(
        x["direction"] == "Outbound" and 100 <= int(x["priority"]) < 4096 and x["protocol"] == "Tcp"
        and x["destination"] in ("10.77.20.0/24", "169.254.169.254/32") for x in allows)
    c["nsg-allows-only-with-probe"] = loc["nsg_rules"].startswith("${concat(local.probe ? [")
    c["nsg-attached"] = g("azurerm_subnet_network_security_group_association.closed")["subnet_id"] == "${azurerm_subnet.recovery.id}"
    c["discard-route"] = g("azurerm_route_table.closed")["route"][0]["next_hop_type"] == "None"
    c["private-dns-link"] = g("azurerm_private_dns_zone_virtual_network_link.lab")["registration_enabled"] is False
    s = g("azurerm_storage_account.vault")
    c["storage-private-no-shared-key"] = (not s["public_network_access_enabled"] and not s["shared_access_key_enabled"]
                                          and not s["allow_nested_items_to_be_public"])
    c["storage-versioning"] = s["blob_properties"][0]["versioning_enabled"] is True
    az = prov["azurerm"]
    c["provider-entra-no-dataplane"] = az.get("storage_use_azuread") is True and \
        az["features"][0]["storage"][0]["data_plane_available"] is False
    nic = g("azurerm_network_interface.probe")
    c["nic-no-public-ip"] = "public_ip_address_id" not in nic["ip_configuration"][0]
    c["container-via-arm"] = "storage_account_id" in g("azurerm_storage_container.probe") and \
        "storage_account_name" not in g("azurerm_storage_container.probe")
    c["role-scoped-to-container"] = "/blobServices/default/containers/" in g("azurerm_role_assignment.probe_blob")["scope"]
    c["version-history-bounded"] = "azurerm_storage_management_policy.vault" in r
    c["pe-blob-only"] = g("azurerm_private_endpoint.blob")["private_service_connection"][0]["subresource_names"] == ["blob"]
    return c

def nacl_ok(text, port_from, port_to):
    if text == []:
        return True
    if not isinstance(text, str) or not text.startswith("${local.probe ? ["):
        return False
    entries = re.findall(r"\{[^{}]*\}", text)
    return len(entries) == 1 and "'action': 'allow'" in entries[0] and "'protocol': 'tcp'" in entries[0] \
        and f"'from_port': {port_from}," in entries[0] and f"'to_port': {port_to}," in entries[0]

def aws(m):
    r, loc = m["resource"], m["locals"]
    g = r.get
    c = {}
    c["no-public-ip-subnet"] = g("aws_subnet.recovery")["map_public_ip_on_launch"] is False
    sg = g("aws_default_security_group.closed")
    c["default-sg-closed"] = sg["ingress"] == [] and sg["egress"] == []
    acl = g("aws_network_acl.closed")
    c["acl-closed-or-https-only"] = nacl_ok(acl["ingress"], 1024, 65535) and nacl_ok(acl["egress"], 443, 443)
    c["default-route-table-empty"] = g("aws_default_route_table.closed")["route"] == []
    c["recovery-table-no-inline-routes"] = "route" not in g("aws_route_table.recovery")
    c["subnet-uses-recovery-table"] = g("aws_route_table_association.recovery")["route_table_id"] == "${aws_route_table.recovery.id}"
    c["private-dns"] = bool(g("aws_route53_zone.lab")["vpc"])
    pab = g("aws_s3_bucket_public_access_block.vault")
    c["bucket-public-block"] = all(pab[k] for k in ["block_public_acls", "block_public_policy",
                                                    "ignore_public_acls", "restrict_public_buckets"])
    c["bucket-versioning"] = g("aws_s3_bucket_versioning.vault")["versioning_configuration"][0]["status"] == "Enabled"
    c["no-force-delete"] = g("aws_s3_bucket.vault")["force_destroy"] is False
    c["version-history-bounded"] = "noncurrent_version_expiration" in json.dumps(
        g("aws_s3_bucket_lifecycle_configuration.vault") or {})
    i = g("aws_instance.probe")
    c["instance-private-imdsv2"] = i["associate_public_ip_address"] is False and \
        i["metadata_options"][0]["http_tokens"] == "required"
    c["probe-sg-no-inline-rules"] = not any(k in g("aws_security_group.probe") for k in ("ingress", "egress"))
    e = g("aws_vpc_security_group_egress_rule.probe_s3")
    c["probe-egress-prefix-list-443"] = "prefix_list_id" in e and "cidr_ipv4" not in e and e["from_port"] == 443 and e["to_port"] == 443
    ep = g("aws_vpc_endpoint.s3")
    c["endpoint-gateway-bucket-scoped"] = ep["vpc_endpoint_type"] == "Gateway" and \
        "aws_s3_bucket.vault.arn" in ep["policy"] and "'Resource': '*'" not in ep["policy"]
    pol = g("aws_iam_role_policy.probe")["policy"]
    c["probe-role-no-delete-no-wildcard"] = "Delete" not in pol and "s3:*" not in pol and "/probe/*" in pol
    c["bucket-data-confined-to-endpoint"] = "aws:SourceVpce" in loc["vault_probe_statements"] and \
        loc["vault_probe_statements"].startswith("${local.probe ? [")
    return c

def google(m):
    r, loc = m["resource"], m["locals"]
    g = r.get
    c = {}
    n = g("google_compute_network.lab")
    c["no-auto-network-route"] = not n["auto_create_subnetworks"] and n["delete_default_routes_on_create"]
    c["deny-ingress-egress"] = all(g("google_compute_firewall.deny_" + d)["deny"][0]["protocol"] == "all"
                                   and g("google_compute_firewall.deny_" + d)["priority"] == 100
                                   for d in ["ingress", "egress"])
    allows = [k for k, v in r.items() if k.startswith("google_compute_firewall.") and "allow" in v]
    c["only-allow-is-pga-egress-443"] = allows == ["google_compute_firewall.allow_egress_pga"] and all(
        r[k]["direction"] == "EGRESS" and r[k]["priority"] < 100
        and r[k]["destination_ranges"] == "${local.pga_ranges}"
        and r[k]["allow"] == [{"protocol": "tcp", "ports": ["443"]}] for k in allows)
    c["pga-ranges-literal"] = loc["pga_ranges"] == ["199.36.153.8/30", "34.126.0.0/18"]
    routes = [v for k, v in r.items() if k.startswith("google_compute_route.")]
    c["routes-only-pga"] = all(v["dest_range"] == "${each.value}" and
                               v.get("for_each") == "${local.probe ? toset(local.pga_ranges) : toset([])}"
                               for v in routes)
    c["private-dns"] = g("google_dns_managed_zone.lab")["visibility"] == "private" and \
        g("google_dns_managed_zone.googleapis")["visibility"] == "private"
    s = g("google_storage_bucket.vault")
    c["bucket-public-block"] = s["public_access_prevention"] == "enforced" and s["uniform_bucket_level_access"]
    c["bucket-versioning"] = s["versioning"][0]["enabled"] is True
    c["no-force-delete"] = s["force_destroy"] is False
    c["version-history-bounded"] = s.get("lifecycle_rule", [{}])[0].get("action", [{}])[0].get("type") == "Delete"
    i = g("google_compute_instance.probe")
    c["instance-no-external-ip"] = all("access_config" not in ni for ni in i["network_interface"])
    c["instance-shielded"] = i["shielded_instance_config"][0]["enable_secure_boot"] is True
    c["instance-no-project-ssh-keys"] = i["metadata"].get("block-project-ssh-keys") == "TRUE"
    return c

CHECKS = {"azure": azure, "aws": aws, "google": google}

def mutations(cloud, m):
    """Unsafe changes that must make at least one invariant fail."""
    out = []

    def mut(label, fn):
        b = copy.deepcopy(m)
        fn(b)
        out.append((label, b))
    rs = lambda b: b["resource"]  # noqa: E731
    if cloud == "azure":
        mut("public-storage", lambda b: rs(b)["azurerm_storage_account.vault"].update(public_network_access_enabled=True))
        mut("inbound-allow", lambda b: b["locals"].update(nsg_rules=b["locals"]["nsg_rules"].replace(
            "'direction': 'Outbound', 'access': 'Allow'", "'direction': 'Inbound', 'access': 'Allow'", 1)))
        mut("public-ip-resource", lambda b: rs(b).update({"azurerm_public_ip.x": {}}))
        mut("shared-key-provider", lambda b: b["provider"]["azurerm"].update(storage_use_azuread=False))
    elif cloud == "aws":
        mut("public-policy", lambda b: rs(b)["aws_s3_bucket_public_access_block.vault"].update(block_public_policy=False))
        mut("nacl-all-ports", lambda b: rs(b)["aws_network_acl.closed"].update(
            egress=rs(b)["aws_network_acl.closed"]["egress"].replace("'to_port': 443,", "'to_port': 65535,")))
        mut("public-instance", lambda b: rs(b)["aws_instance.probe"].update(associate_public_ip_address=True))
        mut("internet-gateway", lambda b: rs(b).update({"aws_internet_gateway.x": {}}))
    else:
        mut("public-bucket", lambda b: rs(b)["google_storage_bucket.vault"].update(public_access_prevention="inherited"))
        mut("external-ip", lambda b: rs(b)["google_compute_instance.probe"]["network_interface"][0].update(access_config=[{}]))
        mut("allow-any-egress", lambda b: rs(b)["google_compute_firewall.allow_egress_pga"].update(destination_ranges=["0.0.0.0/0"]))
        mut("ungated-compute", lambda b: rs(b)["google_compute_instance.probe"].update(count=1))
    return out

def evaluate(cloud, m):
    c = common(m)
    c.update(CHECKS[cloud](m))
    return c

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "validation/static-results.json"))
    args = ap.parse_args()
    results = []

    def record(name, ok, detail=""):
        results.append({"id": name, "status": "PASS" if ok else "FAIL", "detail": detail})
    for cloud in ["azure", "aws", "google"]:
        m = load(ROOT / "iac" / cloud)
        record(cloud + "-parse-hcl", True, "Parsing only; no provider schema or API evaluation")
        for key, ok in evaluate(cloud, m).items():
            record(f"{cloud}-{key}", ok)
        for label, bad in mutations(cloud, m):
            try:
                detected = not all(evaluate(cloud, bad).values())
            except Exception as e:  # noqa: BLE001 - a crash on unsafe input also counts as detection
                detected, label = True, f"{label} (raised {type(e).__name__})"
            record(f"{cloud}-negative-{label.split(' ')[0]}", detected,
                   "Unsafe change injected in memory; no source mutation")
    report = {"executed_at_utc": datetime.now(timezone.utc).isoformat(),
              "scope": "bounded static HCL checks; expressions not evaluated; provider schemas not validated",
              "results": results, "passed": sum(x["status"] == "PASS" for x in results),
              "failed": sum(x["status"] == "FAIL" for x in results)}
    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps({k: report[k] for k in ("passed", "failed")}))
    for x in results:
        if x["status"] == "FAIL":
            print("FAIL", x["id"])
    raise SystemExit(bool(report["failed"]))

if __name__ == "__main__":
    main()

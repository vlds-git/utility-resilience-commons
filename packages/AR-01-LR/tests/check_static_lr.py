#!/usr/bin/env python3
"""Bounded HCL invariants for the AR-01-LR offsite-copy roots (python-hcl2).

Asserts: immutability configured and not locked in the lab, no public access,
no forced deletion, uploader without destructive rights, no compute or network
gateways. Each cloud gets in-memory unsafe mutations that must be detected.
Not a schema validation (terraform validate) and not a cloud scanner.
"""
import copy
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import hcl2

ROOT = Path(__file__).resolve().parents[1]
FORBIDDEN = ("instance", "virtual_machine", "public_ip", "gateway", "vpn", "peering", "nat")

def load(folder):
    r, loc, prov = {}, {}, {}
    for p in sorted(folder.glob("*.tf")):
        o = hcl2.load(p.open())
        for e in o.get("resource", []):
            for t, items in e.items():
                for n, cfg in items.items():
                    r[f"{t}.{n}"] = cfg
        for e in o.get("locals", []):
            loc.update(e)
        for e in o.get("provider", []):
            prov.update(e)
    for p in folder.rglob("*.tftest.hcl"):
        hcl2.load(p.open())
    return {"r": r, "loc": loc, "prov": prov}

def checks(cloud, m):
    r, c = m["r"], {}
    c["no-compute-or-gateways"] = not any(f in k.split(".")[0] for k in r for f in FORBIDDEN)
    if cloud == "aws":
        b = r["aws_s3_bucket.offsite"]
        c["object-lock-enabled"] = b["object_lock_enabled"] is True and b["force_destroy"] is False
        lock = r["aws_s3_bucket_object_lock_configuration.offsite"]["rule"][0]["default_retention"][0]
        c["governance-mode"] = lock["mode"] == "${var.lock_mode}"
        pab = r["aws_s3_bucket_public_access_block.offsite"]
        c["public-block"] = all(pab[k] for k in ("block_public_acls", "block_public_policy", "ignore_public_acls", "restrict_public_buckets"))
        pol = json.dumps(r["aws_iam_role_policy.uploader"]["policy"])
        c["uploader-no-destructive"] = not any(x in pol for x in ("Delete", "Bypass", "Retention", "s3:*", "PutBucket"))
        deny = json.dumps(m["loc"]["offsite_statements"])
        c["explicit-deny-bypass"] = "s3:BypassGovernanceRetention" in deny and "s3:DeleteObjectVersion" in deny
    elif cloud == "azure":
        s = r["azurerm_storage_account.offsite"]
        c["no-shared-key-no-anon"] = s["shared_access_key_enabled"] is False and s["allow_nested_items_to_be_public"] is False
        c["network-default-deny"] = s["network_rules"][0]["default_action"] == "Deny"
        p = r["azurerm_storage_container_immutability_policy.offsite"]
        c["worm-unlocked-in-lab"] = p["locked"] is False
        c["container-via-arm"] = "storage_account_id" in r["azurerm_storage_container.offsite"]
        az = m["prov"]["azurerm"]
        c["provider-entra-no-dataplane"] = az.get("storage_use_azuread") is True and \
            az["features"][0]["storage"][0]["data_plane_available"] is False
    else:
        b = r["google_storage_bucket.offsite"]
        c["public-block"] = b["public_access_prevention"] == "enforced" and b["uniform_bucket_level_access"]
        c["retention-unlocked-in-lab"] = b["retention_policy"][0]["is_locked"] is False
        c["no-force-delete"] = b["force_destroy"] is False
        roles = sorted(v["role"] for k, v in r.items() if k.startswith("google_storage_bucket_iam_member."))
        c["uploader-create-and-read-only"] = roles == ["roles/storage.objectCreator", "roles/storage.objectViewer"]
    return c

def mutations(cloud, m):
    out = []

    def mut(label, fn):
        b = copy.deepcopy(m)
        fn(b)
        out.append((label, b))
    if cloud == "aws":
        mut("lock-disabled", lambda b: b["r"]["aws_s3_bucket.offsite"].update(object_lock_enabled=False))
        mut("uploader-delete", lambda b: b["r"]["aws_iam_role_policy.uploader"].update(policy=str(b["r"]["aws_iam_role_policy.uploader"]["policy"]) + "s3:DeleteObject"))
        mut("nat-gateway", lambda b: b["r"].update({"aws_nat_gateway.x": {}}))
    elif cloud == "azure":
        mut("locked-policy", lambda b: b["r"]["azurerm_storage_container_immutability_policy.offsite"].update(locked=True))
        mut("network-allow", lambda b: b["r"]["azurerm_storage_account.offsite"]["network_rules"][0].update(default_action="Allow"))
        mut("shared-key", lambda b: b["r"]["azurerm_storage_account.offsite"].update(shared_access_key_enabled=True))
    else:
        mut("public-bucket", lambda b: b["r"]["google_storage_bucket.offsite"].update(public_access_prevention="inherited"))
        mut("locked-retention", lambda b: b["r"]["google_storage_bucket.offsite"]["retention_policy"][0].update(is_locked=True))
        mut("admin-role", lambda b: b["r"]["google_storage_bucket_iam_member.uploader_read"].update(role="roles/storage.admin"))
    return out

def main():
    out = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "validation/static-results.json"
    results = []
    for cloud in ("azure", "aws", "google"):
        m = load(ROOT / "iac" / cloud)
        results.append({"id": f"{cloud}-parse-hcl", "status": "PASS", "detail": "parsing only"})
        for k, ok in checks(cloud, m).items():
            results.append({"id": f"{cloud}-{k}", "status": "PASS" if ok else "FAIL"})
        for label, bad in mutations(cloud, m):
            detected = not all(checks(cloud, bad).values())
            results.append({"id": f"{cloud}-negative-{label}", "status": "PASS" if detected else "FAIL",
                            "detail": "unsafe change injected in memory"})
    rep = {"executed_at_utc": datetime.now(timezone.utc).isoformat(), "scope": "bounded static HCL checks; no schema validation",
           "results": results, "passed": sum(r["status"] == "PASS" for r in results),
           "failed": sum(r["status"] == "FAIL" for r in results)}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(rep, indent=2) + "\n")
    print(json.dumps({"passed": rep["passed"], "failed": rep["failed"]}))
    for r in results:
        if r["status"] == "FAIL":
            print("FAIL", r["id"])
    return 1 if rep["failed"] else 0

if __name__ == "__main__":
    sys.exit(main())

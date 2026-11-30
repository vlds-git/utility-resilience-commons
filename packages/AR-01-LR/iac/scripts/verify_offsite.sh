#!/usr/bin/env bash
# AR-01-LR post-apply verification of the offsite copy (laboratory only).
# Run with the UPLOADER identity (not an administrator), after terraform apply:
#
#   iac/scripts/verify_offsite.sh aws    <bucket>
#   iac/scripts/verify_offsite.sh azure  <storage-account> offsite
#   iac/scripts/verify_offsite.sh google <bucket>
#
# Writes a synthetic object, reads it back, then attempts deletion and
# overwrite. Expected: write/read succeed; delete denied; overwrite denied
# (Azure/GCP) or stored as a new locked version (AWS). Output: one line per check.
set -uo pipefail
[ $# -ge 2 ] || { sed -n '2,12p' "$0"; exit 2; }
CLOUD="$1"; TARGET="$2"; CONTAINER="${3:-offsite}"
TMP="$(mktemp -d)"; trap 'rm -rf "$TMP"' EXIT
KEY="verify/$(date -u +%Y%m%dT%H%M%SZ).json"
printf '{"synthetic":true,"package":"AR-01-LR"}\n' > "$TMP/obj.json"
SUM="$(sha256sum "$TMP/obj.json" | cut -d' ' -f1)"
report() { printf '%-28s %s\n' "$1" "$2"; }
expect_fail() { if "$@" >"$TMP/out" 2>&1; then echo "UNEXPECTED-SUCCESS"; else echo "DENIED-AS-EXPECTED ($(head -c 120 "$TMP/out" | tr '\n' ' '))"; fi; }

case "$CLOUD" in
  aws)
    if aws s3api put-object --bucket "$TARGET" --key "$KEY" --body "$TMP/obj.json" >/dev/null; then report write OK; else report write FAIL; fi
    aws s3api get-object --bucket "$TARGET" --key "$KEY" "$TMP/back.json" >/dev/null
    if [ "$(sha256sum "$TMP/back.json" | cut -d' ' -f1)" = "$SUM" ]; then report read-hash OK; else report read-hash FAIL; fi
    VID="$(aws s3api list-object-versions --bucket "$TARGET" --prefix "$KEY" --query 'Versions[0].VersionId' --output text)"
    report retention "$(aws s3api get-object-retention --bucket "$TARGET" --key "$KEY" --version-id "$VID" --output text 2>&1 | tr '\t' ' ')"
    report delete-version "$(expect_fail aws s3api delete-object --bucket "$TARGET" --key "$KEY" --version-id "$VID")"
    report bypass-governance "$(expect_fail aws s3api delete-object --bucket "$TARGET" --key "$KEY" --version-id "$VID" --bypass-governance-retention)"
    ;;
  azure)
    A=(--account-name "$TARGET" --container-name "$CONTAINER" --auth-mode login)
    if az storage blob upload "${A[@]}" --name "$KEY" --file "$TMP/obj.json" >/dev/null; then report write OK; else report write FAIL; fi
    az storage blob download "${A[@]}" --name "$KEY" --file "$TMP/back.json" >/dev/null
    if [ "$(sha256sum "$TMP/back.json" | cut -d' ' -f1)" = "$SUM" ]; then report read-hash OK; else report read-hash FAIL; fi
    report delete "$(expect_fail az storage blob delete "${A[@]}" --name "$KEY")"
    report overwrite "$(expect_fail az storage blob upload "${A[@]}" --name "$KEY" --file "$TMP/obj.json" --overwrite)"
    ;;
  google)
    if gcloud storage cp "$TMP/obj.json" "gs://$TARGET/$KEY" >/dev/null 2>&1; then report write OK; else report write FAIL; fi
    gcloud storage cp "gs://$TARGET/$KEY" "$TMP/back.json" >/dev/null 2>&1
    if [ "$(sha256sum "$TMP/back.json" | cut -d' ' -f1)" = "$SUM" ]; then report read-hash OK; else report read-hash FAIL; fi
    report delete "$(expect_fail gcloud storage rm "gs://$TARGET/$KEY")"
    report overwrite "$(expect_fail gcloud storage cp "$TMP/obj.json" "gs://$TARGET/$KEY")"
    ;;
  *) echo "unknown cloud"; exit 2 ;;
esac
echo "Synthetic object $KEY remains until its retention expires; remove it afterwards with an authorized identity."

#!/usr/bin/env bash
# AR-01 1.0.0 laboratory lifecycle helper. Laboratory accounts/projects only.
#
#   scripts/lab.sh <azure|aws|google> <command>
#
# Commands (each one is explicit; nothing chains into apply or destroy):
#   offline       fmt -check, init -backend=false, validate, test (mock providers; no credentials)
#   preflight     show the authenticated identity and target scope; refuses without terraform.tfvars
#   plan          terraform plan -out=evidence/<ts>/review.tfplan and a text rendering
#   apply         apply a previously reviewed saved plan (asks for typed confirmation)
#   collect       read the probe console output through the control plane and evaluate it
#   denied        external negative checks from the operator workstation (anonymous/public access)
#   destroy-plan  terraform plan -destroy -out=evidence/<ts>/destroy.tfplan
#   destroy       apply a reviewed destroy plan (asks for typed confirmation)
#   inventory     list remaining state entries after destroy (does not prove absence of orphans)
#
# Evidence goes to iac/<cloud>/evidence/<UTC timestamp>/ (git-ignored). Review it
# before sharing: plans and logs may contain account identifiers.
set -euo pipefail

usage() { sed -n '2,20p' "$0"; exit 2; }
[ $# -eq 2 ] || usage
CLOUD="$1"; CMD="$2"
case "$CLOUD" in azure|aws|google) ;; *) usage ;; esac
HERE="$(cd "$(dirname "$0")/.." && pwd)"
DIR="$HERE/$CLOUD"
TS="$(date -u +%Y%m%dT%H%M%SZ)"
EVID="$DIR/evidence/$TS"
TF="terraform -chdir=$DIR"

need() { command -v "$1" >/dev/null 2>&1 || { echo "missing tool: $1" >&2; exit 3; }; }
confirm() {
  local expected="$1"
  echo "Type '$expected' to continue (anything else aborts):"
  read -r answer
  [ "$answer" = "$expected" ] || { echo "aborted"; exit 4; }
}
require_tfvars() {
  [ -f "$DIR/terraform.tfvars" ] || { echo "create $DIR/terraform.tfvars from the .example first" >&2; exit 5; }
  grep -Eq '^\s*ack_lab_only\s*=\s*true' "$DIR/terraform.tfvars" || {
    echo "ack_lab_only must be true in terraform.tfvars (laboratory scope confirmation)" >&2; exit 5; }
}
latest() { find "$DIR/evidence" -mindepth 1 -maxdepth 1 -type d 2>/dev/null | sort | tail -1 | sed "s|$|/|"; }

need terraform
case "$CMD" in
  offline)
    mkdir -p "$EVID"
    terraform version | tee "$EVID/terraform-version.txt"
    terraform fmt -check -recursive "$DIR" 2>&1 | tee "$EVID/fmt.log"
    $TF init -backend=false -input=false -lockfile=readonly 2>&1 | tee "$EVID/init.log"
    $TF validate -no-color 2>&1 | tee "$EVID/validate.log"
    $TF test -no-color 2>&1 | tee "$EVID/test.log"
    ;;
  preflight)
    require_tfvars
    mkdir -p "$EVID"
    case "$CLOUD" in
      azure) need az; az account show --query '{subscription:id,tenant:tenantId,user:user.name}' -o json | tee "$EVID/identity.json" ;;
      aws) need aws; aws sts get-caller-identity --output json | tee "$EVID/identity.json" ;;
      google) need gcloud; gcloud config list --format=json | tee "$EVID/identity.json" ;;
    esac
    grep -E '^\s*(subscription_id|account_id|project_id|region|deploy_probe|storage_name)\s*=' "$DIR/terraform.tfvars" | tee "$EVID/scope.txt"
    echo "Confirm the identity and scope above belong to a disposable laboratory."
    ;;
  plan)
    require_tfvars
    mkdir -p "$EVID"
    $TF init -input=false -lockfile=readonly >/dev/null
    $TF plan -input=false -out="$EVID/review.tfplan" -no-color | tee "$EVID/plan.log"
    $TF show -no-color "$EVID/review.tfplan" > "$EVID/plan.txt"
    echo "Saved plan: $EVID/review.tfplan. Review plan.txt (creates/destroys, cost) before apply."
    ;;
  apply)
    require_tfvars
    P="$(latest)review.tfplan"
    [ -f "$P" ] || { echo "no saved plan; run plan first" >&2; exit 6; }
    echo "About to apply $P (billable resources in the configured laboratory scope)."
    confirm "apply-lab-$CLOUD"
    $TF apply -input=false -no-color "$P" | tee "$(latest)apply.log"
    $TF output -json > "$(latest)outputs.json"
    ;;
  collect)
    mkdir -p "$EVID"
    CMDLINE="$($TF output -raw collect_command 2>/dev/null || true)"
    [ -n "$CMDLINE" ] || { echo "probe not deployed (collect_command is null)" >&2; exit 7; }
    echo "$CMDLINE" > "$EVID/collect-command.txt"
    bash -c "$CMDLINE" > "$EVID/console.log" 2>"$EVID/collect.err" || true
    python3 -I "$HERE/scripts/extract_probe_result.py" "$EVID/console.log" --out "$EVID/probe-result.json" \
      | tee "$EVID/verdict.json"
    ;;
  denied)
    mkdir -p "$EVID"
    STORAGE="$($TF output -raw empty_vault)"
    {
      echo "# External negative checks from the operator workstation. Expected: denial."
      case "$CLOUD" in
        aws)
          echo "anonymous object GET: $(curl -s -o /dev/null -w '%{http_code}' "https://$STORAGE.s3.amazonaws.com/probe/")"
          echo "authenticated object GET outside endpoint (expect AccessDenied when probe deployed):"
          aws s3api list-objects-v2 --bucket "$STORAGE" --prefix probe/ --max-items 1 --query 'Contents[0].Key' --output text 2>&1 | tee /tmp/ar01key || true
          K="$(cat /tmp/ar01key)"; [ -n "$K" ] && [ "$K" != "None" ] && aws s3api get-object --bucket "$STORAGE" --key "$K" /dev/null 2>&1 | head -2 || true
          ;;
        azure)
          ACC="$(basename "$STORAGE")"
          echo "anonymous blob list: $(curl -s -o /dev/null -w '%{http_code}' "https://$ACC.blob.core.windows.net/probe?restype=container&comp=list")"
          echo "authenticated data plane from outside (expect public network access denial):"
          az storage blob list --account-name "$ACC" --container-name probe --auth-mode login --num-results 1 2>&1 | head -3 || true
          ;;
        google)
          echo "anonymous object list: $(curl -s -o /dev/null -w '%{http_code}' "https://storage.googleapis.com/storage/v1/b/$STORAGE/o")"
          echo "note: authorized principals can reach GCS APIs from outside the VPC; no VPC Service Controls perimeter in this lab"
          ;;
      esac
    } | tee "$EVID/denied.log"
    ;;
  destroy-plan)
    require_tfvars
    mkdir -p "$EVID"
    $TF plan -destroy -input=false -out="$EVID/destroy.tfplan" -no-color | tee "$EVID/destroy-plan.log"
    $TF show -no-color "$EVID/destroy.tfplan" > "$EVID/destroy-plan.txt"
    echo "Review destroy-plan.txt. Buckets with objects/versions block deletion by design (force_destroy=false)."
    ;;
  destroy)
    require_tfvars
    P="$(latest)destroy.tfplan"
    [ -f "$P" ] || { echo "no saved destroy plan; run destroy-plan first" >&2; exit 6; }
    echo "About to DESTROY the laboratory resources in $P. Evidence already collected?"
    confirm "destroy-lab-$CLOUD"
    $TF apply -input=false -no-color "$P" | tee "$(latest)destroy.log"
    ;;
  inventory)
    mkdir -p "$EVID"
    $TF state list 2>&1 | tee "$EVID/state-after.txt"
    echo "Empty state does not prove absence of orphaned resources; check the provider console/CLI and billing."
    ;;
  *) usage ;;
esac

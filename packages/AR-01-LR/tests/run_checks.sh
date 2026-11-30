#!/usr/bin/env bash
# AR-01-LR 1.0.0 verification suite. Unavailable tools are recorded as SKIPPED.
# Output: validation/run-<UTC>/ with one log per layer and summary.json.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
OUT="validation/run-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OUT"
declare -A STATUS
layer() { local id="$1"; shift; if "$@" > "$OUT/$id.log" 2>&1; then STATUS[$id]=PASS; else STATUS[$id]=FAIL; fi; echo "$id: ${STATUS[$id]}"; }
skip() { STATUS[$1]="SKIPPED: $2"; echo "$1: SKIPPED ($2)"; }

layer inventory-classification python3 -I tools/criticality.py --out "$OUT/classification.json"
layer tools-unit python3 -I tests/test_lr_tools.py
layer restore-drill python3 -I lab/restore_drill.py --out "$OUT/lab-results.json"
layer static-hcl python3 -I tests/check_static_lr.py "$OUT/static-results.json"
layer fmt-approximation python3 -I tests/hcl_fmt_lint.py iac
if command -v shellcheck >/dev/null 2>&1; then layer shellcheck shellcheck iac/scripts/verify_offsite.sh tests/run_checks.sh; else skip shellcheck "not installed"; fi
if command -v checkov >/dev/null 2>&1; then
  for c in azure aws google; do
    checkov -d "iac/$c" --framework terraform --quiet --compact -o json > "$OUT/checkov-$c.json" 2>"$OUT/checkov-$c.err"
    STATUS[checkov-$c]="REPORTED"; echo "checkov-$c: reported"
  done
else skip checkov "not installed"; fi
if command -v terraform >/dev/null 2>&1; then
  layer terraform-fmt terraform fmt -check -recursive iac
  for c in azure aws google; do
    layer "terraform-init-$c" terraform -chdir="iac/$c" init -backend=false -input=false -lockfile=readonly
    layer "terraform-validate-$c" terraform -chdir="iac/$c" validate -no-color
    layer "terraform-test-$c" terraform -chdir="iac/$c" test -no-color
  done
else
  for x in terraform-fmt terraform-validate terraform-test; do skip "$x" "terraform CLI not available"; done
fi
{
  echo "{"
  echo "  \"executed_at_utc\": \"$(date -u +%Y-%m-%dT%H:%M:%SZ)\","
  echo "  \"python\": \"$(python3 -V 2>&1)\", \"openssl\": \"$(openssl version 2>&1)\","
  echo "  \"layers\": {"
  first=1
  for k in "${!STATUS[@]}"; do [ $first -eq 1 ] || echo ","; printf '    "%s": "%s"' "$k" "${STATUS[$k]}"; first=0; done
  echo ""; echo "  }"; echo "}"
} > "$OUT/summary.json"
echo "summary: $OUT/summary.json"
for k in "${!STATUS[@]}"; do [ "${STATUS[$k]}" = "FAIL" ] && exit 1; done
exit 0

#!/usr/bin/env bash
# AR-01 1.0.0 verification suite. Runs every layer the environment allows and
# records SKIPPED (never PASS) for layers whose tools are unavailable.
#
#   tests/run_checks.sh            # offline layers + Terraform if installed
#
# Requirements: Python >= 3.12, OpenSSL (lab), python-hcl2 (tests/requirements.txt).
# Optional: terraform 1.13.5 with registry access (validate/test), checkov.
# Output: validation/run-<UTC>/ with one log per layer and summary.json.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
OUT="validation/run-$(date -u +%Y%m%dT%H%M%SZ)"
mkdir -p "$OUT"
declare -A STATUS

layer() {  # layer <id> <command...>
  local id="$1"; shift
  if "$@" > "$OUT/$id.log" 2>&1; then STATUS[$id]=PASS; else STATUS[$id]=FAIL; fi
  echo "$id: ${STATUS[$id]}"
}
skip() { STATUS[$1]="SKIPPED: $2"; echo "$1: SKIPPED ($2)"; }

layer static-hcl python3 -I tests/check_static.py --out "$OUT/static-results.json"
layer fmt-approximation python3 -I tests/hcl_fmt_lint.py iac
layer probe-unit python3 -I tests/test_probe.py
layer boot-render python3 -I tests/test_boot_render.py
layer tooling-unit python3 -I tests/test_tooling.py
layer graph-v2 python3 -I lab/analyze_graph.py --out "$OUT/graph-results.json"
# run_lab.py writes to validation/local-lab-results.json; keep the committed
# evidence intact and store this run's output in $OUT.
[ -f validation/local-lab-results.json ] && cp validation/local-lab-results.json "$OUT/.committed-local-lab-results.json"
layer lab-local python3 -I lab/run_lab.py
[ -f validation/local-lab-results.json ] && mv validation/local-lab-results.json "$OUT/local-lab-results.json"
[ -f "$OUT/.committed-local-lab-results.json" ] && mv "$OUT/.committed-local-lab-results.json" validation/local-lab-results.json

if command -v checkov >/dev/null 2>&1; then
  for c in azure aws google; do
    checkov -d "iac/$c" --framework terraform --quiet --compact -o json > "$OUT/checkov-$c.json" 2>"$OUT/checkov-$c.err"
    STATUS[checkov-$c]="REPORTED (findings triaged in validation/CHECKOV_TRIAGE.md)"
    echo "checkov-$c: reported"
  done
else
  skip checkov "checkov not installed"
fi

if command -v shellcheck >/dev/null 2>&1; then
  layer shellcheck shellcheck iac/scripts/lab.sh tests/run_checks.sh
else
  skip shellcheck "shellcheck not installed"
fi

if command -v terraform >/dev/null 2>&1; then
  terraform version > "$OUT/terraform-version.txt" 2>&1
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
  echo "  \"python\": \"$(python3 -V 2>&1)\","
  echo "  \"openssl\": \"$(openssl version 2>&1)\","
  echo "  \"layers\": {"
  first=1
  for k in "${!STATUS[@]}"; do
    [ $first -eq 1 ] || echo ","
    printf '    "%s": "%s"' "$k" "${STATUS[$k]}"
    first=0
  done
  echo ""
  echo "  }"
  echo "}"
} > "$OUT/summary.json"
echo "summary: $OUT/summary.json"
for k in "${!STATUS[@]}"; do [ "${STATUS[$k]}" = "FAIL" ] && exit 1; done
exit 0

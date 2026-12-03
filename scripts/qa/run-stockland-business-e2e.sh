#!/usr/bin/env bash
set -euo pipefail

: "${STOCKLAND_DISPOSABLE_SITE:?This suite is disposable-site only}"
: "${STOCKLAND_SOURCE_E2E_DIR:?Set the exact canonical source E2E directory}"
: "${STOCKLAND_ERP_OVERLAY_E2E_DIR:?Set the exact pinned ERP overlay E2E directory}"
: "${WP_PATH:?Set the disposable WordPress installation path}"
: "${WP_DB_NAME:?Set the disposable WordPress database name}"

[[ "$STOCKLAND_DISPOSABLE_SITE" == "yes" ]] || { echo "REFUSED: disposable-site flag is not enabled." >&2; exit 2; }
[[ -f "$WP_PATH/wp-config.php" ]] || { echo "REFUSED: WordPress path has no wp-config.php." >&2; exit 2; }
case "$WP_PATH" in
  "$RUNNER_TEMP"/stockland-wp-*) ;;
  *) echo "REFUSED: WordPress path is not the CI-owned disposable installation." >&2; exit 2 ;;
esac
db_host="$(wp --path="$WP_PATH" --allow-root config get DB_HOST)"
db_name="$(wp --path="$WP_PATH" --allow-root config get DB_NAME)"
case "$db_host" in
  127.0.0.1:3307|127.0.0.1:3308) ;;
  *) echo "REFUSED: business E2E database host is not an approved local CI service port." >&2; exit 2 ;;
esac
[[ "$db_name" == "$WP_DB_NAME" ]] || { echo "REFUSED: WordPress database name differs from CI disposable database." >&2; exit 2; }
[[ -f "$STOCKLAND_SOURCE_E2E_DIR/lib.php" ]] || { echo "REFUSED: canonical E2E helpers are missing." >&2; exit 2; }
[[ "$STOCKLAND_SOURCE_E2E_DIR" == "$GITHUB_WORKSPACE/product-source/scripts/release/e2e" ]] || {
  echo "REFUSED: E2E source is not the checked-out canonical Stockland ERP source tree." >&2
  exit 2
}
[[ "$STOCKLAND_ERP_OVERLAY_E2E_DIR" == "$GITHUB_WORKSPACE/product-overlay-source/scripts/release/e2e" ]] || {
  echo "REFUSED: ERP overlay E2E source is not the separately pinned source checkout." >&2
  exit 2
}
[[ -f "$STOCKLAND_ERP_OVERLAY_E2E_DIR/s27_sop_document_management.php" ]] || { echo "REFUSED: pinned ERP SOP E2E fixture is missing." >&2; exit 2; }

export STOCKLAND_E2E_SITE_URL="${STOCKLAND_QA_HTTP_BASE_URL:-http://127.0.0.1:8080}"
export STOCKLAND_DISPOSABLE_DB_NAME="$WP_DB_NAME"

WP=(wp --path="$WP_PATH" --allow-root)

# The canonical HR/SOP E2E fixtures were written for local MySQL default ports.
# The Workbench matrix uses only these exact loopback service ports; patch the
# disposable source checkout so the fixtures retain their fail-closed host guard.
patch_ci_loopback_db_ports() {
  local scenario_file="$1"
  python3 - "$scenario_file" <<'PY'
from pathlib import Path
import sys

path = Path(sys.argv[1])
source = path.read_text(encoding="utf-8")
old = "array( '127.0.0.1', 'localhost', '::1', '127.0.0.1:3306', 'localhost:3306' )"
new = "array( '127.0.0.1', 'localhost', '::1', '127.0.0.1:3306', 'localhost:3306', '127.0.0.1:3307', '127.0.0.1:3308' )"
if source.count(old) != 1:
    raise SystemExit(f"Refusing unrecognized disposable E2E guard in {path.name}")
source = source.replace(old, new, 1)
if source.count("'127.0.0.1:3307'") != 1 or source.count("'127.0.0.1:3308'") != 1:
    raise SystemExit(f"Exact CI loopback ports were not added to {path.name}")
path.write_text(source, encoding="utf-8")
print(f"PASS {path.name}: allows only the canonical DB loopback hosts plus CI ports 3307/3308")
PY
}
SCENARIOS=(
  s1_users_product
  s1b_sync_roles
  s2_procurement_receipt
  s3_transfer
  s4_sales_return_close
  s5_accounting_ap
  s6_customer_invoice
  s7_payroll_calculator_vectors
  s8_transfer_notifications
  s9_schema_governance
  s10_management_intelligence_persistence
  s11_stock_balance_variant_identity_migration
  s12_daily_pos_import_contract
  s13_dashboard_filters
  s14_reports_explorer_columns
  s15_hr_payroll_rule_contract
  s17_company_location_profile
  s16_payroll_cycle
  s18_hr_library_edit
  s27_sop_document_management
  s19_pos_integration_hub
  s20_payroll_release_rules
  s21_requisition_approval_e2e
  s22_daily_pos_real_import_e2e
  s23_product_master_import_e2e
  s24_practical_business_cycle_e2e
  s25_pos_channels_and_password_e2e
)

for scenario in "${SCENARIOS[@]}"; do
  if [[ "$scenario" == "s16_payroll_cycle" ]]; then
    test_file="$GITHUB_WORKSPACE/scripts/qa/business-e2e/s16_payroll_cycle.php"
  elif [[ "$scenario" == "s27_sop_document_management" ]]; then
    test_file="$STOCKLAND_ERP_OVERLAY_E2E_DIR/$scenario.php"
  else
    test_file="$STOCKLAND_SOURCE_E2E_DIR/$scenario.php"
  fi
  [[ -f "$test_file" ]] || { echo "FAIL missing business E2E scenario: $test_file" >&2; exit 1; }
  if [[ "$scenario" == "s18_hr_library_edit" || "$scenario" == "s27_sop_document_management" ]]; then
    patch_ci_loopback_db_ports "$test_file"
  fi
  echo "######## STOCKLAND BUSINESS E2E: $scenario"
  "${WP[@]}" eval-file "$test_file"
done

# Wholesale is not part of the canonical 26-scenario baseline suite; exercise its
# separate Owner-only Central Warehouse, stock-ledger and PLEDGER/GL contract here.
WHOLESALE_TEST="$GITHUB_WORKSPACE/scripts/qa/business-e2e/wholesale-precision-e2e.php"
[[ -f "$WHOLESALE_TEST" ]] || { echo "FAIL missing wholesale precision E2E: $WHOLESALE_TEST" >&2; exit 1; }
"${WP[@]}" eval-file "$WHOLESALE_TEST"

echo "PASS: canonical 16.2.18 business E2E and workbench wholesale precision regression completed."
echo "NOTE: s26_capacity_profile_e2e.php is intentionally excluded; static capacity profiles are not an active Stockland requirement."

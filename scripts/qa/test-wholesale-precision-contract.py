#!/usr/bin/env python3
"""Static contract for exact-decimal wholesale quantity and finance regression coverage."""
from __future__ import annotations

import ast
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILDER = (ROOT / "scripts/build/build-integrated-agent-upgrade.py").read_text(encoding="utf-8")
E2E = (ROOT / "scripts/qa/business-e2e/wholesale-precision-e2e.php").read_text(encoding="utf-8")
BUSINESS_RUNNER = (ROOT / "scripts/qa/run-stockland-business-e2e.sh").read_text(encoding="utf-8")
errors: list[str] = []


def require(condition: bool, message: str) -> None:
    if not condition:
        errors.append(message)


tree = ast.parse(BUILDER)
quantity_patch = None
for node in ast.walk(tree):
    if isinstance(node, ast.Assign) and any(
        isinstance(target, ast.Name) and target.id == "quantity_patch"
        for target in node.targets
    ):
        quantity_patch = ast.literal_eval(node.value)
        break

require(isinstance(quantity_patch, str), "builder declares a literal generated PHP precision patch")
if isinstance(quantity_patch, str):
    require("$quantity_input = $p['quantity'] ?? null;" in quantity_patch, "raw incoming quantity is captured before numeric conversion")
    require("is_string( $quantity_input ) || is_int( $quantity_input ) || is_float( $quantity_input )" in quantity_patch, "arrays and non-numeric input types are rejected before string conversion")
    require("preg_match( '/^\\d{1,10}(?:\\.\\d{1,2})?$/D', $quantity_raw )" in quantity_patch, "quantity precision exactly matches DECIMAL(12,2)")
    require("(float) $quantity_raw <= 0" in quantity_patch, "zero and negative wholesale quantities are rejected")

for old, new in (
    ("Stockland_Money::multiply( $q, $price )", "Stockland_Money::multiply( $quantity_raw, $price )"),
    ("Stockland_Money::multiply( $q, $prod['purchase_cost'] )", "Stockland_Money::multiply( $quantity_raw, $prod['purchase_cost'] )"),
    ("'WHOLESALE_SALE', -$q, 'wholesale_sale'", "'WHOLESALE_SALE', -$quantity_raw, 'wholesale_sale'"),
    ("'quantity'           => $q,", "'quantity'           => $quantity_raw,"),
):
    require(old in BUILDER and new in BUILDER, f"builder preserves raw decimal quantity in calculation and persistence: {new}")

for token, message in (
    ("'quantity' => '1.001'", "E2E rejects three-decimal wholesale quantities"),
    ("'quantity' => '1.25'", "E2E posts a fractional 1.25-unit wholesale sale"),
    ("wholesale gross, VAT, net sales, COGS and gross profit match exact decimal arithmetic", "E2E reconciles exact sales/VAT/COGS/profit values"),
    ("Central Warehouse available quantity decreases from 20.00 to 18.75", "E2E reconciles exact Central Warehouse stock reduction"),
    ("stock ledger records the exact matching -1.25-unit movement", "E2E reconciles the stock-ledger movement"),
    ("wholesale PLEDGER/GL journal posts and debits equal credits", "E2E verifies balanced PLEDGER/GL posting"),
):
    require(token in E2E, message)

require("wholesale-precision-e2e.php" in BUSINESS_RUNNER, "wholesale precision E2E is part of the disposable business regression runner")


for token, message in (
    ("public static function upgrade_wholesale_sales_variant_identity()", "builder adds a versioned, idempotent wholesale variant schema migration"),
    ("Stockland_Activator::upgrade_wholesale_sales_variant_identity();", "migration runs during plugin bootstrap before REST registration"),
    ("ADD COLUMN %i BIGINT UNSIGNED NULL AFTER %i", "migration adds the nullable variant identity column without destructive table recreation"),
    ("ADD KEY %i (%i)", "migration indexes variant identity"),
    ("SELECT COUNT(*) FROM INFORMATION_SCHEMA.STATISTICS", "migration verifies the exact index by schema/table/index identity rather than SHOW INDEX's first column"),
    ("Wholesale sales table is unavailable for Product Master variant identity migration.", "migration fails closed if the required wholesale table is absent"),
    ("UPDATE %i AS ws", "migration backfills historical wholesale sales by SKU"),
    ("stockland_wholesale_sales_variant_identity_schema", "migration completion is recorded only after successful schema repair"),
    ("wholesale schema migration failed", "migration failure is logged and operational REST bootstrap fails closed"),
):
    require(token in BUILDER, message)


require("variant_identity_anchor = \"'variant_id'         => (int) $prod['variant_id'],\"" in BUILDER, "builder requires wholesale sale insert to retain immutable Product Master variant identity")
require("Stockland_Audit::log( get_current_user_id(), $wh, 'WHOLESALE_SALE', $sku, $quantity_raw," in BUILDER, "audit records exact validated wholesale decimal quantity")
require("array( '0.00', '-1.00', true, array( '1.00' ) )" in E2E and "'quantity' => $invalid_quantity" in E2E, "E2E rejects zero, negative, boolean and array quantity inputs")

if errors:
    print(f"WHOLESALE PRECISION CONTRACT FAILED: {len(errors)}")
    for error in errors:
        print("- " + error)
    raise SystemExit(1)
print("WHOLESALE PRECISION CONTRACT PASS")

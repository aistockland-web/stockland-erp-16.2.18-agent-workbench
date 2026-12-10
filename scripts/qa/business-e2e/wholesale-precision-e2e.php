<?php
/**
 * Wholesale quantity precision, inventory and PLEDGER/GL reconciliation E2E.
 * Runs only after the canonical synthetic business suite on disposable MariaDB/MySQL.
 *
 * @package Stockland_ERP_QA
 */
$source_e2e_dir = (string) getenv( 'STOCKLAND_SOURCE_E2E_DIR' );
if ( '' === $source_e2e_dir || ! is_file( rtrim( $source_e2e_dir, DIRECTORY_SEPARATOR ) . '/lib.php' ) ) {
	fwrite( STDERR, "REFUSED: canonical disposable E2E helpers are unavailable.\n" );
	exit( 2 );
}
require_once rtrim( $source_e2e_dir, DIRECTORY_SEPARATOR ) . '/lib.php';

global $wpdb;
$u = get_option( 'e2e_users', array() );
$p = $wpdb->prefix . 'stock_';
$failed = 0;
$check = static function ( $label, $ok, $detail = '' ) use ( &$failed ) {
	echo ( $ok ? 'PASS ' : 'FAIL ' ) . $label . ( '' !== (string) $detail ? ' — ' . $detail : '' ) . PHP_EOL;
	if ( ! $ok ) { ++$failed; }
};
$must = static function ( $label, $response ) {
	if ( ! is_array( $response ) || ! in_array( (int) ( $response[0] ?? 0 ), array( 200, 201 ), true ) ) {
		fwrite( STDERR, 'FAIL setup ' . $label . ': ' . wp_json_encode( $response ) . PHP_EOL );
		exit( 1 );
	}
	return $response[1];
};
$key = static function () {
	return strtolower( str_replace( '-', '', wp_generate_uuid4() ) );
};
$eq = static function ( $actual, $expected ) {
	try {
		return Stockland_Money::minor( $actual ) === Stockland_Money::minor( $expected );
	} catch ( Throwable $error ) {
		return false;
	}
};
$run = strtoupper( substr( str_replace( '-', '', wp_generate_uuid4() ), 0, 10 ) );
$sku = 'WHOLESALE-PRECISION-' . $run;
$today = current_time( 'Y-m-d' );
$central = (int) Stockland_DB::get_location_id( 'Central Warehouse' );
$owner_rows = Stockland_DB::read_results(
	$wpdb->prepare(
		"SELECT wp_user_id FROM %i WHERE role='owner' AND is_active=1 ORDER BY id ASC",
		Stockland_DB::table( 'users' )
	),
	ARRAY_A
);
$owner_id = 0;
$approver_id = (int) ( $u['ow2'] ?? 0 );
foreach ( (array) $owner_rows as $owner_row ) {
	$candidate = (int) ( $owner_row['wp_user_id'] ?? 0 );
	if ( $candidate > 0 && $candidate !== $approver_id ) { $owner_id = $candidate; break; }
}
$management_id = (int) ( $u['mg'] ?? 0 );
$warehouse_manager_id = (int) ( $u['wm'] ?? 0 );
if ( ! $owner_id || ! $approver_id || ! $management_id || ! $warehouse_manager_id || ! $central ) {
	fwrite( STDERR, "FAIL: synthetic Owner, second Owner, Management, Warehouse Manager or Central Warehouse fixture is missing.\n" );
	exit( 1 );
}
$check( 'synthetic test users have distinct Owner/Management/Warehouse Manager authority', $owner_id !== $approver_id && $management_id !== $owner_id && $warehouse_manager_id !== $owner_id );

$product = $must(
	'Product Master create',
	call(
		'POST',
		'/products',
		array(
			'sku' => $sku,
			'product_name' => 'Wholesale Precision E2E ' . $run,
			'category' => 'E2E',
			'unit' => 'PCS',
			'product_type' => 'SIMPLE',
			'purchase_cost' => '10.00',
			'retail_price' => '30.00',
			'wholesale_price' => '20.00',
			'branch_reorder_level' => 0,
			'central_reorder_level' => 0,
		),
		$management_id
	)
);
$product_row = Stockland_DB::get_product( $sku );
$check( 'dedicated synthetic wholesale SKU is stockable and has a variant identity', is_array( $product_row ) && ! empty( $product_row['variant_id'] ) && $eq( $product_row['wholesale_price'], '20.00' ) );

$supplier_code = 'WHP' . $run;
$must(
	'Supplier create',
	call( 'POST', '/accounting/suppliers', array( 'supplier_code' => $supplier_code, 'supplier_name' => 'Wholesale Precision Supplier ' . $run, 'opening_balance' => '0.00' ), $management_id )
);
$supplier_id = (int) Stockland_DB::read_var(
	$wpdb->prepare( 'SELECT id FROM %i WHERE supplier_code=%s ORDER BY id DESC LIMIT 1', Stockland_DB::table( 'suppliers' ), $supplier_code )
);
if ( $supplier_id <= 0 ) {
	fwrite( STDERR, "FAIL: the synthetic wholesale test supplier was not persisted.\n" );
	exit( 1 );
}
$po = $must(
	'PO create',
	call(
		'POST',
		'/accounting/purchase-orders',
		array(
			'supplier_id' => $supplier_id,
			'order_date' => $today,
			'request_key' => wp_generate_uuid4(),
			'lines' => array( array( 'sku' => $sku, 'quantity' => '20.00', 'unit_cost' => '10.00', 'tax_rate' => 0.15 ) ),
		),
		$management_id
	)
);
$po_id = (int) ( $po['id'] ?? 0 );
if ( $po_id <= 0 ) {
	fwrite( STDERR, 'FAIL: the synthetic wholesale test PO did not return an ID: ' . wp_json_encode( $po ) . PHP_EOL );
	exit( 1 );
}

$draft_edit_payload = array(
	'supplier_id' => $supplier_id,
	'order_date' => $today,
	'expected_date' => $today,
	'notes' => 'Management draft correction ' . $run,
	'lines' => array( array( 'sku' => $sku, 'quantity' => '20.00', 'unit_cost' => '12.50', 'tax_rate' => 0.15 ) ),
);
$draft_edit = call( 'POST', '/accounting/purchase-orders/' . $po_id . '/edit', $draft_edit_payload, $management_id );
$check(
	'Management creator edits its own unsubmitted DRAFT PO',
	200 === (int) $draft_edit[0] && true === ( $draft_edit[1]['updated'] ?? false ) && 'DRAFT' === ( $draft_edit[1]['status'] ?? '' ),
	'HTTP ' . (int) $draft_edit[0] . ' ' . wp_json_encode( $draft_edit[1] )
);
$draft_header = Stockland_DB::read_row(
	$wpdb->prepare( 'SELECT * FROM %i WHERE id=%d', Stockland_DB::table( 'purchase_orders' ), $po_id ),
	ARRAY_A
);
$draft_line = Stockland_DB::read_row(
	$wpdb->prepare( 'SELECT * FROM %i WHERE po_id=%d AND sku=%s ORDER BY id DESC LIMIT 1', Stockland_DB::table( 'purchase_order_items' ), $po_id, $sku ),
	ARRAY_A
);
$check(
	'DRAFT PO edit recalculates subtotal, VAT and total with exact money arithmetic',
	is_array( $draft_header )
	&& is_array( $draft_line )
	&& $eq( $draft_header['subtotal'], '250.00' )
	&& $eq( $draft_header['tax_amount'], '37.50' )
	&& $eq( $draft_header['total_amount'], '287.50' )
	&& $eq( $draft_line['unit_cost'], '12.50' )
	&& $eq( $draft_line['quantity_ordered'], '20.00' )
);
$owner_edit_attempt = call( 'POST', '/accounting/purchase-orders/' . $po_id . '/edit', $draft_edit_payload, $owner_id );
$check( 'Owner cannot take over Management creator-only DRAFT PO editing', 403 === (int) $owner_edit_attempt[0], 'HTTP ' . (int) $owner_edit_attempt[0] );
$po_number = (string) ( $draft_header['po_number'] ?? '' );
$po_header_audit = (int) Stockland_DB::read_var(
	$wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE action='PO_DRAFT_EDIT' AND reference=%s", Stockland_DB::table( 'audit_logs' ), $po_number )
);
$po_line_audit = (int) Stockland_DB::read_var(
	$wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE action='PO_DRAFT_LINE_EDIT' AND reference=%s", Stockland_DB::table( 'audit_logs' ), $po_number )
);
$check( 'DRAFT PO header and changed line each append to the audit chain', $po_header_audit >= 1 && $po_line_audit >= 1, 'header=' . $po_header_audit . ' line=' . $po_line_audit );

$must( 'PO submit', call( 'POST', '/accounting/purchase-orders/' . $po_id . '/status', array( 'status' => 'SUBMITTED' ), $management_id ) );
$must( 'separate Owner approval', call( 'POST', '/accounting/purchase-orders/' . $po_id . '/status', array( 'status' => 'OWNER_APPROVED' ), $approver_id ) );
$item_id = (int) Stockland_DB::read_var(
	$wpdb->prepare( 'SELECT id FROM %i WHERE po_id=%d AND sku=%s ORDER BY id DESC LIMIT 1', Stockland_DB::table( 'purchase_order_items' ), $po_id, $sku )
);
if ( $item_id <= 0 ) {
	fwrite( STDERR, "FAIL: the synthetic wholesale PO item was not persisted.\n" );
	exit( 1 );
}
$must(
	'Warehouse Manager receives 20 units into Central Warehouse',
	call(
		'POST',
		'/accounting/purchase-orders/' . $po_id . '/receive',
		array( 'receipt_date' => $today, 'request_key' => wp_generate_uuid4(), 'lines' => array( array( 'po_item_id' => $item_id, 'quantity' => '20.00' ) ) ),
		$warehouse_manager_id
	)
);

$after_receipt_edit = call( 'POST', '/accounting/purchase-orders/' . $po_id . '/edit', $draft_edit_payload, $management_id );
$received_line = Stockland_DB::read_row(
	$wpdb->prepare( 'SELECT * FROM %i WHERE po_id=%d AND sku=%s ORDER BY id DESC LIMIT 1', Stockland_DB::table( 'purchase_order_items' ), $po_id, $sku ),
	ARRAY_A
);
$received_header = Stockland_DB::read_row(
	$wpdb->prepare( 'SELECT * FROM %i WHERE id=%d', Stockland_DB::table( 'purchase_orders' ), $po_id ),
	ARRAY_A
);
$check(
	'Creator cannot edit an approved/received PO after warehouse receipt',
	409 === (int) $after_receipt_edit[0]
	&& is_array( $received_line )
	&& is_array( $received_header )
	&& $eq( $received_line['unit_cost'], '12.50' )
	&& $eq( $received_line['quantity_received'], '20.00' )
	&& $eq( $received_header['total_amount'], '287.50' ),
	'HTTP ' . (int) $after_receipt_edit[0] . ' ' . wp_json_encode( $after_receipt_edit[1] )
);

$invoice_number = 'WHP-AP-' . $run;
$pending_invoice = call(
	'POST',
	'/accounting/supplier-invoices',
	array(
		'supplier_id' => $supplier_id,
		'po_id' => $po_id,
		'invoice_number' => $invoice_number,
		'invoice_date' => $today,
		'due_date' => $today,
		'notes' => 'Generated from received approved PO',
		'lines' => array(),
	),
	$management_id
);
$pending_invoice_id = (int) ( $pending_invoice[1]['id'] ?? 0 );
$pending_invoice_row = $pending_invoice_id > 0 ? Stockland_DB::read_row(
	$wpdb->prepare( 'SELECT * FROM %i WHERE id=%d', Stockland_DB::table( 'supplier_invoices' ), $pending_invoice_id ),
	ARRAY_A
) : null;
$pending_invoice_line = $pending_invoice_id > 0 ? Stockland_DB::read_row(
	$wpdb->prepare( 'SELECT * FROM %i WHERE invoice_id=%d ORDER BY id DESC LIMIT 1', Stockland_DB::table( 'supplier_invoice_items' ), $pending_invoice_id ),
	ARRAY_A
) : null;
$check(
	'Management creates a PENDING supplier invoice with server-derived received PO totals',
	200 === (int) $pending_invoice[0]
	&& is_array( $pending_invoice_row )
	&& is_array( $pending_invoice_line )
	&& 'PENDING' === (string) $pending_invoice_row['status']
	&& $eq( $pending_invoice_row['subtotal'], '250.00' )
	&& $eq( $pending_invoice_row['tax_amount'], '37.50' )
	&& $eq( $pending_invoice_row['total_amount'], '287.50' )
	&& $eq( $pending_invoice_line['quantity'], '20.00' )
	&& $eq( $pending_invoice_line['unit_cost'], '12.50' ),
	'HTTP ' . (int) $pending_invoice[0] . ' ' . wp_json_encode( $pending_invoice[1] )
);

$edited_invoice_number = $invoice_number . '-CORRECTED';
$pending_invoice_edit = call(
	'POST',
	'/accounting/supplier-invoices/' . $pending_invoice_id . '/edit',
	array(
		'invoice_number' => $edited_invoice_number,
		'invoice_date' => $today,
		'due_date' => $today,
		'notes' => 'Reference corrected before Owner approval',
		'total_amount' => '999999.99',
		'lines' => array( array( 'quantity' => '1.00', 'unit_cost' => '1.00', 'line_total' => '1.00' ) ),
	),
	$management_id
);
$edited_invoice_row = Stockland_DB::read_row(
	$wpdb->prepare( 'SELECT * FROM %i WHERE id=%d', Stockland_DB::table( 'supplier_invoices' ), $pending_invoice_id ),
	ARRAY_A
);
$edited_invoice_line = Stockland_DB::read_row(
	$wpdb->prepare( 'SELECT * FROM %i WHERE invoice_id=%d ORDER BY id DESC LIMIT 1', Stockland_DB::table( 'supplier_invoice_items' ), $pending_invoice_id ),
	ARRAY_A
);
$check(
	'Management edits only PENDING supplier-invoice header metadata; supplied amount/line tampering is ignored',
	200 === (int) $pending_invoice_edit[0]
	&& true === ( $pending_invoice_edit[1]['updated'] ?? false )
	&& is_array( $edited_invoice_row )
	&& is_array( $edited_invoice_line )
	&& $edited_invoice_row['invoice_number'] === $edited_invoice_number
	&& 'PENDING' === (string) $edited_invoice_row['status']
	&& $eq( $edited_invoice_row['total_amount'], '287.50' )
	&& $eq( $edited_invoice_line['quantity'], '20.00' )
	&& $eq( $edited_invoice_line['unit_cost'], '12.50' )
	&& $eq( $edited_invoice_line['line_total'], '287.50' ),
	'HTTP ' . (int) $pending_invoice_edit[0] . ' ' . wp_json_encode( $pending_invoice_edit[1] )
);
$warehouse_invoice_edit = call(
	'POST',
	'/accounting/supplier-invoices/' . $pending_invoice_id . '/edit',
	array( 'invoice_number' => $edited_invoice_number . '-UNAUTH', 'invoice_date' => $today ),
	$warehouse_manager_id
);
$check( 'Warehouse Manager cannot edit Management PENDING supplier-invoice metadata', 403 === (int) $warehouse_invoice_edit[0], 'HTTP ' . (int) $warehouse_invoice_edit[0] );
$invoice_edit_audit = (int) Stockland_DB::read_var(
	$wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE action='SUPPLIER_INVOICE_DRAFT_EDIT' AND reference=%s", Stockland_DB::table( 'audit_logs' ), 'AP' . $pending_invoice_id )
);
$invoice_journals = (int) Stockland_DB::read_var(
	$wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE source_type='SUPPLIER_INVOICE' AND source_id=%s", Stockland_DB::table( 'gl_journals' ), (string) $pending_invoice_id )
);
$check(
	'PENDING invoice correction is audited without posting a journal',
	$invoice_edit_audit >= 1 && 0 === $invoice_journals
);

$customer_code = 'WHC' . $run;
$customer = $must(
	'Customer Master create',
	call(
		'POST',
		'/accounting/customers',
		array( 'customer_code' => $customer_code, 'customer_name' => 'Wholesale Precision Buyer ' . $run, 'customer_type' => 'WHOLESALE', 'credit_limit' => '0.00', 'opening_balance' => '0.00' ),
		$management_id
	)
);
$customer_id = (int) ( $customer['id'] ?? 0 );
if ( $customer_id <= 0 ) {
	fwrite( STDERR, 'FAIL: Customer Master did not return an id: ' . wp_json_encode( $customer ) . PHP_EOL );
	exit( 1 );
}
$customer_row = Stockland_DB::read_row( $wpdb->prepare( 'SELECT * FROM %i WHERE id=%d', Stockland_DB::table( 'customers' ), $customer_id ), ARRAY_A );
$check( 'wholesale test buyer is a persisted Customer Master account', is_array( $customer_row ) && (string) $customer_row['customer_code'] === $customer_code );

$before_stock = (float) Stockland_DB::get_available_stock( $central, $sku );
$check( 'test fixture has exactly 20.00 saleable Central Warehouse units', abs( $before_stock - 20.0 ) < 0.00001, (string) $before_stock );

$before_wholesale = (int) Stockland_DB::read_var( $wpdb->prepare( 'SELECT COUNT(*) FROM %i WHERE sku=%s', Stockland_DB::table( 'wholesale_sales' ), $sku ) );
$before_ledger = (int) Stockland_DB::read_var( $wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE sku=%s AND movement_type='WHOLESALE_SALE'", Stockland_DB::table( 'transactions' ), $sku ) );
$before_journals = (int) Stockland_DB::read_var( $wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE source_type='WHOLESALE_SALE'", Stockland_DB::table( 'gl_journals' ) ) );

$non_owner = call( 'GET', '/wholesale/surplus-advice', array(), $management_id, array( 'sku' => $sku ) );
$check( 'wholesale surplus advice is restricted to the active Stockland Owner', 403 === (int) $non_owner[0], 'HTTP ' . (int) $non_owner[0] );
$advice = call( 'GET', '/wholesale/surplus-advice', array(), $owner_id, array( 'sku' => $sku ) );
$advice_row = $advice[1]['rows'][0] ?? array();
$check( 'Owner surplus advice returns a read-only live SKU calculation', 200 === (int) $advice[0] && ! empty( $advice[1]['read_only'] ) && abs( (float) ( $advice_row['wholesale_surplus_qty'] ?? -1 ) - 20.0 ) < 0.00001 );
$check(
	'surplus advice creates no order, stock movement or PLEDGER/GL journal',
	$before_wholesale === (int) Stockland_DB::read_var( $wpdb->prepare( 'SELECT COUNT(*) FROM %i WHERE sku=%s', Stockland_DB::table( 'wholesale_sales' ), $sku ) )
	&& $before_ledger === (int) Stockland_DB::read_var( $wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE sku=%s AND movement_type='WHOLESALE_SALE'", Stockland_DB::table( 'transactions' ), $sku ) )
	&& $before_journals === (int) Stockland_DB::read_var( $wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE source_type='WHOLESALE_SALE'", Stockland_DB::table( 'gl_journals' ) ) )
);

$invalid = call(
	'POST',
	'/wholesale',
	array(
		'sku' => $sku,
		'customer' => (string) $customer_row['customer_name'],
		'customer_id' => $customer_id,
		'request_key' => wp_generate_uuid4(),
		'quantity' => '1.001',
		'price' => '20.00',
		'sale_date' => $today,
	),
	$owner_id
);
$check( 'three-decimal wholesale quantity is rejected before any transaction', 400 === (int) $invalid[0], 'HTTP ' . (int) $invalid[0] . ' ' . wp_json_encode( $invalid[1] ) );
$after_invalid_wholesale = (int) Stockland_DB::read_var( $wpdb->prepare( 'SELECT COUNT(*) FROM %i WHERE sku=%s', Stockland_DB::table( 'wholesale_sales' ), $sku ) );
$after_invalid_ledger = (int) Stockland_DB::read_var( $wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE sku=%s AND movement_type='WHOLESALE_SALE'", Stockland_DB::table( 'transactions' ), $sku ) );
$after_invalid_journals = (int) Stockland_DB::read_var( $wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE source_type='WHOLESALE_SALE'", Stockland_DB::table( 'gl_journals' ) ) );
$check( 'rejected over-precision creates no order, stock movement or journal', $before_wholesale === $after_invalid_wholesale && $before_ledger === $after_invalid_ledger && $before_journals === $after_invalid_journals && abs( (float) Stockland_DB::get_available_stock( $central, $sku ) - 20.0 ) < 0.00001 );

$valid_request_key = wp_generate_uuid4();
$valid_payload = array(
	'sku' => $sku,
	'customer' => (string) $customer_row['customer_name'],
	'customer_id' => $customer_id,
	'request_key' => $valid_request_key,
	'quantity' => '1.25',
	'price' => '20.00',
	'sale_date' => $today,
);
$valid = $must(
	'valid 1.25-unit wholesale sale creates an unpaid AR invoice',
	call( 'POST', '/wholesale', $valid_payload, $owner_id )
);
$sale_id = sanitize_text_field( (string) ( $valid['sale_id'] ?? '' ) );
$sale = Stockland_DB::read_row( $wpdb->prepare( 'SELECT * FROM %i WHERE sale_id=%s AND sku=%s LIMIT 1', Stockland_DB::table( 'wholesale_sales' ), $sale_id, $sku ), ARRAY_A );
$movement = Stockland_DB::read_row(
	$wpdb->prepare(
		"SELECT quantity_signed FROM %i WHERE sku=%s AND movement_type='WHOLESALE_SALE' AND reference_type='wholesale_sale' AND reference_id=%s LIMIT 1",
		Stockland_DB::table( 'transactions' ),
		$sku,
		$sale_id
	),
	ARRAY_A
);
$after_stock = (float) Stockland_DB::get_available_stock( $central, $sku );
$base_gross = Stockland_Money::multiply( '1.25', '20.00' );
$vat_rate = Stockland_DB::get_vat_rate();
if ( 'INCLUSIVE' === Stockland_DB::get_vat_basis() ) {
	$expected_vat = Stockland_Money::inclusive_tax( $base_gross, $vat_rate );
	$expected_net = Stockland_Money::subtract( $base_gross, $expected_vat );
	$expected_gross = $base_gross;
} else {
	$expected_vat = Stockland_Money::percentage( $base_gross, $vat_rate );
	$expected_net = $base_gross;
	$expected_gross = Stockland_Money::add( $base_gross, $expected_vat );
}
$expected_cogs = Stockland_Money::multiply( '1.25', '10.00' );
$expected_profit = Stockland_Money::subtract( $expected_net, $expected_cogs );

$check( 'valid two-decimal sale records exactly 1.25 units in the order', is_array( $sale ) && abs( (float) $sale['quantity'] - 1.25 ) < 0.00001 );
$sale_payment_marker = absint( $valid['payment_id'] ?? 0 );
$check( 'wholesale sale remains UNPAID until a separate Finance receipt is approved', is_array( $sale ) && 'UNPAID' === strtoupper( (string) $sale['payment_status'] ) && 'UNPAID' === strtoupper( (string) ( $valid['payment_status'] ?? '' ) ) && 0 === $sale_payment_marker );
$invoice_id = (int) ( $valid['invoice_id'] ?? 0 );
$invoice = Stockland_DB::read_row(
	$wpdb->prepare( "SELECT * FROM %i WHERE id=%d AND customer_id=%d AND source_type='WHOLESALE_SALE' AND source_id=%s AND status='POSTED' LIMIT 1", Stockland_DB::table( 'customer_invoices' ), $invoice_id, $customer_id, $sale_id ),
	ARRAY_A
);
$check( 'wholesale sale creates exactly one posted Customer Master AR invoice', is_array( $invoice ) && $eq( $invoice['total_amount'], $expected_gross ) && $eq( $invoice['subtotal'], $expected_net ) && $eq( $invoice['tax_amount'], $expected_vat ) );
$initial_allocated = Stockland_DB::read_var(
	$wpdb->prepare( "SELECT COALESCE(SUM(amount),0) FROM %i WHERE invoice_type='AR' AND invoice_id=%d", Stockland_DB::table( 'payment_allocations' ), $invoice_id )
);
$check( 'unapproved wholesale invoice begins with its full amount outstanding', $eq( $initial_allocated, '0.00' ) && $eq( $valid['outstanding_amount'] ?? '-1', $expected_gross ) );

$check( 'stock ledger records the exact matching -1.25-unit movement', is_array( $movement ) && abs( (float) $movement['quantity_signed'] + 1.25 ) < 0.00001 );
$check( 'Central Warehouse available quantity decreases from 20.00 to 18.75', abs( $after_stock - 18.75 ) < 0.00001, (string) $after_stock );

$check(
	'wholesale gross, VAT, net sales, COGS and gross profit match exact decimal arithmetic',
	is_array( $sale )
	&& $eq( $sale['sales_value'], $expected_gross )
	&& $eq( $sale['vat_amount'], $expected_vat )
	&& $eq( $sale['net_sales_excl_vat'], $expected_net )
	&& $eq( $sale['cogs'], $expected_cogs )
	&& $eq( $sale['gross_profit'], $expected_profit ),
	wp_json_encode( $sale )
);
$journal = Stockland_DB::read_row(
	$wpdb->prepare( "SELECT * FROM %i WHERE source_type='WHOLESALE_SALE' AND source_id=%s AND status='POSTED' LIMIT 1", Stockland_DB::table( 'gl_journals' ), $sale_id ),
	ARRAY_A
);
$gl_totals = Stockland_DB::read_row(
	$wpdb->prepare( "SELECT COALESCE(SUM(debit),0) debit_total,COALESCE(SUM(credit),0) credit_total FROM %i WHERE journal_id=%d", Stockland_DB::table( 'gl_lines' ), (int) ( $journal['id'] ?? 0 ) ),
	ARRAY_A
);
$check( 'wholesale PLEDGER/GL journal posts and debits equal credits', is_array( $journal ) && is_array( $gl_totals ) && $eq( $gl_totals['debit_total'], $gl_totals['credit_total'] ) && $eq( $gl_totals['debit_total'], Stockland_Money::add( $expected_gross, $expected_cogs ) ) );
$check( 'wholesale AR debit, revenue, VAT and inventory relief are represented in the journal', is_array( $journal ) && (int) Stockland_DB::read_var( $wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE journal_id=%d AND account_code='1100' AND debit=%s AND customer_id=%d", Stockland_DB::table( 'gl_lines' ), (int) $journal['id'], $expected_gross, $customer_id ) ) === 1 && (int) Stockland_DB::read_var( $wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE journal_id=%d AND account_code='4100' AND credit=%s", Stockland_DB::table( 'gl_lines' ), (int) $journal['id'], $expected_net ) ) === 1 && (int) Stockland_DB::read_var( $wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE journal_id=%d AND account_code='2100' AND credit=%s", Stockland_DB::table( 'gl_lines' ), (int) $journal['id'], $expected_vat ) ) === 1 && (int) Stockland_DB::read_var( $wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE journal_id=%d AND account_code='1200' AND credit=%s", Stockland_DB::table( 'gl_lines' ), (int) $journal['id'], $expected_cogs ) ) === 1 );

// Customer collections use the existing Management -> independent Owner approval workflow.
$payment_request_key = wp_generate_uuid4();
$payment_payload = array(
	'payment_type' => 'CUSTOMER',
	'customer_id' => $customer_id,
	'payment_date' => $today,
	'amount' => '5.00',
	'method' => 'BANK',
	'request_key' => $payment_request_key,
	'reference' => 'Wholesale sale ' . $sale_id,
	'notes' => 'Partial collection for wholesale invoice ' . $invoice_id,
	'allocations' => array( array( 'invoice_id' => $invoice_id, 'amount' => '5.00' ) ),
);
$owner_payment_attempt = call( 'POST', '/accounting/payments', $payment_payload, $owner_id );
$check(
	'Owner cannot bypass Management maker authority when submitting a customer receipt',
	403 === (int) $owner_payment_attempt[0]
	&& 0 === (int) Stockland_DB::read_var( $wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE customer_id=%d AND payment_type='CUSTOMER' AND reference=%s", Stockland_DB::table( 'payments' ), $customer_id, 'Wholesale sale ' . $sale_id ) )
);
$payment_submission = $must(
	'Management submits a 5.00 Bank collection for the AR invoice',
	call( 'POST', '/accounting/payments', $payment_payload, $management_id )
);
$payment_id = (int) ( $payment_submission['id'] ?? 0 );
$pending_payment = Stockland_DB::read_row(
	$wpdb->prepare( "SELECT * FROM %i WHERE id=%d AND customer_id=%d AND payment_type='CUSTOMER' LIMIT 1", Stockland_DB::table( 'payments' ), $payment_id, $customer_id ),
	ARRAY_A
);
$pending_sale = Stockland_DB::read_row(
	$wpdb->prepare( 'SELECT payment_status FROM %i WHERE sale_id=%s LIMIT 1', Stockland_DB::table( 'wholesale_sales' ), $sale_id ),
	ARRAY_A
);
$pending_journals = (int) Stockland_DB::read_var(
	$wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE source_type='PAYMENT' AND source_id=%s", Stockland_DB::table( 'gl_journals' ), (string) $payment_id )
);
$check(
	'Management payment is PENDING, allocated, unposted and does not reduce Wholesale AR',
	$payment_id > 0
	&& is_array( $pending_payment )
	&& 'PENDING' === strtoupper( (string) $pending_payment['status'] )
	&& (int) $pending_payment['created_by'] === $management_id
	&& 1 === (int) Stockland_DB::read_var( $wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE payment_id=%d AND invoice_type='AR' AND invoice_id=%d AND amount=%s", Stockland_DB::table( 'payment_allocations' ), $payment_id, $invoice_id, '5.00' ) )
	&& 0 === $pending_journals
	&& 'UNPAID' === strtoupper( (string) ( $pending_sale['payment_status'] ?? '' ) )
);
$approval = call(
	'POST',
	'/accounting/payments/' . $payment_id . '/status',
	array( 'action' => 'APPROVE' ),
	$owner_id
);
$check( 'a different Stockland Owner approves the Management-submitted payment', 200 === (int) $approval[0], 'HTTP ' . (int) $approval[0] . ' ' . wp_json_encode( $approval[1] ) );
$payment = Stockland_DB::read_row(
	$wpdb->prepare( "SELECT * FROM %i WHERE id=%d AND customer_id=%d AND payment_type='CUSTOMER' AND status='POSTED' LIMIT 1", Stockland_DB::table( 'payments' ), $payment_id, $customer_id ),
	ARRAY_A
);
$allocation = Stockland_DB::read_row(
	$wpdb->prepare( "SELECT * FROM %i WHERE payment_id=%d AND invoice_type='AR' AND invoice_id=%d LIMIT 1", Stockland_DB::table( 'payment_allocations' ), $payment_id, $invoice_id ),
	ARRAY_A
);
$allocated_total = Stockland_DB::read_var(
	$wpdb->prepare( "SELECT COALESCE(SUM(a.amount),0) FROM %i a INNER JOIN %i p ON p.id=a.payment_id WHERE a.invoice_type='AR' AND a.invoice_id=%d AND p.status='POSTED'", Stockland_DB::table( 'payment_allocations' ), Stockland_DB::table( 'payments' ), $invoice_id )
);
$expected_outstanding = Stockland_Money::subtract( $expected_gross, '5.00' );
$paid_sale = Stockland_DB::read_row(
	$wpdb->prepare( 'SELECT payment_status FROM %i WHERE sale_id=%s LIMIT 1', Stockland_DB::table( 'wholesale_sales' ), $sale_id ),
	ARRAY_A
);
$check(
	'approved 5.00 Bank collection is posted and allocated to the wholesale AR invoice',
	is_array( $payment ) && 'BANK' === strtoupper( (string) $payment['method'] ) && $eq( $payment['amount'], '5.00' ) && is_array( $allocation ) && $eq( $allocation['amount'], '5.00' )
);
$check(
	'posted allocation synchronizes wholesale status to PARTIAL and reduces AR outstanding',
	$eq( $allocated_total, '5.00' )
	&& $eq( Stockland_Money::subtract( $invoice['total_amount'], $allocated_total ), $expected_outstanding )
	&& 'PARTIAL' === strtoupper( (string) ( $paid_sale['payment_status'] ?? '' ) )
);
$payment_journal = Stockland_DB::read_row(
	$wpdb->prepare( "SELECT * FROM %i WHERE source_type='PAYMENT' AND source_id=%s AND status='POSTED' LIMIT 1", Stockland_DB::table( 'gl_journals' ), (string) $payment_id ),
	ARRAY_A
);
$payment_gl = Stockland_DB::read_row(
	$wpdb->prepare( "SELECT COALESCE(SUM(debit),0) debit_total,COALESCE(SUM(credit),0) credit_total FROM %i WHERE journal_id=%d", Stockland_DB::table( 'gl_lines' ), (int) ( $payment_journal['id'] ?? 0 ) ),
	ARRAY_A
);
$check(
	'approved partial collection posts a separate balanced Bank-to-AR payment journal',
	is_array( $payment_journal )
	&& is_array( $payment_gl )
	&& $eq( $payment_gl['debit_total'], '5.00' )
	&& $eq( $payment_gl['credit_total'], '5.00' )
	&& 1 === (int) Stockland_DB::read_var( $wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE journal_id=%d AND account_code='1010' AND debit=%s AND customer_id=%d", Stockland_DB::table( 'gl_lines' ), (int) $payment_journal['id'], '5.00', $customer_id ) )
	&& 1 === (int) Stockland_DB::read_var( $wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE journal_id=%d AND account_code='1100' AND credit=%s AND customer_id=%d", Stockland_DB::table( 'gl_lines' ), (int) $payment_journal['id'], '5.00', $customer_id ) )
);
$payment_replay = call( 'POST', '/accounting/payments', $payment_payload, $management_id );
$check(
	'retrying the same Finance payment request returns the original payment',
	200 === (int) $payment_replay[0]
	&& ! empty( $payment_replay[1]['replayed'] )
	&& (int) ( $payment_replay[1]['id'] ?? 0 ) === $payment_id
);
$payment_count_after_replay = (int) Stockland_DB::read_var(
	$wpdb->prepare( 'SELECT COUNT(*) FROM %i WHERE id=%d AND customer_id=%d', Stockland_DB::table( 'payments' ), $payment_id, $customer_id )
);
$payment_journal_count_after_replay = (int) Stockland_DB::read_var(
	$wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE source_type='PAYMENT' AND source_id=%s", Stockland_DB::table( 'gl_journals' ), (string) $payment_id )
);
$check(
	'Finance payment idempotent replay creates no duplicate payment or PLEDGER/GL journal',
	1 === $payment_count_after_replay && 1 === $payment_journal_count_after_replay
);
$replayed = call( 'POST', '/wholesale', $valid_payload, $owner_id );
$check( 'retrying the same request key returns the original sale without a second post', 200 === (int) $replayed[0] && ! empty( $replayed[1]['replayed'] ) && (string) ( $replayed[1]['sale_id'] ?? '' ) === $sale_id && (int) ( $replayed[1]['invoice_id'] ?? 0 ) === $invoice_id && 0 === (int) ( $replayed[1]['payment_id'] ?? -1 ) );
$replay_sale_count = (int) Stockland_DB::read_var( $wpdb->prepare( 'SELECT COUNT(*) FROM %i WHERE sku=%s', Stockland_DB::table( 'wholesale_sales' ), $sku ) );
$replay_movement_count = (int) Stockland_DB::read_var( $wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE sku=%s AND movement_type='WHOLESALE_SALE'", Stockland_DB::table( 'transactions' ), $sku ) );
$replay_invoice_count = (int) Stockland_DB::read_var( $wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE source_type='WHOLESALE_SALE' AND source_id=%s", Stockland_DB::table( 'customer_invoices' ), $sale_id ) );
$replay_payment_count = (int) Stockland_DB::read_var( $wpdb->prepare( "SELECT COUNT(*) FROM %i WHERE id=%d AND customer_id=%d", Stockland_DB::table( 'payments' ), $payment_id, $customer_id ) );
$check( 'idempotent retry leaves exactly one sale, movement, AR invoice and independently approved collection', 1 === $replay_sale_count && 1 === $replay_movement_count && 1 === $replay_invoice_count && 1 === $replay_payment_count && abs( (float) Stockland_DB::get_available_stock( $central, $sku ) - 18.75 ) < 0.00001 );
$conflict_payload = $valid_payload;
$conflict_payload['quantity'] = '1.24';
$conflict = call( 'POST', '/wholesale', $conflict_payload, $owner_id );
$check( 'reusing a wholesale request key with different sale details is rejected', 409 === (int) $conflict[0] && 'wholesale_request_key_conflict' === (string) ( $conflict[1]['code'] ?? '' ) && abs( (float) Stockland_DB::get_available_stock( $central, $sku ) - 18.75 ) < 0.00001 );

wp_set_current_user( 0 );
if ( $failed ) {
	fwrite( STDERR, 'STOCKLAND WHOLESALE PRECISION E2E FAILED: ' . $failed . ' assertion(s).' . PHP_EOL );
	exit( 1 );
}
echo "STOCKLAND WHOLESALE PRECISION AND PLEDGER E2E PASS" . PHP_EOL;

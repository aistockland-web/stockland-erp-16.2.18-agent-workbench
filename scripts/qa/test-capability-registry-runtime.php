<?php
/**
 * Runtime tests for Stockland's packaged agent capability input contracts.
 *
 * @package Stockland_ERP
 */

define( 'ABSPATH', __DIR__ . '/' );
define( 'STOCKLAND_PLUGIN_DIR', sys_get_temp_dir() . '/stockland-capability-registry-fixture' );

function add_action() { // phpcs:ignore WordPress.NamingConventions.PrefixAllGlobals.NonPrefixedFunctionFound
    return null;
}
function add_filter() { // phpcs:ignore WordPress.NamingConventions.PrefixAllGlobals.NonPrefixedFunctionFound
    return null;
}
function trailingslashit( $value ) { // phpcs:ignore WordPress.NamingConventions.PrefixAllGlobals.NonPrefixedFunctionFound
    return rtrim( (string) $value, '/\\' ) . '/';
}

$root = dirname( __DIR__, 2 );
$registry_dir = STOCKLAND_PLUGIN_DIR . '/includes';
if ( ! is_dir( $registry_dir ) && ! mkdir( $registry_dir, 0775, true ) ) {
    throw new RuntimeException( 'Cannot create capability registry fixture directory.' );
}
$registry_source = $root . '/config/capabilities.json';
if ( ! copy( $registry_source, $registry_dir . '/capabilities.json' ) ) {
    throw new RuntimeException( 'Cannot copy capability registry fixture.' );
}
require_once $root . '/integration/stockland-agent-bridge/class-stockland-agent-gateway.php';
require_once $root . '/integration/stockland-agent-bridge/class-stockland-developer-agent-admin.php';

function require_capability_test( $condition, $message ) { // phpcs:ignore WordPress.NamingConventions.PrefixAllGlobals.NonPrefixedFunctionFound
    if ( ! $condition ) {
        fwrite( STDERR, "FAIL " . $message . "\n" );
        exit( 1 );
    }
    fwrite( STDOUT, "PASS " . $message . "\n" );
}

$reflection = new ReflectionClass( 'Stockland_Agent_Gateway' );
$gateway = $reflection->newInstanceWithoutConstructor();
$schema_method = $reflection->getMethod( 'contract_schema_matches_value' );
$schema_method->setAccessible( true );
$output_method = $reflection->getMethod( 'capability_output_matches_schema' );
$output_method->setAccessible( true );
$registry_method = $reflection->getMethod( 'registered_capability_names' );
$registry_method->setAccessible( true );

$catalog = json_decode( file_get_contents( $registry_source ), true );
require_capability_test( is_array( $catalog ) && 15 === count( $catalog['capabilities'] ?? array() ), 'fifteen typed capability contracts load' );
$names = $registry_method->invoke( $gateway );
sort( $names );
require_capability_test(
    $names === array(
        'stockland_agent_prepare_workflow_brief',
        'stockland_document_search',
        'stockland_inventory_get_stock',
        'stockland_management_dashboard',
        'stockland_pos_get_import_job',
        'stockland_pos_list_import_jobs',
        'stockland_product_search',
        'stockland_purchase_order_get',
        'stockland_purchase_order_prepare_approve',
        'stockland_purchase_order_prepare_create',
        'stockland_purchase_order_prepare_receive',
        'stockland_purchase_order_prepare_submit',
        'stockland_purchase_orders_list',
        'stockland_supplier_search',
    ),
    'registry exposes fourteen server-allow-listed tools; Daily POS preview remains a UI-only action'
);

$admin_reflection = new ReflectionClass( 'Stockland_Developer_Agent_Admin' );
$admin = $admin_reflection->newInstanceWithoutConstructor();
$admin_registry_method = $admin_reflection->getMethod( 'registered_capability_names' );
$admin_names = $admin_registry_method->invoke( $admin );
sort( $admin_names );
require_capability_test(
    $admin_names === $names,
    'Developer Agent discovers registered capabilities through the public gateway accessor'
);

$valid = array(
    'stockland_product_search' => array( 'q' => 'STK-001', 'limit' => 10 ),
    'stockland_inventory_get_stock' => array( 'sku' => 'STK-001', 'location_id' => 3 ),
    'stockland_inventory_get_stock|null' => array( 'sku' => 'STK-001', 'location_id' => null ),
    'stockland_pos_list_import_jobs' => array(),
    'stockland_pos_get_import_job' => array( 'job_id' => 42 ),
    'stockland_management_dashboard' => array(),
    'stockland_document_search' => array( 'query' => 'warehouse stock count', 'limit' => 5 ),
    'stockland_agent_prepare_workflow_brief' => array(
        'domain' => 'inventory',
        'objective' => 'Review low stock for the authorized branch',
        'known_reference' => null,
        'missing_information' => array( 'business date' ),
    ),
    'stockland_supplier_search' => array( 'q' => 'sample supplier' ),
    'stockland_purchase_orders_list' => array( 'status' => null ),
    'stockland_purchase_order_get' => array( 'purchase_order_id' => 42 ),
    'stockland_purchase_order_prepare_create' => array(
        'supplier_id' => 2,
        'order_date' => '2026-12-01',
        'expected_date' => null,
        'notes' => 'Sample PO',
        'lines' => array( array( 'sku' => 'STK-001', 'quantity' => 4, 'unit_cost' => 250, 'tax_rate' => 0.15 ) ),
    ),
    'stockland_purchase_order_prepare_submit' => array( 'purchase_order_id' => 42, 'note' => 'Ready for Owner review' ),
    'stockland_purchase_order_prepare_approve' => array( 'purchase_order_id' => 42, 'note' => 'Reviewed' ),
    'stockland_purchase_order_prepare_receive' => array(
        'purchase_order_id' => 42,
        'receipt_date' => '2026-12-01',
        'notes' => 'Physical receipt',
        'lines' => array( array( 'po_item_id' => 99, 'quantity' => 3 ) ),
    ),
);
$by_name = array();
foreach ( $catalog['capabilities'] as $entry ) {
    $by_name[ $entry['name'] ] = $entry;
}
foreach ( $valid as $key => $payload ) {
    $name = str_replace( '|null', '', $key );
    $matches = $schema_method->invoke( $gateway, $by_name[ $name ]['input_schema'], $payload );
    require_capability_test( true === $matches, 'valid typed input accepted: ' . $key );
}

$invalid = array(
    array( 'stockland_product_search', array( 'q' => '', 'limit' => 10 ) ),
    array( 'stockland_product_search', array( 'q' => 'x', 'limit' => '10' ) ),
    array( 'stockland_product_search', array( 'q' => 'x', 'limit' => 10, 'role' => 'owner' ) ),
    array( 'stockland_inventory_get_stock', array( 'sku' => 'STK-001' ) ),
    array( 'stockland_inventory_get_stock', array( 'sku' => 'STK-001', 'location_id' => '3' ) ),
    array( 'stockland_pos_get_import_job', array( 'job_id' => 0 ) ),
    array( 'stockland_agent_prepare_workflow_brief', array( 'domain' => 'unknown', 'objective' => 'x', 'known_reference' => null, 'missing_information' => array() ) ),
    array( 'stockland_agent_prepare_workflow_brief', array( 'domain' => 'inventory', 'objective' => 'x', 'known_reference' => null, 'missing_information' => array(), 'approval' => true ) ),
    array( 'stockland_document_search', array( 'query' => 'ab', 'limit' => 5 ) ),
    array( 'stockland_document_search', array( 'query' => 'warehouse stock', 'limit' => 11 ) ),
    array( 'stockland_document_search', array( 'query' => 'warehouse stock', 'limit' => 5, 'user_id' => 1 ) ),
    array( 'stockland_supplier_search', array( 'q' => '' ) ),
    array( 'stockland_supplier_search', array( 'q' => 'x', 'role' => 'owner' ) ),
    array( 'stockland_purchase_orders_list', array( 'status' => 42 ) ),
    array( 'stockland_purchase_order_get', array( 'purchase_order_id' => 0 ) ),
    array( 'stockland_purchase_order_prepare_create', array( 'supplier_id' => 2, 'order_date' => '2026-12-01', 'expected_date' => null, 'notes' => '', 'lines' => array() ) ),
    array( 'stockland_purchase_order_prepare_create', array( 'supplier_id' => 2, 'order_date' => '2026-12-01', 'expected_date' => null, 'notes' => '', 'lines' => array( array( 'sku' => 'STK-001', 'quantity' => 0, 'unit_cost' => 1, 'tax_rate' => 0 ) ) ) ),
    array( 'stockland_purchase_order_prepare_submit', array( 'purchase_order_id' => 1 ) ),
    array( 'stockland_purchase_order_prepare_approve', array( 'purchase_order_id' => 1, 'note' => '', 'role' => 'owner' ) ),
    array( 'stockland_purchase_order_prepare_receive', array( 'purchase_order_id' => 1, 'receipt_date' => '2026-12-01', 'notes' => '', 'lines' => array( array( 'po_item_id' => 2, 'quantity' => -1 ) ) ) ),
);
foreach ( $invalid as $case ) {
    list( $name, $payload ) = $case;
    require_capability_test(
        false === $schema_method->invoke( $gateway, $by_name[ $name ]['input_schema'], $payload ),
        'invalid typed input rejected: ' . $name
    );
}

$ui_preview = $by_name['stockland_pos_preview_daily_sales'];
require_capability_test( 'ui_action' === $ui_preview['runtime_binding'], 'Daily POS preview remains a UI action, not a model-callable capability' );
require_capability_test(
    'ui_action' === $ui_preview['runtime_binding'] && ! in_array( $ui_preview['name'], $names, true ),
    'no Daily POS release/commit tool is added to the model allow-list'
);

require_capability_test(
    true === $output_method->invoke( $gateway, 'stockland_product_search', array( array( 'sku' => 'STK-001', 'product_name' => 'Sample tee' ) ) ),
    'typed product search output list accepted'
);
require_capability_test(
    true === $output_method->invoke( $gateway, 'stockland_product_search', array( 'truncated' => true, 'message' => 'Narrow the search', 'preview' => '[]' ) ),
    'bounded output envelope accepted for a large product search'
);
require_capability_test(
    true === $output_method->invoke( $gateway, 'stockland_document_search', array( 'documents' => array( array( 'document_id' => '123e4567-e89b-42d3-a456-426614174000', 'name' => 'stock-count.txt', 'page' => 1, 'score' => 7, 'excerpt' => 'Warehouse stock count' ) ) ) ),
    'typed private document-search output accepted'
);
require_capability_test(
    false === $output_method->invoke( $gateway, 'stockland_document_search', array( 'documents' => array( array( 'document_id' => '123e4567-e89b-42d3-a456-426614174000', 'name' => 'stock-count.txt', 'page' => '1', 'score' => 7, 'excerpt' => 'Warehouse stock count' ) ) ) ),
    'malformed private document-search output rejected'
);
require_capability_test(
    true === $output_method->invoke( $gateway, 'stockland_pos_get_import_job', array( 'job' => array( 'id' => 42 ), 'rows' => array( array( 'row_number' => 1 ) ) ) ),
    'typed Daily POS job result accepted'
);
require_capability_test(
    false === $output_method->invoke( $gateway, 'stockland_pos_get_import_job', array( 'job' => array( 'id' => 42 ), 'rows' => 'not-an-array' ) ),
    'malformed Daily POS job output rejected'
);
require_capability_test(
    true === $output_method->invoke( $gateway, 'stockland_agent_prepare_workflow_brief', array( 'ok' => true, 'draft_id' => 'draft-123', 'status' => 'DRAFT_NOT_POSTED', 'message' => 'Saved' ) ),
    'non-posting workflow draft result accepted'
);

$po_create_receipt = array(
    'ok' => true,
    'requires_confirmation' => true,
    'action_id' => '123e4567-e89b-42d3-a456-426614174000',
    'action_type' => 'CREATE',
    'summary' => 'Create a DRAFT external-supply PO for Central Warehouse.',
    'expires_at' => time() + 600,
    'status' => 'PENDING_CONFIRMATION',
);
require_capability_test(
    true === $output_method->invoke( $gateway, 'stockland_purchase_order_prepare_create', $po_create_receipt ),
    'purchase-order prepare output is a typed confirmation proposal'
);
$invalid_po_output = $po_create_receipt;
unset( $invalid_po_output['action_id'] );
require_capability_test(
    false === $output_method->invoke( $gateway, 'stockland_purchase_order_prepare_create', $invalid_po_output ),
    'purchase-order proposal without an action ID is rejected'
);
require_capability_test(
    'A1' === $by_name['stockland_purchase_order_prepare_receive']['risk'],
    'physical receipt tool requires human confirmation'
);
require_capability_test(
    'ui_action' === $ui_preview['runtime_binding'],
    'Daily POS preview remains a separate UI-only action'
);

echo "CAPABILITY REGISTRY RUNTIME TESTS PASS\n";

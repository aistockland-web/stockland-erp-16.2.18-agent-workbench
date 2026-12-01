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
require_capability_test( is_array( $catalog ) && 7 === count( $catalog['capabilities'] ?? array() ), 'seven existing capability contracts load' );
$names = $registry_method->invoke( $gateway );
sort( $names );
require_capability_test(
    $names === array(
        'stockland_agent_prepare_workflow_brief',
        'stockland_inventory_get_stock',
        'stockland_management_dashboard',
        'stockland_pos_get_import_job',
        'stockland_pos_list_import_jobs',
        'stockland_product_search',
    ),
    'registry exposes only the six model/local tools on the executable allow-list; POS preview remains a UI action'
);

$valid = array(
    'stockland_product_search' => array( 'q' => 'STK-001', 'limit' => 10 ),
    'stockland_inventory_get_stock' => array( 'sku' => 'STK-001', 'location_id' => 3 ),
    'stockland_inventory_get_stock|null' => array( 'sku' => 'STK-001', 'location_id' => null ),
    'stockland_pos_list_import_jobs' => array(),
    'stockland_pos_get_import_job' => array( 'job_id' => 42 ),
    'stockland_management_dashboard' => array(),
    'stockland_agent_prepare_workflow_brief' => array(
        'domain' => 'inventory',
        'objective' => 'Review low stock for the authorized branch',
        'known_reference' => null,
        'missing_information' => array( 'business date' ),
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

echo "CAPABILITY REGISTRY RUNTIME TESTS PASS\n";

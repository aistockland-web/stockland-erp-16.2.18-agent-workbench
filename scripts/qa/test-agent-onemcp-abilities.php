<?php
/**
 * Disposable WordPress integration test for Stockland OneMCP abilities.
 * The OneMCP plugin is not installed in CI; this verifies the native ability
 * registration contract consumed by OneMCP and the underlying ERP permissions.
 *
 * @package Stockland_ERP_QA
 */
$GLOBALS['wpdb'] = $GLOBALS['wpdb'] ?? null;
global $wpdb;

if ( ! defined( 'ABSPATH' ) || ! class_exists( 'Stockland_Agent_OneMCP_Abilities' ) || ! class_exists( 'Stockland_Agent_Gateway' ) ) {
	fwrite( STDERR, "FAIL: Stockland OneMCP abilities and Agent Gateway must be loaded.\n" );
	exit( 1 );
}
function stockland_onemcp_assert( $condition, $message ) {
	if ( ! $condition ) {
		fwrite( STDERR, 'FAIL: ' . $message . PHP_EOL );
		exit( 1 );
	}
	echo 'PASS: ' . $message . PHP_EOL;
}
if ( ! function_exists( 'wp_get_ability' ) || ! function_exists( 'wp_register_ability' ) ) {
	fwrite( STDERR, "FAIL: WordPress Abilities API is required (WordPress 6.9 or newer).\n" );
	exit( 1 );
}
$expected = array(
	'stockland-erp/search-products',
	'stockland-erp/get-stock',
	'stockland-erp/list-pos-import-jobs',
	'stockland-erp/get-pos-import-job',
	'stockland-erp/search-suppliers',
	'stockland-erp/list-purchase-orders',
	'stockland-erp/get-purchase-order',
	'stockland-erp/search-private-documents',
	'stockland-erp/get-management-dashboard',
	'stockland-erp/get-agent-router-status',
	'stockland-erp/save-agent-router-draft',
	'stockland-erp/test-agent-router',
	'stockland-erp/activate-agent-router',
	'stockland-erp/disable-agent-router',
);
foreach ( $expected as $name ) {
	$ability = wp_get_ability( $name );
	stockland_onemcp_assert( is_object( $ability ), 'WordPress registers ' . $name );
	$meta = method_exists( $ability, 'get_meta' ) ? (array) $ability->get_meta() : array();
	stockland_onemcp_assert( ! empty( $meta['public'] ) && false === ( $meta['show_in_rest'] ?? null ) && ! empty( $meta['mcp']['public'] ) && 'tool' === ( $meta['mcp']['type'] ?? '' ), $name . ' is exposed to MCP only and keeps the normal REST abilities endpoint closed' );
}
$draft = wp_get_ability( 'stockland-erp/save-agent-router-draft' );
$draft_schema = method_exists( $draft, 'get_input_schema' ) ? (array) $draft->get_input_schema() : array();
$draft_properties = (array) ( $draft_schema['properties'] ?? array() );
stockland_onemcp_assert( ! isset( $draft_properties['api_key'] ) && ! isset( $draft_properties['token'] ), 'the route draft ability cannot receive an API key or token from the AI conversation' );

$owner_id = 0;
if ( class_exists( 'Stockland_DB' ) && class_exists( 'Stockland_Authority' ) ) {
	$owner_id = (int) Stockland_DB::read_var(
		$wpdb->prepare( "SELECT wp_user_id FROM %i WHERE role='owner' AND is_active=1 ORDER BY id DESC LIMIT 1", Stockland_DB::table( 'users' ) )
	);
}
if ( ! $owner_id ) {
	$admins = get_users( array( 'role' => 'administrator', 'number' => 1, 'fields' => 'ID' ) );
	$owner_id = ! empty( $admins ) ? absint( $admins[0] ) : 0;
}
stockland_onemcp_assert( $owner_id > 0, 'synthetic Stockland Owner exists for Owner route configuration checks' );
wp_set_current_user( $owner_id );
$gateway = new Stockland_Agent_Gateway();
$allowed = $gateway->can_invoke_external_ability( array( 'product-master', 'warehouse-inventory' ), 'stockland_product_search' );
stockland_onemcp_assert( true === $allowed, 'the Owner can invoke the Product Master read capability through the same ERP permission gateway' );
$denied_write = $gateway->can_invoke_external_ability( array( 'procurement-receiving' ), 'stockland_purchase_order_prepare_approve' );
stockland_onemcp_assert( is_wp_error( $denied_write ), 'A1 purchase-order proposal/approval actions are not exposed through the A0 OneMCP tool bridge' );

$route_status = wp_get_ability( 'stockland-erp/get-agent-router-status' )->execute( array() );
stockland_onemcp_assert( is_array( $route_status ) && isset( $route_status['routes'], $route_status['configured_agent_count'] ), 'Owner can read the five individual route statuses' );
$route_json = wp_json_encode( $route_status );
stockland_onemcp_assert( false === strpos( $route_json, 'api_key_encrypted' ) && false === strpos( $route_json, 'sk-' ), 'Owner route status never returns encrypted or plaintext provider credentials' );

$subscriber = get_user_by( 'login', 'stockland-onemcp-qa-subscriber' );
if ( ! $subscriber ) {
	$user_id = wp_insert_user( array(
		'user_login' => 'stockland-onemcp-qa-subscriber',
		'user_pass' => wp_generate_password( 32, true, true ),
		'user_email' => 'stockland-onemcp-qa-subscriber@example.invalid',
		'role' => 'subscriber',
	) );
	if ( is_wp_error( $user_id ) ) {
		fwrite( STDERR, "FAIL: unable to create synthetic subscriber.\n" );
		exit( 1 );
	}
	$subscriber = get_user_by( 'id', $user_id );
}
wp_set_current_user( (int) $subscriber->ID );
$owner_route_result = wp_get_ability( 'stockland-erp/get-agent-router-status' )->execute( array() );
stockland_onemcp_assert( is_wp_error( $owner_route_result ), 'a non-Owner WordPress user cannot read specialist router configuration' );
$subscriber_can_search = $gateway->can_invoke_external_ability( array( 'product-master' ), 'stockland_product_search' );
stockland_onemcp_assert( is_wp_error( $subscriber_can_search ), 'a generic WordPress subscriber cannot invoke Stockland ERP abilities without an active ERP profile' );

wp_set_current_user( $owner_id );
echo "PASS: Stockland OneMCP Abilities API integration contracts complete\n";

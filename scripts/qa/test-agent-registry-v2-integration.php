<?php
/**
 * Owner registry v2 import, replacement, generic fallback and rollback E2E.
 * Runs only in the disposable integrated 16.2.18 WordPress installation.
 *
 * @package Stockland_ERP_QA
 */
if ( ! defined( 'ABSPATH' ) || ! class_exists( 'Stockland_Agent_Registry_Store' ) || ! class_exists( 'Stockland_Agent_Gateway' ) ) {
	fwrite( STDERR, "FAIL: integrated Stockland registry and Gateway classes must be loaded." . PHP_EOL );
	exit( 1 );
}
function stockland_registry_assert( $condition, $message ) {
	if ( ! $condition ) {
		fwrite( STDERR, 'FAIL: ' . $message . PHP_EOL );
		exit( 1 );
	}
	echo 'PASS: ' . $message . PHP_EOL;
}

global $wpdb;
$users_table = Stockland_DB::table( 'users' );
$owner_id = (int) Stockland_DB::read_var(
	$wpdb->prepare( "SELECT wp_user_id FROM %i WHERE role='owner' AND is_active=1 ORDER BY id DESC LIMIT 1", $users_table )
);
stockland_registry_assert( $owner_id > 0, 'synthetic Owner profile from the role E2E is available' );
wp_set_current_user( $owner_id );

$gateway = new Stockland_Agent_Gateway();
$known_method = new ReflectionMethod( 'Stockland_Agent_Gateway', 'registered_capability_names' );
$known_method->setAccessible( true );
$known = $known_method->invoke( $gateway );
stockland_registry_assert( in_array( 'stockland_product_search', $known, true ) && in_array( 'stockland_inventory_get_stock', $known, true ), 'registry validation uses the actual live Gateway capability catalogue' );

$current = Stockland_Agent_Registry_Store::load( $known );
stockland_registry_assert( is_array( $current ) && '2.0.0' === $current['schema_version'], 'v2 registry loads on the installed ERP' );
stockland_registry_assert( 5 === count( $current['profiles'] ), 'five baseline specialists are loaded from the implemented v2 registry' );

$response = $gateway->list_available_agents();
$data = $response instanceof WP_REST_Response ? $response->get_data() : array();
$generic_found = false;
foreach ( (array) ( $data['agents'] ?? array() ) as $agent ) {
	if ( 'stockland_general_runtime' === ( $agent['id'] ?? '' ) ) { $generic_found = true; }
}
stockland_registry_assert( $generic_found, 'generic Stockland assistant remains available alongside the five baseline specialists' );

$profile = array(
	'id' => 'warehouse-e2e',
	'version' => '1.0.0',
	'name' => 'Warehouse E2E Specialist',
	'purpose' => 'Synthetic QA profile for exact SKU search and authorized location-scoped stock lookup.',
	'domain' => 'inventory',
	'roles' => array( 'owner' ),
	'capabilities' => array( 'stockland_product_search', 'stockland_inventory_get_stock' ),
	'action_tier' => 'A0',
	'enabled' => true,
	'instructions' => 'Use the exact ERP SKU. Never invent stock quantities.',
	'modality_preferences' => array( 'image' => false, 'documents' => false, 'spreadsheets' => false, 'audio' => false, 'live_voice' => false, 'video' => false ),
);
$replacement = array(
	'schema_version' => '2.0.0',
	'registry_id' => 'stockland-operational-agents',
	'revision' => (int) $current['revision'],
	'description' => 'Disposable registry v2 E2E fixture.',
	'profiles' => array( $profile ),
);
$preview = Stockland_Agent_Registry_Store::preview( $replacement, (int) $current['revision'], $known );
stockland_registry_assert( is_array( $preview ) && 1 === (int) $preview['diff']['counts']['added'], 'Owner preview calculates a complete registry diff without activating it' );
stockland_registry_assert( 5 === count( Stockland_Agent_Registry_Store::load( $known )['profiles'] ), 'preview does not change the five baseline live profiles' );

$invalid = $replacement;
$invalid['profiles'][0]['capabilities'][] = 'stockland_arbitrary_sql';
$invalid_result = Stockland_Agent_Registry_Store::validate_registry( $invalid, $known );
stockland_registry_assert( is_wp_error( $invalid_result ) && 'stockland_agent_profile_capabilities_invalid' === $invalid_result->get_error_code(), 'unknown capability IDs cannot be added through agent JSON' );

$expected_applied_revision = (int) $current['revision'] + 1;
$applied = Stockland_Agent_Registry_Store::replace( $replacement, (int) $current['revision'], $known, $owner_id );
stockland_registry_assert(
	is_array( $applied )
	&& $expected_applied_revision === (int) ( $applied['registry']['revision'] ?? -1 ),
	'Owner replacement atomically creates the next registry revision'
);
stockland_registry_assert( is_array( $applied ) && 1 === count( $applied['registry']['profiles'] ), 'replacement installs the complete new profile set' );

$response = $gateway->list_available_agents();
$data = $response instanceof WP_REST_Response ? $response->get_data() : array();
$profile_found = false;
foreach ( (array) ( $data['agents'] ?? array() ) as $agent ) {
	if ( 'warehouse-e2e' === ( $agent['id'] ?? '' ) ) { $profile_found = true; }
}
stockland_registry_assert( $profile_found, 'new Owner-approved profile is discovered by the live Gateway' );
stockland_registry_assert( $generic_found, 'generic assistant remains independent of optional specialist profiles' );

$stale = Stockland_Agent_Registry_Store::replace( $replacement, (int) $current['revision'], $known, $owner_id );
stockland_registry_assert( is_wp_error( $stale ) && 'stockland_agent_registry_revision_conflict' === $stale->get_error_code(), 'stale registry replacement is rejected by optimistic revision control' );

$empty = $applied['registry'];
$empty['profiles'] = array();
$expected_empty_revision = (int) $applied['registry']['revision'] + 1;
$emptied = Stockland_Agent_Registry_Store::replace( $empty, (int) $applied['registry']['revision'], $known, $owner_id );
stockland_registry_assert(
	is_array( $emptied )
	&& $expected_empty_revision === (int) ( $emptied['registry']['revision'] ?? -1 )
	&& empty( $emptied['registry']['profiles'] ),
	'Owner can replace the complete registry with zero named agents'
);
$response = $gateway->list_available_agents();
$data = $response instanceof WP_REST_Response ? $response->get_data() : array();
$generic_after_empty = false;
$specialist_after_empty = false;
foreach ( (array) ( $data['agents'] ?? array() ) as $agent ) {
	if ( 'stockland_general_runtime' === ( $agent['id'] ?? '' ) ) { $generic_after_empty = true; }
	if ( 'warehouse-e2e' === ( $agent['id'] ?? '' ) ) { $specialist_after_empty = true; }
}
stockland_registry_assert( $generic_after_empty && ! $specialist_after_empty, 'generic assistant remains while removed specialist disappears from discovery' );

$expected_rollback_revision = (int) $emptied['registry']['revision'] + 1;
$rollback = Stockland_Agent_Registry_Store::rollback(
	(int) $applied['registry']['revision'],
	(int) $emptied['registry']['revision'],
	$known,
	$owner_id
);
stockland_registry_assert(
	is_array( $rollback )
	&& $expected_rollback_revision === (int) ( $rollback['registry']['revision'] ?? -1 ),
	'rollback restores the previous full registry as a new revision'
);
stockland_registry_assert( 'warehouse-e2e' === ( $rollback['registry']['profiles'][0]['id'] ?? '' ), 'rollback restores the previous specialist definition' );
stockland_registry_assert( ! empty( Stockland_Agent_Registry_Store::history() ), 'registry revision history and hashes remain available for audit' );

wp_set_current_user( 0 );
echo "STOCKLAND REPLACEABLE AGENT REGISTRY V2 E2E PASS" . PHP_EOL;

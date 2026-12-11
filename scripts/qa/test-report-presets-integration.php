<?php
/**
 * Disposable WordPress integration tests for user-private report filter presets.
 *
 * @package Stockland_ERP_QA
 */
require_once ABSPATH . 'wp-admin/includes/user.php';
if ( ! defined( 'ABSPATH' ) || ! class_exists( 'Stockland_REST_App' ) || ! class_exists( 'Stockland_Authority' ) ) {
	fwrite( STDERR, "FAIL: WordPress and the Stockland REST/Authority classes must be loaded.\n" );
	exit( 1 );
}
function stockland_report_preset_assert( $condition, $message ) {
	if ( ! $condition ) {
		fwrite( STDERR, 'FAIL: ' . $message . PHP_EOL );
		exit( 1 );
	}
	echo 'PASS: ' . $message . PHP_EOL;
}
// Each WP-CLI eval-file invocation starts without a browser login. Authenticate
// the already-seeded Stockland Owner from the real ERP role table, not a guessed WP user ID.
global $wpdb;
$owner_id = (int) Stockland_DB::read_var(
	$wpdb->prepare(
		'SELECT wp_user_id FROM %i WHERE role=%s AND is_active=1 ORDER BY id ASC LIMIT 1',
		Stockland_DB::table( 'users' ),
		'owner'
	)
);
stockland_report_preset_assert(
	$owner_id > 0 && get_user_by( 'id', $owner_id ),
	'the disposable installer has an active seeded Stockland Owner'
);
wp_set_current_user( $owner_id );
$owner_id = get_current_user_id();
stockland_report_preset_assert(
	$owner_id > 0 && 'owner' === Stockland_Authority::role( $owner_id ),
	'the report-preset test authenticates the actual Stockland Owner profile'
);
$controller = new Stockland_REST_App();
stockland_report_preset_assert( $controller->report_presets_permission(), 'report preset permission follows existing Reports capability checks' );
$meta_key = '_stockland_report_presets_v1';
delete_user_meta( $owner_id, $meta_key );

$request = new WP_REST_Request( 'POST', '/stockland/v16/app/reports/presets' );
$request->set_header( 'Content-Type', 'application/json' );
$request->set_body( wp_json_encode( array(
	'name' => 'QA Goro weekly SKU report',
	'filters' => array(
		'type' => 'product_sku',
		'period' => 'custom',
		'from' => '2026-12-01',
		'to' => '2026-12-10',
		'location_id' => 'all',
		'sku' => 'STK-QA-001',
	),
) ) );
$saved = $controller->report_presets_save( $request );
stockland_report_preset_assert( $saved instanceof WP_REST_Response, 'the report owner can save a named custom-date report filter preset' );
$saved_data = $saved->get_data();
$preset = $saved_data['preset'] ?? array();
$preset_id = (string) ( $preset['id'] ?? '' );
stockland_report_preset_assert( (bool) preg_match( '/^[0-9a-f-]{36}$/', $preset_id ), 'saved report preset receives a UUID identifier' );
stockland_report_preset_assert(
	isset( $preset['filters']['type'], $preset['filters']['period'], $preset['filters']['from'], $preset['filters']['to'], $preset['filters']['location_id'] )
	&& ! isset( $preset['rows'] ) && ! isset( $preset['results'] ),
	'presets store report filter configuration only and never cache posted report rows'
);

$list = $controller->report_presets_list();
$list_data = $list instanceof WP_REST_Response ? $list->get_data() : array();
stockland_report_preset_assert( 1 === count( $list_data['presets'] ?? array() ), 'the current user can list the saved report preset' );

$update_request = new WP_REST_Request( 'POST', '/stockland/v16/app/reports/presets' );
$update_request->set_header( 'Content-Type', 'application/json' );
$update_request->set_body( wp_json_encode( array(
	'id' => $preset_id,
	'name' => 'QA Goro monthly SKU report',
	'filters' => array( 'type' => 'product_sku', 'period' => 'this_month', 'location_id' => 'all', 'sku' => '' ),
) ) );
$updated = $controller->report_presets_save( $update_request );
stockland_report_preset_assert(
	$updated instanceof WP_REST_Response && 'QA Goro monthly SKU report' === ( $updated->get_data()['preset']['name'] ?? '' ),
	'the preset owner can update their named filter without creating a duplicate'
);

$other_id = wp_insert_user( array(
	'user_login' => 'stockland-report-preset-qa-' . wp_generate_password( 8, false, false ),
	'user_pass' => wp_generate_password( 32 ),
	'user_email' => 'report-preset-' . wp_generate_password( 8, false, false ) . '@example.invalid',
	'role' => 'subscriber',
) );
stockland_report_preset_assert( ! is_wp_error( $other_id ) && $other_id > 0, 'a second disposable user is created for report preset isolation testing' );
wp_set_current_user( $other_id );
$other_list = $controller->report_presets_list();
$other_data = $other_list instanceof WP_REST_Response ? $other_list->get_data() : array();
stockland_report_preset_assert( empty( $other_data['presets'] ), 'another ERP user cannot list or read the first user\'s private report presets' );

// The Stockland Owner may save critical-reorder presets.
wp_set_current_user( $owner_id );
$owner_critical = new WP_REST_Request( 'POST', '/stockland/v16/app/reports/presets' );
$owner_critical->set_header( 'Content-Type', 'application/json' );
$owner_critical->set_body( wp_json_encode( array(
	'name' => 'QA Owner critical reorder',
	'filters' => array( 'type' => 'critical_reorder', 'period' => 'today', 'location_id' => 'all' ),
) ) );
$owner_critical_result = $controller->report_presets_save( $owner_critical );
stockland_report_preset_assert(
	$owner_critical_result instanceof WP_REST_Response,
	'the Stockland Owner may save a critical-reorder preset'
);
$owner_critical_preset_id = $owner_critical_result instanceof WP_REST_Response
	? (string) ( $owner_critical_result->get_data()['preset']['id'] ?? '' )
	: '';
stockland_report_preset_assert(
	(bool) preg_match( '/^[0-9a-f-]{36}$/', $owner_critical_preset_id ),
	'the Owner critical-reorder preset receives its own UUID'
);

// A different authenticated WP user is not a Stockland Owner and must be denied.
wp_set_current_user( $other_id );
stockland_report_preset_assert( ! Stockland_Authority::is_owner(), 'the second test user does not inherit Stockland Owner authority' );
$forbidden = new WP_REST_Request( 'POST', '/stockland/v16/app/reports/presets' );
$forbidden->set_header( 'Content-Type', 'application/json' );
$forbidden->set_body( wp_json_encode( array(
	'name' => 'Unauthorized critical reorder',
	'filters' => array( 'type' => 'critical_reorder', 'period' => 'today', 'location_id' => 'all' ),
) ) );
$forbidden_result = $controller->report_presets_save( $forbidden );
stockland_report_preset_assert(
	is_wp_error( $forbidden_result ) && 'reports_owner_only' === $forbidden_result->get_error_code(),
	'a non-Owner is denied critical-reorder presets even when calling the REST handler directly'
);

// Exercise location isolation with the real synthetic Branch Manager created by
// test-agent-role-e2e.php: assigned to Goro and explicitly not authorized for Central Warehouse.
$branch_manager_id = (int) Stockland_DB::read_var(
	$wpdb->prepare(
		'SELECT wp_user_id FROM %i WHERE role=%s AND is_active=1 ORDER BY id ASC LIMIT 1',
		Stockland_DB::table( 'users' ),
		'branch_manager'
	)
);
$central_location_id = (int) Stockland_DB::get_location_id( 'Central Warehouse' );
stockland_report_preset_assert(
	$branch_manager_id > 0 && $central_location_id > 0,
	'the disposable ERP contains a seeded Branch Manager and Central Warehouse location for scope testing'
);
wp_set_current_user( $branch_manager_id );
stockland_report_preset_assert(
	'branch_manager' === Stockland_Authority::role( $branch_manager_id ),
	'the location-scope test authenticates the actual Stockland Branch Manager'
);
stockland_report_preset_assert(
	! Stockland_Authority::can_access_location( $central_location_id, $branch_manager_id ),
	'the Branch Manager assigned to Goro is not authorized for Central Warehouse'
);
$location_forbidden = new WP_REST_Request( 'POST', '/stockland/v16/app/reports/presets' );
$location_forbidden->set_header( 'Content-Type', 'application/json' );
$location_forbidden->set_body( wp_json_encode( array(
	'name' => 'Foreign Central Warehouse preset',
	'filters' => array( 'type' => 'branch_performance', 'period' => 'today', 'location_id' => (string) $central_location_id ),
) ) );
$location_result = $controller->report_presets_save( $location_forbidden );
stockland_report_preset_assert(
	is_wp_error( $location_result ) && 'report_preset_location_forbidden' === $location_result->get_error_code(),
	'a Branch Manager cannot save a report preset scoped to Central Warehouse outside the assigned Goro location'
);

wp_set_current_user( $owner_id );

// Remove the additional Owner-only critical-reorder preset created by the
// positive authorization check, then remove the original report preset below.
$critical_delete_request = new WP_REST_Request( 'DELETE', '/stockland/v16/app/reports/presets/' . $owner_critical_preset_id );
$critical_delete_request->set_param( 'id', $owner_critical_preset_id );
$critical_deleted = $controller->report_presets_delete( $critical_delete_request );
stockland_report_preset_assert(
	$critical_deleted instanceof WP_REST_Response && true === ( $critical_deleted->get_data()['deleted'] ?? false ),
	'the Owner can delete the critical-reorder preset created by the positive authorization check'
);

$delete_request = new WP_REST_Request( 'DELETE', '/stockland/v16/app/reports/presets/' . $preset_id );
$delete_request->set_param( 'id', $preset_id );
$deleted = $controller->report_presets_delete( $delete_request );
stockland_report_preset_assert( $deleted instanceof WP_REST_Response && true === ( $deleted->get_data()['deleted'] ?? false ), 'the original owner can delete their own saved report preset' );
$final_list = $controller->report_presets_list();
$final_data = $final_list instanceof WP_REST_Response ? $final_list->get_data() : array();
stockland_report_preset_assert( empty( $final_data['presets'] ), 'deleted presets no longer appear in the owner list' );
delete_user_meta( $owner_id, $meta_key );
wp_delete_user( $other_id );
echo "REPORT PRESET PRIVATE STORAGE AND AUTHORIZATION TESTS PASS\n";

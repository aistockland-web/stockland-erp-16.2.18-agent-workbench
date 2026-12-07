<?php
/**
 * Seeds one disposable login per Stockland ERP role for the browser crawl and load test.
 * Disposable QA databases only.
 *
 * @package Stockland_ERP_QA
 */
if ( ! defined( 'ABSPATH' ) || ! class_exists( 'Stockland_Roles' ) ) {
	fwrite( STDERR, "FAIL: WordPress and Stockland must be loaded.\n" );
	exit( 1 );
}
global $wpdb;
Stockland_Roles::register_roles();
$password  = 'Stockland-Role-QA-Only-16.2.18';
$locations = Stockland_DB::table( 'locations' );
$central   = (int) Stockland_DB::read_var( $wpdb->prepare( 'SELECT id FROM %i WHERE location_name=%s AND is_active=1 LIMIT 1', $locations, 'Central Warehouse' ) );
$branch    = (int) Stockland_DB::read_var( $wpdb->prepare( 'SELECT id FROM %i WHERE location_name=%s AND is_active=1 LIMIT 1', $locations, 'Goro' ) );
if ( $central < 1 || $branch < 1 ) {
	fwrite( STDERR, "FAIL: seeded Central Warehouse and Goro are required.\n" );
	exit( 1 );
}
$roles = array(
	'management'         => array( Stockland_Roles::ROLE_MANAGEMENT, null ),
	'branch_manager'     => array( Stockland_Roles::ROLE_BRANCH_MANAGER, $branch ),
	'sales_employee'     => array( Stockland_Roles::ROLE_SALES_EMPLOYEE, $branch ),
	'warehouse_employee' => array( Stockland_Roles::ROLE_WAREHOUSE_EMPLOYEE, $branch ),
	'warehouse_manager'  => array( Stockland_Roles::ROLE_WAREHOUSE_MANAGER, $central ),
	'auditor'            => array( Stockland_Roles::ROLE_AUDITOR, null ),
);
$out = array( 'password' => $password, 'users' => array() );
foreach ( $roles as $role => $def ) {
	$login = 'qa_role_' . $role;
	$uid   = username_exists( $login );
	if ( ! $uid ) {
		$uid = wp_insert_user( array( 'user_login' => $login, 'user_pass' => $password, 'user_email' => $login . '@example.invalid', 'role' => $def[0] ) );
	} else {
		wp_set_password( $password, $uid );
	}
	if ( is_wp_error( $uid ) ) {
		fwrite( STDERR, 'FAIL: could not create ' . $role . "\n" );
		exit( 1 );
	}
	$wpdb->insert( Stockland_DB::table( 'users' ), array( 'wp_user_id' => (int) $uid, 'role' => $role, 'branch_location_id' => $def[1], 'is_active' => 1 ), array( '%d', '%s', '%d', '%d' ) );
	if ( $def[1] ) {
		$wpdb->insert( $wpdb->prefix . 'stock_user_locations', array( 'wp_user_id' => (int) $uid, 'location_id' => (int) $def[1], 'is_primary' => 1, 'is_active' => 1 ), array( '%d', '%d', '%d', '%d' ) );
	}
	$out['users'][ $role ] = $login;
}
$file = getenv( 'STOCKLAND_QA_ROLE_USERS_FILE' );
if ( $file ) {
	file_put_contents( $file, wp_json_encode( $out ) ); // phpcs:ignore WordPressVIPMinimum.Functions.RestrictedFunctions.file_get_contents_file_get_contents
}
echo 'PASS: seeded ' . count( $roles ) . " role logins\n";

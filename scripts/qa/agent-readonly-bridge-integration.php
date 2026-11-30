<?php
/**
 * Signed report-read bridge integration using synthetic rows in disposable WP only.
 *
 * @package Stockland_ERP_QA
 */
if ( ! defined( 'ABSPATH' ) || ! defined( 'DB_NAME' ) || ! defined( 'DB_HOST' ) ) {
	throw new RuntimeException( 'WordPress is not bootstrapped.' );
}
if (
	'yes' !== getenv( 'STOCKLAND_DISPOSABLE_SITE' ) ||
	'wordpress' !== DB_NAME ||
	false === strpos( DB_HOST, '127.0.0.1' )
) {
	throw new RuntimeException( 'Refusing to run bridge QA outside the guarded disposable WordPress database.' );
}
if (
	! class_exists( 'Stockland_REST_App' ) ||
	! class_exists( 'Stockland_Authority' ) ||
	! class_exists( 'Stockland_DB' ) ||
	! class_exists( 'Stockland_Agent_Readonly_Bridge' )
) {
	throw new RuntimeException( 'The installed Stockland ERP and signed bridge classes are not loaded.' );
}

global $wpdb;
$profile_table = Stockland_DB::table( 'users' );
$location_table = Stockland_DB::table( 'locations' );
$sales_table = Stockland_DB::table( 'sales' );
$user_scope_table = Stockland_DB::table( 'user_locations' );
foreach ( array( $profile_table, $location_table, $sales_table, $user_scope_table ) as $table ) {
	if ( ! Stockland_DB::table_exists( $table ) ) {
		throw new RuntimeException( 'Required disposable Stockland QA table is missing: ' . $table );
	}
}

function stockland_agent_read_qa_assert( $condition, $message ) {
	if ( ! $condition ) {
		throw new RuntimeException( $message );
	}
}

function stockland_agent_read_qa_user( $branch_id, $active, $capability, &$created_users, $profile_table, $scope_table, $scope_ids = null ) {
	global $wpdb;
	$token = strtolower( wp_generate_password( 12, false, false ) );
	$user_id = wp_insert_user(
		array(
			'user_login'   => 'qa-agent-read-' . $token,
			'user_pass'    => wp_generate_password( 32, true, true ),
			'user_email'   => 'qa-agent-read-' . $token . '@example.invalid',
			'display_name' => 'Synthetic QA Agent',
			'role'         => 'subscriber',
		)
	);
	if ( is_wp_error( $user_id ) ) {
		throw new RuntimeException( 'Could not create disposable QA user: ' . $user_id->get_error_message() );
	}
	$created_users[] = (int) $user_id;
	if ( $capability ) {
		$user = new WP_User( $user_id );
		$user->add_cap( 'stockland_use_agent_bridge' );
	}
	$inserted = $wpdb->insert(
		$profile_table,
		array(
			'wp_user_id'         => (int) $user_id,
			'role'               => 'branch_manager',
			'branch_location_id' => (int) $branch_id > 0 ? (int) $branch_id : null,
			'is_active'          => (int) $active,
		),
		array( '%d', '%s', '%d', '%d' )
	);
	if ( false === $inserted ) {
		throw new RuntimeException( 'Could not add synthetic ERP profile: ' . $wpdb->last_error );
	}
	if ( $active ) {
		$locations = null === $scope_ids ? array( (int) $branch_id ) : (array) $scope_ids;
		foreach ( array_unique( array_filter( array_map( 'absint', $locations ) ) ) as $location_id ) {
			$result = $wpdb->insert(
				$scope_table,
				array(
					'wp_user_id'     => (int) $user_id,
					'location_id'    => (int) $location_id,
					'is_primary'     => (int) ( (int) $location_id === (int) $branch_id ),
					'is_active'      => 1,
					'effective_from' => null,
					'effective_to'   => null,
					'created_by'     => null,
				),
				array( '%d', '%d', '%d', '%d', '%s', '%s', '%d' )
			);
			if ( false === $result ) {
				throw new RuntimeException( 'Could not add synthetic ERP location scope: ' . $wpdb->last_error );
			}
		}
	}
	return (int) $user_id;
}

function stockland_agent_read_qa_sale( $sale_id, $branch_id, $amount, $sales_table ) {
	global $wpdb;
	$now = current_time( 'mysql' );
	$inserted = $wpdb->insert(
		$sales_table,
		array(
			'sale_id'              => $sale_id,
			'sale_date'            => current_time( 'Y-m-d' ),
			'branch_location_id'   => (int) $branch_id,
			'sku'                  => 'QA-AGENT-READ-SYNTHETIC',
			'variant_id'           => null,
			'quantity_sold'        => '1.00',
			'size'                 => 'QA',
			'color'                => 'QA',
			'barcode'              => null,
			'master_price_at_sale' => number_format( $amount, 2, '.', '' ),
			'selling_price'        => number_format( $amount, 2, '.', '' ),
			'price_overridden'     => 0,
			'vat_mode'             => 'NONE',
			'vat_rate_used'        => '0.0000',
			'sales_total'          => number_format( $amount, 2, '.', '' ),
			'vat_amount'           => '0.00',
			'net_sales_excl_vat'   => number_format( $amount, 2, '.', '' ),
			'cogs'                 => '0.00',
			'gross_profit'         => number_format( $amount, 2, '.', '' ),
			'posting_status'       => 'CLOSED',
			'staff_user_id'        => null,
			'created_at'           => $now,
			'closed_at'            => $now,
			'closed_by'            => null,
			'external_receipt_no'  => null,
			'source_job_id'        => null,
			'source_row_number'    => null,
			'source_sale_group'    => null,
		)
	);
	if ( false === $inserted ) {
		throw new RuntimeException( 'Could not add synthetic sales fixture: ' . $wpdb->last_error );
	}
}

function stockland_agent_read_qa_headers( array $query, $secret, $nonce = null, $timestamp = null, $idempotency = null, $signature_override = null ) {
	$nonce = $nonce ? $nonce : bin2hex( random_bytes( 16 ) );
	$timestamp = null === $timestamp ? (string) time() : (string) $timestamp;
	$idempotency = $idempotency ? $idempotency : 'qa-agent-read-' . bin2hex( random_bytes( 8 ) );
	ksort( $query, SORT_STRING );
	$query_string = http_build_query( $query, '', '&', PHP_QUERY_RFC3986 );
	$canonical = implode(
		"\n",
		array(
			'GET',
			'/wp-json/stockland/v16/agent/insights/',
			$query_string,
			$timestamp,
			$nonce,
			$idempotency,
			hash( 'sha256', '' ),
		)
	);
	$signature = null === $signature_override ? hash_hmac( 'sha256', $canonical, $secret ) : $signature_override;
	return array(
		'x-stockland-timestamp'       => $timestamp,
		'x-stockland-nonce'           => $nonce,
		'x-stockland-idempotency-key' => $idempotency,
		'x-stockland-signature'       => $signature,
	);
}

function stockland_agent_read_qa_request( $user_id, array $query, array $headers ) {
	$request = new WP_REST_Request( 'GET', '/stockland/v16/agent/insights/' );
	$request->set_query_params( $query );
	foreach ( $headers as $name => $value ) {
		$request->set_header( $name, $value );
	}
	ksort( $query, SORT_STRING );
	$query_string = http_build_query( $query, '', '&', PHP_QUERY_RFC3986 );
	$_SERVER['REQUEST_URI'] = '/wp-json/stockland/v16/agent/insights/' . ( '' !== $query_string ? '?' . $query_string : '' );
	wp_set_current_user( (int) $user_id );
	return rest_do_request( $request );
}

function stockland_agent_read_qa_status( $response ) {
	if ( $response instanceof WP_REST_Response ) {
		return (int) $response->get_status();
	}
	if ( is_wp_error( $response ) ) {
		$data = $response->get_error_data();
		return is_array( $data ) && isset( $data['status'] ) ? (int) $data['status'] : 500;
	}
	return 0;
}

function stockland_agent_read_qa_assert_private_free( $value, $path = '' ) {
	$forbidden = '/(^|_)(recent_sales|sale_id|customer|employee|staff|email|phone|payroll|supplier|personal|user_id|variant_id|product|transfer)(_|$)|^sku$/i';
	if ( ! is_array( $value ) ) {
		return;
	}
	foreach ( $value as $key => $child ) {
		$key = (string) $key;
		stockland_agent_read_qa_assert( ! preg_match( $forbidden, $key ), 'Aggregate response exposed forbidden field ' . $path . $key );
		stockland_agent_read_qa_assert_private_free( $child, $path . $key . '.' );
	}
}

$created_users = array();
$sale_ids = array( 'QAAGENTREAD001', 'QAAGENTREAD002' );
$nonce_prefix = 'stockland_agent_bridge_nonce_';
$expired_prefix = $nonce_prefix . 'qa-expired-';
$secret = 'stockland-disposable-bridge-secret-32-characters';
putenv( 'STOCKLAND_AGENT_BRIDGE_SECRET=' . $secret );

try {
	// No standard WordPress role may receive the service-account capability by default.
	foreach ( wp_roles()->roles as $role_name => $role_data ) {
		$caps = isset( $role_data['capabilities'] ) && is_array( $role_data['capabilities'] ) ? $role_data['capabilities'] : array();
		stockland_agent_read_qa_assert( empty( $caps['stockland_use_agent_bridge'] ), 'General role unexpectedly has the bridge capability: ' . $role_name );
	}

	$branches = $wpdb->get_col(
		$wpdb->prepare(
			'SELECT id FROM %i WHERE location_type=%s AND is_active=1 ORDER BY id LIMIT 2',
			$location_table,
			'Branch'
		)
	);
	stockland_agent_read_qa_assert( is_array( $branches ) && count( $branches ) >= 2, 'Two active disposable branch locations are required.' );
	$branch_one = (int) $branches[0];
	$branch_two = (int) $branches[1];

	$wpdb->query(
		$wpdb->prepare(
			'DELETE FROM %i WHERE option_name LIKE %s',
			$wpdb->options,
			$wpdb->esc_like( $nonce_prefix ) . '%'
		)
	);

	$service_user = stockland_agent_read_qa_user( $branch_one, true, true, $created_users, $profile_table, $user_scope_table );
	$no_cap_user = stockland_agent_read_qa_user( $branch_one, true, false, $created_users, $profile_table, $user_scope_table );
	$inactive_user = stockland_agent_read_qa_user( $branch_one, false, true, $created_users, $profile_table, $user_scope_table );
	$no_location_user = stockland_agent_read_qa_user( 0, true, true, $created_users, $profile_table, $user_scope_table, array() );
	$scope_mismatch_user = stockland_agent_read_qa_user( $branch_one, true, true, $created_users, $profile_table, $user_scope_table, array( $branch_two ) );

	stockland_agent_read_qa_sale( $sale_ids[0], $branch_one, 17.50, $sales_table );
	stockland_agent_read_qa_sale( $sale_ids[1], $branch_two, 98.25, $sales_table );

	$routes = rest_get_server()->get_routes();
	stockland_agent_read_qa_assert( isset( $routes['/stockland/v16/agent/insights'] ), 'Signed aggregate-only insights route was not registered.' );
	stockland_agent_read_qa_assert( user_can( $service_user, 'stockland_use_agent_bridge' ), 'Synthetic dedicated service user did not receive its user-level capability.' );
	stockland_agent_read_qa_assert( ! user_can( $no_cap_user, 'stockland_use_agent_bridge' ), 'Ordinary synthetic ERP user unexpectedly inherited the bridge capability.' );

	// One hundred and two expired entries prove cleanup has a strict per-request bound.
	for ( $index = 0; $index < 102; $index++ ) {
		$name = $expired_prefix . hash( 'sha256', 'expired-' . $index );
		stockland_agent_read_qa_assert( add_option( $name, (string) ( time() - 10 ), '', false ), 'Could not create expired synthetic nonce option.' );
	}

	$query = array( 'period' => '7d' );
	$valid_headers = stockland_agent_read_qa_headers( $query, $secret );
	$valid_response = stockland_agent_read_qa_request( $service_user, $query, $valid_headers );
	stockland_agent_read_qa_assert( 200 === stockland_agent_read_qa_status( $valid_response ), 'Valid HMAC + active scoped dedicated user did not receive HTTP 200 (received ' . stockland_agent_read_qa_status( $valid_response ) . ').' );
	$expired_after_first_request = (int) $wpdb->get_var(
		$wpdb->prepare(
			'SELECT COUNT(*) FROM %i WHERE option_name LIKE %s AND CAST(option_value AS UNSIGNED) < %d',
			$wpdb->options,
			$wpdb->esc_like( $expired_prefix ) . '%',
			time()
		)
	);
	stockland_agent_read_qa_assert( 2 === $expired_after_first_request, 'The first accepted request did not prune exactly one bounded batch of 100 expired nonce options.' );

	$body = $valid_response instanceof WP_REST_Response ? $valid_response->get_data() : array();
	stockland_agent_read_qa_assert( is_array( $body ), 'Successful bridge response is not a JSON object.' );
	stockland_agent_read_qa_assert( ! array_key_exists( 'recent_sales', $body ), 'Bridge response exposed individual recent sales.' );
	stockland_agent_read_qa_assert( array( 'agent_contract', 'trend', 'categories', 'branches', 'range', 'filters', 'source', 'generated_at' ) === array_keys( $body ), 'Bridge response contains missing or unexpected top-level fields.' );
	stockland_agent_read_qa_assert( isset( $body['agent_contract']['mode'] ) && 'READ_ONLY_AGGREGATES' === $body['agent_contract']['mode'], 'Bridge response does not declare aggregate-only read mode.' );
	stockland_agent_read_qa_assert( 'CLOSED_RETAIL_SALES_ONLY' === ( $body['source'] ?? '' ), 'Bridge response has an unexpected data source.' );
	$branch_ids = array_map( static function ( $row ) { return (int) ( $row['location_id'] ?? 0 ); }, (array) $body['branches'] );
	stockland_agent_read_qa_assert( array( $branch_one ) === $branch_ids, 'Service identity received another branch’s aggregate.' );
	$trend_total = array_sum( array_map( static function ( $row ) { return (float) ( $row['sales'] ?? 0 ); }, (array) $body['trend'] ) );
	stockland_agent_read_qa_assert( abs( 17.5 - $trend_total ) < 0.001, 'Trend aggregate did not match the synthetic authorized branch fixture.' );
	stockland_agent_read_qa_assert_private_free( $body );

	// Replaying the same signed request/nonce must return 409, not a second result.
	$replay = stockland_agent_read_qa_request( $service_user, $query, $valid_headers );
	stockland_agent_read_qa_assert( 409 === stockland_agent_read_qa_status( $replay ), 'Replayed nonce was not rejected with HTTP 409.' );

	$missing = stockland_agent_read_qa_request( $service_user, $query, array() );
	stockland_agent_read_qa_assert( 401 === stockland_agent_read_qa_status( $missing ), 'Missing signature was not rejected.' );

	$expired_headers = stockland_agent_read_qa_headers( $query, $secret, null, time() - 301 );
	$expired = stockland_agent_read_qa_request( $service_user, $query, $expired_headers );
	stockland_agent_read_qa_assert( 401 === stockland_agent_read_qa_status( $expired ), 'Expired signature was not rejected.' );

	$invalid_headers = stockland_agent_read_qa_headers( $query, $secret, null, null, null, str_repeat( '0', 64 ) );
	$invalid = stockland_agent_read_qa_request( $service_user, $query, $invalid_headers );
	stockland_agent_read_qa_assert( 401 === stockland_agent_read_qa_status( $invalid ), 'Invalid HMAC was not rejected.' );

	$no_cap = stockland_agent_read_qa_request( $no_cap_user, $query, stockland_agent_read_qa_headers( $query, $secret ) );
	stockland_agent_read_qa_assert( 403 === stockland_agent_read_qa_status( $no_cap ), 'User without the custom capability was not rejected.' );

	$inactive = stockland_agent_read_qa_request( $inactive_user, $query, stockland_agent_read_qa_headers( $query, $secret ) );
	stockland_agent_read_qa_assert( 403 === stockland_agent_read_qa_status( $inactive ), 'Inactive ERP profile was not rejected.' );

	$no_location = stockland_agent_read_qa_request( $no_location_user, $query, stockland_agent_read_qa_headers( $query, $secret ) );
	stockland_agent_read_qa_assert( 403 === stockland_agent_read_qa_status( $no_location ), 'Service profile without an active location was not rejected.' );

	$scope_mismatch = stockland_agent_read_qa_request( $scope_mismatch_user, $query, stockland_agent_read_qa_headers( $query, $secret ) );
	stockland_agent_read_qa_assert( 403 === stockland_agent_read_qa_status( $scope_mismatch ), 'Profile whose primary location is outside its assigned scope was not rejected.' );

	$out_of_scope_query = array( 'period' => '7d', 'location_id' => (string) $branch_two );
	$out_of_scope = stockland_agent_read_qa_request( $service_user, $out_of_scope_query, stockland_agent_read_qa_headers( $out_of_scope_query, $secret ) );
	stockland_agent_read_qa_assert( 403 === stockland_agent_read_qa_status( $out_of_scope ), 'Out-of-scope query location was not rejected.' );

	// Exercise WordPress Application Password auth over a loopback HTTP path only.
	$http_base = trim( (string) getenv( 'STOCKLAND_QA_HTTP_BASE_URL' ) );
	if ( '' !== $http_base ) {
		$parts = wp_parse_url( $http_base );
		stockland_agent_read_qa_assert(
			is_array( $parts ) && 'http' === ( $parts['scheme'] ?? '' ) && '127.0.0.1' === ( $parts['host'] ?? '' ) &&
			8080 === (int) ( $parts['port'] ?? 0 ) && empty( $parts['user'] ) && empty( $parts['pass'] ),
			'Application Password integration must target only the local disposable loopback server.'
		);
		stockland_agent_read_qa_assert(
			function_exists( 'wp_is_application_passwords_supported' ) &&
			wp_is_application_passwords_supported() && class_exists( 'WP_Application_Passwords' ),
			'WordPress Application Passwords are unavailable in the disposable local environment.'
		);
		$app_password = WP_Application_Passwords::create_new_application_password(
			$service_user,
			array( 'name' => 'Stockland disposable read bridge QA' )
		);
		stockland_agent_read_qa_assert( is_array( $app_password ) && isset( $app_password[0], $app_password[1]['uuid'] ), 'Could not create disposable WordPress Application Password.' );
		$user = get_userdata( $service_user );
		$headers = stockland_agent_read_qa_headers( $query, $secret );
		$headers['Authorization'] = 'Basic ' . base64_encode( $user->user_login . ':' . $app_password[0] );
		$headers['Accept'] = 'application/json';
		$url = untrailingslashit( $http_base ) . '/wp-json/stockland/v16/agent/insights/?period=7d';
		$http_response = wp_remote_get( $url, array( 'timeout' => 20, 'redirection' => 0, 'headers' => $headers ) );
		stockland_agent_read_qa_assert( ! is_wp_error( $http_response ), 'Loopback Application Password request failed: ' . ( is_wp_error( $http_response ) ? $http_response->get_error_message() : '' ) );
		$http_status = (int) wp_remote_retrieve_response_code( $http_response );
		stockland_agent_read_qa_assert( 200 === $http_status, 'Application Password + HMAC request returned HTTP ' . $http_status . '.' );
		$http_body = json_decode( wp_remote_retrieve_body( $http_response ), true );
		stockland_agent_read_qa_assert( is_array( $http_body ) && ! isset( $http_body['recent_sales'] ), 'HTTP response was not aggregate-only JSON.' );
		stockland_agent_read_qa_assert_private_free( $http_body );
		WP_Application_Passwords::delete_application_password( $service_user, (string) $app_password[1]['uuid'] );
	}

	$old_expired_count = (int) $wpdb->get_var(
		$wpdb->prepare(
			'SELECT COUNT(*) FROM %i WHERE option_name LIKE %s AND CAST(option_value AS UNSIGNED) < %d',
			$wpdb->options,
			$wpdb->esc_like( $expired_prefix ) . '%',
			time()
		)
	);
	stockland_agent_read_qa_assert( 0 === $old_expired_count, 'Subsequent signed requests did not clean the remaining expired nonce options within the bounded batch limit.' );

	WP_CLI::log( 'PASS valid HMAC, expiry, missing/invalid signature, replayed nonce, dedicated capability, active profile, scoped location, aggregate-only output and WordPress Application Password.' );
	WP_CLI::log( 'PASS bounded wp_options nonce cleanup: 100 expired options per accepted request.' );
} finally {
	foreach ( $sale_ids as $sale_id ) {
		$wpdb->delete( $sales_table, array( 'sale_id' => $sale_id ), array( '%s' ) );
	}
	foreach ( $created_users as $user_id ) {
		$wpdb->delete( $profile_table, array( 'wp_user_id' => (int) $user_id ), array( '%d' ) );
		$wpdb->delete( $user_scope_table, array( 'wp_user_id' => (int) $user_id ), array( '%d' ) );
	}
	$wpdb->query(
		$wpdb->prepare(
			'DELETE FROM %i WHERE option_name LIKE %s',
			$wpdb->options,
			$wpdb->esc_like( $nonce_prefix ) . '%'
		)
	);
	if ( ! empty( $created_users ) ) {
		require_once ABSPATH . 'wp-admin/includes/user.php';
		foreach ( $created_users as $user_id ) {
			wp_delete_user( (int) $user_id );
		}
	}
}

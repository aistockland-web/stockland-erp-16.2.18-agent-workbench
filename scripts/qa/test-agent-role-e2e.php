<?php
/**
 * Real installed-plugin role matrix for Stockland operational agent tools.
 *
 * Runs only inside a disposable WordPress installation. It creates synthetic
 * users and Stockland profiles, then exercises the actual Gateway role filters.
 */
if ( ! defined( 'ABSPATH' ) ) { exit; }

$fail = static function ( $message ) {
	fwrite( STDERR, 'FAIL: ' . $message . PHP_EOL );
	exit( 1 );
};
$pass = static function ( $message ) {
	echo 'PASS: ' . $message . PHP_EOL;
};

if ( ! class_exists( 'Stockland_Agent_Gateway' ) || ! class_exists( 'Stockland_Roles' ) || ! class_exists( 'Stockland_Authority' ) ) {
	$fail( 'The integrated ERP role or agent classes were not loaded.' );
}

Stockland_Roles::register_roles();
global $wpdb;
$locations_table = Stockland_DB::table( 'locations' );
$central_location_id = (int) Stockland_DB::read_var(
	$wpdb->prepare( 'SELECT id FROM %i WHERE location_name=%s AND is_active=1 LIMIT 1', $locations_table, 'Central Warehouse' )
);
$branch_location_id = (int) Stockland_DB::read_var(
	$wpdb->prepare( 'SELECT id FROM %i WHERE location_name=%s AND is_active=1 LIMIT 1', $locations_table, 'Goro Branch' )
);
if ( $central_location_id < 1 || $branch_location_id < 1 ) {
	$fail( 'The verified 16.2.18 database must contain Central Warehouse and Goro Branch for the synthetic role fixture.' );
}

$role_map = array(
	'owner' => Stockland_Roles::ROLE_OWNER,
	'management' => Stockland_Roles::ROLE_MANAGEMENT,
	'branch_manager' => Stockland_Roles::ROLE_BRANCH_MANAGER,
	'sales_employee' => Stockland_Roles::ROLE_SALES_EMPLOYEE,
	'warehouse_employee' => Stockland_Roles::ROLE_WAREHOUSE_EMPLOYEE,
	'warehouse_manager' => Stockland_Roles::ROLE_WAREHOUSE_MANAGER,
	'auditor' => Stockland_Roles::ROLE_AUDITOR,
);
$allowed = array(
	'owner' => array(
		'stockland_supplier_search',
		'stockland_purchase_orders_list',
		'stockland_purchase_order_get',
		'stockland_purchase_order_prepare_approve',
	),
	'management' => array(
		'stockland_supplier_search',
		'stockland_purchase_orders_list',
		'stockland_purchase_order_get',
		'stockland_purchase_order_prepare_create',
		'stockland_purchase_order_prepare_submit',
	),
	'branch_manager' => array(),
	'sales_employee' => array(),
	'warehouse_employee' => array(),
	'warehouse_manager' => array(
		'stockland_purchase_orders_list',
		'stockland_purchase_order_get',
		'stockland_purchase_order_prepare_receive',
	),
	'auditor' => array(),
);
$denied = array(
	'owner' => array(
		'stockland_purchase_order_prepare_create',
		'stockland_purchase_order_prepare_submit',
		'stockland_purchase_order_prepare_receive',
	),
	'management' => array(
		'stockland_purchase_order_prepare_approve',
		'stockland_purchase_order_prepare_receive',
	),
	'branch_manager' => array(
		'stockland_supplier_search',
		'stockland_purchase_orders_list',
		'stockland_purchase_order_get',
		'stockland_purchase_order_prepare_create',
		'stockland_purchase_order_prepare_submit',
		'stockland_purchase_order_prepare_approve',
		'stockland_purchase_order_prepare_receive',
	),
	'sales_employee' => array(
		'stockland_supplier_search',
		'stockland_purchase_orders_list',
		'stockland_purchase_order_get',
		'stockland_purchase_order_prepare_create',
		'stockland_purchase_order_prepare_submit',
		'stockland_purchase_order_prepare_approve',
		'stockland_purchase_order_prepare_receive',
	),
	'warehouse_employee' => array(
		'stockland_supplier_search',
		'stockland_purchase_orders_list',
		'stockland_purchase_order_get',
		'stockland_purchase_order_prepare_create',
		'stockland_purchase_order_prepare_submit',
		'stockland_purchase_order_prepare_approve',
		'stockland_purchase_order_prepare_receive',
	),
	'warehouse_manager' => array(
		'stockland_supplier_search',
		'stockland_purchase_order_prepare_create',
		'stockland_purchase_order_prepare_submit',
		'stockland_purchase_order_prepare_approve',
	),
	'auditor' => array(
		'stockland_supplier_search',
		'stockland_purchase_orders_list',
		'stockland_purchase_order_get',
		'stockland_purchase_order_prepare_create',
		'stockland_purchase_order_prepare_submit',
		'stockland_purchase_order_prepare_approve',
		'stockland_purchase_order_prepare_receive',
	),
);

$gateway = new Stockland_Agent_Gateway();
$users_table = Stockland_DB::table( 'users' );
$user_locations_table = $wpdb->prefix . 'stock_user_locations';
$fixtures = array();

foreach ( $role_map as $role => $wp_role ) {
	$login = 'stockland-e2e-' . $role . '-' . strtolower( substr( wp_generate_password( 12, false, false ), 0, 8 ) );
	$user_id = wp_insert_user(
		array(
			'user_login' => $login,
			'user_pass' => wp_generate_password( 32, true, true ),
			'user_email' => $login . '@example.invalid',
			'role' => $wp_role,
		)
	);
	if ( is_wp_error( $user_id ) ) {
		$fail( 'Could not create synthetic Stockland role user: ' . $role );
	}
	$short_role = $role;
	$branch_id = 'warehouse_manager' === $role ? $central_location_id : ( in_array( $role, array( 'branch_manager', 'sales_employee', 'warehouse_employee' ), true ) ? $branch_location_id : null );
	$inserted = $wpdb->insert(
		$users_table,
		array(
			'wp_user_id' => (int) $user_id,
			'role' => $short_role,
			'branch_location_id' => $branch_id,
			'is_active' => 1,
		),
		array( '%d', '%s', '%d', '%d' )
	);
	if ( false === $inserted ) {
		$fail( 'Could not create the active Stockland ERP profile for role: ' . $role );
	}
	if ( $branch_id ) {
		$wpdb->insert(
			$user_locations_table,
			array(
				'wp_user_id' => (int) $user_id,
				'location_id' => $branch_id,
				'is_primary' => 1,
				'is_active' => 1,
			),
			array( '%d', '%d', '%d', '%d' )
		);
	}
	$fixtures[ $role ] = (int) $user_id;
}

foreach ( $fixtures as $role => $user_id ) {
	wp_set_current_user( $user_id );
	$response = $gateway->list_available_agents();
	$data = $response instanceof WP_REST_Response ? $response->get_data() : array();
	if ( ! is_array( $data ) || empty( $data['agents'] ) || ! is_array( $data['agents'] ) ) {
		$fail( 'No operational assistant profiles were returned for role: ' . $role );
	}
	$generic = false;
	$generic_caps = array();
	foreach ( $data['agents'] as $agent ) {
		if ( 'stockland_general_runtime' === ( $agent['id'] ?? '' ) ) {
			$generic = true;
			$generic_caps = (array) ( $agent['capabilities'] ?? array() );
			break;
		}
	}
	if ( ! $generic ) {
		$fail( 'The generic assistant must be available without selecting a preconfigured specialist for role: ' . $role );
	}
	foreach ( $allowed[ $role ] as $capability ) {
		if ( ! in_array( $capability, $generic_caps, true ) ) {
			$fail( 'Expected PO capability ' . $capability . ' was not available to ' . $role );
		}
	}
	foreach ( $denied[ $role ] as $capability ) {
		if ( in_array( $capability, $generic_caps, true ) ) {
			$fail( 'Unauthorized PO capability ' . $capability . ' leaked to ' . $role );
		}
	}
	if ( in_array( $role, array( 'branch_manager', 'sales_employee', 'warehouse_employee', 'warehouse_manager' ), true ) && empty( Stockland_Authority::can_access_location( $location_id, $user_id ) ) ) {
		$fail( 'The active location assignment was not resolved for role: ' . $role );
	}
	$pass( 'Generic assistant capability filtering is correct for ' . $role );
}

// Explicitly prove that an ordinary model call cannot bypass the confirmation action role gates.
$forbidden_confirmations = array(
	'owner' => array(
		'type' => 'CREATE',
		'role' => 'stockland_purchase_order_prepare_create',
		'payload' => array( 'supplier_id' => 1, 'order_date' => '2026-12-01', 'expected_date' => null, 'notes' => '', 'lines' => array() ),
	),
	'management' => array(
		'type' => 'APPROVE',
		'role' => 'stockland_purchase_order_prepare_approve',
		'payload' => array( 'purchase_order_id' => 1, 'note' => 'not authorized for same role' ),
	),
	'warehouse_employee' => array(
		'type' => 'RECEIVE',
		'role' => 'stockland_purchase_order_prepare_receive',
		'payload' => array( 'purchase_order_id' => 1, 'receipt_date' => '2026-12-01', 'notes' => '', 'lines' => array( array( 'po_item_id' => 1, 'quantity' => 1 ) ), 'request_key' => wp_generate_uuid4() ),
	),
	'branch_manager' => array(
		'type' => 'RECEIVE',
		'role' => 'stockland_purchase_order_prepare_receive',
		'payload' => array( 'purchase_order_id' => 1, 'receipt_date' => '2026-12-01', 'notes' => '', 'lines' => array( array( 'po_item_id' => 1, 'quantity' => 1 ) ), 'request_key' => wp_generate_uuid4() ),
	),
);

foreach ( $forbidden_confirmations as $role => $fixture ) {
	$user_id = $fixtures[ $role ];
	wp_set_current_user( $user_id );
	$action_id = wp_generate_uuid4();
	$pending = array(
		$action_id => array(
			'action_id' => $action_id,
			'action_type' => $fixture['type'],
			'created_by' => $user_id,
			'role' => $role,
			'created_at' => time(),
			'expires_at' => time() + 300,
			'status' => 'PENDING_CONFIRMATION',
			'payload' => $fixture['payload'],
			'summary' => 'Synthetic denial test. No business operation should run.',
		),
	);
	update_user_meta( $user_id, 'stockland_agent_pending_po_actions', $pending );
	$request = new WP_REST_Request( 'POST', '/stockland-agent/v1/actions/confirm' );
	$request->set_param( 'action_id', $action_id );
	$result = $gateway->confirm_action( $request );
	if ( ! is_wp_error( $result ) || 403 !== (int) $result->get_error_data()['status'] ) {
		$fail( 'Unauthorized PO confirmation was not denied for role: ' . $role );
	}
	$stored = get_user_meta( $user_id, 'stockland_agent_pending_po_actions', true );
	if ( 'PENDING_CONFIRMATION' !== ( $stored[ $action_id ]['status'] ?? '' ) ) {
		$fail( 'Rejected confirmation changed pending action status for role: ' . $role );
	}
	delete_user_meta( $user_id, 'stockland_agent_pending_po_actions' );
	$pass( 'Unauthorized confirmation is rejected without a PO transaction for ' . $role );
}

wp_set_current_user( 0 );
echo "STOCKLAND LIVE ROLE MATRIX E2E PASS" . PHP_EOL;

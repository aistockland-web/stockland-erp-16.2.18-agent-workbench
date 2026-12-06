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
	$wpdb->prepare( 'SELECT id FROM %i WHERE location_name=%s AND is_active=1 LIMIT 1', $locations_table, 'Goro' )
);
if ( $central_location_id < 1 || $branch_location_id < 1 ) {
	$fail( 'The verified 16.2.18 database must contain Central Warehouse and Goro (the seeded Branch) for the synthetic role fixture.' );
}

if ( ! get_role( 'stockland_agent_custom_profile' ) ) {
	add_role( 'stockland_agent_custom_profile', 'Stockland Agent Custom Profile', array( 'read' => true ) );
}
$role_map = array(
	'custom_inventory_clerk' => 'stockland_agent_custom_profile',
	'owner' => Stockland_Roles::ROLE_OWNER,
	'management' => Stockland_Roles::ROLE_MANAGEMENT,
	'branch_manager' => Stockland_Roles::ROLE_BRANCH_MANAGER,
	'sales_employee' => Stockland_Roles::ROLE_SALES_EMPLOYEE,
	'warehouse_employee' => Stockland_Roles::ROLE_WAREHOUSE_EMPLOYEE,
	'warehouse_manager' => Stockland_Roles::ROLE_WAREHOUSE_MANAGER,
	'auditor' => Stockland_Roles::ROLE_AUDITOR,
);
$allowed = array(
	'custom_inventory_clerk' => array(),
	'owner' => array(
		'stockland_document_search',
		'stockland_supplier_search',
		'stockland_purchase_orders_list',
		'stockland_purchase_order_get',
		'stockland_purchase_order_prepare_approve',
	),
	'management' => array(
		'stockland_document_search',
		'stockland_supplier_search',
		'stockland_purchase_orders_list',
		'stockland_purchase_order_get',
		'stockland_purchase_order_prepare_create',
		'stockland_purchase_order_prepare_submit',
	),
	'branch_manager' => array( 'stockland_document_search' ),
	'sales_employee' => array( 'stockland_document_search' ),
	'warehouse_employee' => array( 'stockland_document_search' ),
	'warehouse_manager' => array(
		'stockland_document_search',
		'stockland_purchase_orders_list',
		'stockland_purchase_order_get',
		'stockland_purchase_order_prepare_receive',
	),
	'auditor' => array( 'stockland_document_search' ),
);
$denied = array(
	'custom_inventory_clerk' => array(
		'stockland_supplier_search',
		'stockland_purchase_orders_list',
		'stockland_purchase_order_get',
		'stockland_purchase_order_prepare_create',
		'stockland_purchase_order_prepare_submit',
		'stockland_purchase_order_prepare_approve',
		'stockland_purchase_order_prepare_receive',
	),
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


/* Regression: WordPress Administrator must not override a restricted Stockland ERP branch profile. */
$admin_branch_login = 'stockland-e2e-admin-branch-' . strtolower( substr( wp_generate_password( 12, false, false ), 0, 8 ) );
$admin_branch_user_id = wp_insert_user(
	array(
		'user_login' => $admin_branch_login,
		'user_pass' => wp_generate_password( 32, true, true ),
		'user_email' => $admin_branch_login . '@example.invalid',
		'role' => 'administrator',
	)
);
if ( is_wp_error( $admin_branch_user_id ) ) {
	$fail( 'Could not create the mixed WordPress Administrator / Stockland Branch Manager fixture.' );
}
$admin_profile_inserted = $wpdb->insert(
	$users_table,
	array(
		'wp_user_id' => (int) $admin_branch_user_id,
		'role' => 'branch_manager',
		'branch_location_id' => $branch_location_id,
		'is_active' => 1,
	),
	array( '%d', '%s', '%d', '%d' )
);
if ( false === $admin_profile_inserted ) {
	$fail( 'Could not create the restricted Stockland branch profile for the WordPress Administrator fixture.' );
}
$admin_location_inserted = $wpdb->insert(
	$user_locations_table,
	array(
		'wp_user_id' => (int) $admin_branch_user_id,
		'location_id' => $branch_location_id,
		'is_primary' => 1,
		'is_active' => 1,
	),
	array( '%d', '%d', '%d', '%d' )
);
if ( false === $admin_location_inserted ) {
	$fail( 'Could not assign the mixed-role fixture to its one permitted branch.' );
}
wp_set_current_user( (int) $admin_branch_user_id );
if ( ! current_user_can( 'stockland_view_all_branches' ) ) {
	$fail( 'The mixed-role fixture did not reproduce the broad inherited WordPress capability.' );
}
if ( Stockland_Authority::company_scope() ) {
	$fail( 'A restricted Stockland Branch Manager profile inherited company-wide ERP scope from WordPress Administrator.' );
}
if ( ! Stockland_Authority::can_access_location( $branch_location_id ) || Stockland_Authority::can_access_location( $central_location_id ) ) {
	$fail( 'Stockland location authority did not restrict the mixed-role account to its assigned branch.' );
}
if ( ! Stockland_Roles::can_view_branch( (int) $admin_branch_user_id, $branch_location_id ) || Stockland_Roles::can_view_branch( (int) $admin_branch_user_id, $central_location_id ) ) {
	$fail( 'The shared branch visibility policy did not enforce the ERP profile for the mixed-role account.' );
}
$scope_probe = new class() extends Stockland_REST_Base {};
$scope_method = new ReflectionMethod( 'Stockland_REST_Base', 'resolve_branch_for_user' );
$scope_method->setAccessible( true );
$cross_branch_result = $scope_method->invoke( $scope_probe, $central_location_id );
if ( ! is_wp_error( $cross_branch_result ) || 'branch_forbidden' !== $cross_branch_result->get_error_code() ) {
	$fail( 'The shared REST branch resolver allowed the mixed-role account to request Central Warehouse.' );
}
$default_branch_result = $scope_method->invoke( $scope_probe, 0 );
if ( (int) $default_branch_result !== $branch_location_id ) {
	$fail( 'The shared REST branch resolver did not retain the mixed-role account’s assigned branch as its default scope.' );
}
wp_set_current_user( $fixtures['owner'] );
$pass( 'WordPress Administrator with a restricted Stockland Branch Manager profile remains confined to its assigned ERP branch' );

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
	if ( in_array( $role, array( 'branch_manager', 'sales_employee', 'warehouse_employee', 'warehouse_manager' ), true ) ) {
		$assigned_location = 'warehouse_manager' === $role ? $central_location_id : $branch_location_id;
		$other_location = 'warehouse_manager' === $role ? $branch_location_id : $central_location_id;
		if ( empty( Stockland_Authority::can_access_location( $assigned_location, $user_id ) ) ) {
			$fail( 'The active location assignment was not resolved for role: ' . $role );
		}
		if ( Stockland_Authority::can_access_location( $other_location, $user_id ) ) {
			$fail( 'The assigned location scope leaked to a second Stockland location for role: ' . $role );
		}
		$pass( 'Location scope allows the assigned location and denies the other location for ' . $role );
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

// A proposal ID stored under one user must not be visible to another authenticated Stockland user.
$management_id = $fixtures['management'];
$owner_id = $fixtures['owner'];
$foreign_action_id = wp_generate_uuid4();
update_user_meta(
	$management_id,
	'stockland_agent_pending_po_actions',
	array(
		$foreign_action_id => array(
			'action_id' => $foreign_action_id,
			'action_type' => 'APPROVE',
			'created_by' => $management_id,
			'role' => 'management',
			'created_at' => time(),
			'expires_at' => time() + 300,
			'status' => 'PENDING_CONFIRMATION',
			'payload' => array( 'purchase_order_id' => 1, 'note' => 'Foreign action' ),
			'summary' => 'Foreign-user denial fixture.',
		),
	)
);
wp_set_current_user( $owner_id );
$foreign_request = new WP_REST_Request( 'POST', '/stockland-agent/v1/actions/confirm' );
$foreign_request->set_param( 'action_id', $foreign_action_id );
$foreign_result = $gateway->confirm_action( $foreign_request );
if ( ! is_wp_error( $foreign_result ) || 404 !== (int) $foreign_result->get_error_data()['status'] ) {
	$fail( 'A different Stockland user was able to read or confirm another user’s action proposal.' );
}
$pass( 'A different user cannot access or confirm another user’s pending action' );

// Expired actions cannot be confirmed.
$expired_id = wp_generate_uuid4();
update_user_meta(
	$owner_id,
	'stockland_agent_pending_po_actions',
	array(
		$expired_id => array(
			'action_id' => $expired_id,
			'action_type' => 'APPROVE',
			'created_by' => $owner_id,
			'role' => 'owner',
			'created_at' => time() - 900,
			'expires_at' => time() - 1,
			'status' => 'PENDING_CONFIRMATION',
			'payload' => array( 'purchase_order_id' => 1, 'note' => 'Expired action' ),
			'summary' => 'Expired action denial fixture.',
		),
	)
);
$expired_request = new WP_REST_Request( 'POST', '/stockland-agent/v1/actions/confirm' );
$expired_request->set_param( 'action_id', $expired_id );
$expired_result = $gateway->confirm_action( $expired_request );
if ( ! is_wp_error( $expired_result ) || 410 !== (int) $expired_result->get_error_data()['status'] ) {
	$fail( 'An expired PO action was not rejected with HTTP 410.' );
}
$expired_stored = get_user_meta( $owner_id, 'stockland_agent_pending_po_actions', true );
if ( 'EXPIRED' !== ( $expired_stored[ $expired_id ]['status'] ?? '' ) ) {
	$fail( 'An expired proposal did not transition to EXPIRED status.' );
}
$pass( 'Expired proposal is rejected and marked EXPIRED' );

// A completed action ID replays its stored result without calling a native PO route again.
$completed_id = wp_generate_uuid4();
update_user_meta(
	$owner_id,
	'stockland_agent_pending_po_actions',
	array(
		$completed_id => array(
			'action_id' => $completed_id,
			'action_type' => 'APPROVE',
			'created_by' => $owner_id,
			'role' => 'owner',
			'created_at' => time() - 10,
			'expires_at' => time() + 300,
			'status' => 'COMPLETED',
			'payload' => array( 'purchase_order_id' => 1, 'note' => 'Completed action' ),
			'summary' => 'Previously completed confirmation.',
			'result' => array( 'purchase_order_id' => 1, 'status' => 'OWNER_APPROVED' ),
		),
	)
);
$completed_request = new WP_REST_Request( 'POST', '/stockland-agent/v1/actions/confirm' );
$completed_request->set_param( 'action_id', $completed_id );
$completed_result = $gateway->confirm_action( $completed_request );
$completed_data = $completed_result instanceof WP_REST_Response ? $completed_result->get_data() : array();
if ( empty( $completed_data['ok'] ) || empty( $completed_data['replayed'] ) ) {
	$fail( 'A previously completed action did not return the stored replay result.' );
}
$pass( 'Completed action replay returns stored result without a second transaction' );

// An A0 profile cannot expose or invoke an A1 capability even if misconfigured.
// Use the versioned Owner registry that the installed Gateway actually reads;
// the legacy option is consulted only once during migration to schema v2.
wp_set_current_user( $fixtures['owner'] );
$known_method = new ReflectionMethod( 'Stockland_Agent_Gateway', 'registered_capability_names' );
$known_method->setAccessible( true );
$known_capabilities = $known_method->invoke( $gateway );
$original_registry = Stockland_Agent_Registry_Store::load( $known_capabilities );
if ( is_wp_error( $original_registry ) ) { $fail( 'Could not load the saved versioned agent registry for A0 QA: ' . $original_registry->get_error_message() ); }
$a0_registry = array(
	'schema_version' => '2.0.0',
	'registry_id' => 'stockland-operational-agents',
	'revision' => (int) $original_registry['revision'],
	'description' => 'Disposable A0 role-tier enforcement fixture.',
	'profiles' => array(
		array(
			'id' => 'stockland_qa_a0_profile',
			'version' => '1.0.0',
			'name' => 'Disposable A0 QA Profile',
			'purpose' => 'Verify tier enforcement with synthetic configuration only.',
			'domain' => 'qa',
			'roles' => array( 'owner' ),
			'capabilities' => array( 'stockland_product_search', 'stockland_agent_prepare_workflow_brief' ),
			'action_tier' => 'A0',
			'enabled' => true,
			'instructions' => 'Synthetic QA fixture; no business transaction authority.',
		),
	),
);
$a0_saved = Stockland_Agent_Registry_Store::replace( $a0_registry, (int) $original_registry['revision'], $known_capabilities, $fixtures['owner'] );
if ( is_wp_error( $a0_saved ) ) { $fail( 'Could not save the synthetic A0 registry fixture: ' . $a0_saved->get_error_message() ); }
$a0 = $gateway->resolve_agent_for_user( 'stockland_qa_a0_profile' );
if ( ! is_array( $a0 ) ) { $fail( 'A valid synthetic A0 specialist profile should resolve.' ); }
$tier_method = new ReflectionMethod( 'Stockland_Agent_Gateway', 'capability_tier_allows_agent' );
$tier_method->setAccessible( true );
if ( true !== $tier_method->invoke( $gateway, 'stockland_product_search', 'A0' ) || false !== $tier_method->invoke( $gateway, 'stockland_agent_prepare_workflow_brief', 'A0' ) ) { $fail( 'A0/A1 capability rank comparison did not enforce the profile ceiling.' ); }
$tools_method = new ReflectionMethod( 'Stockland_Agent_Gateway', 'tools_for_agent' );
$tools_method->setAccessible( true );
$a0_tools = $tools_method->invoke( $gateway, $a0 );
$a0_names = array_map( static function ( $tool ) { return $tool['name']; }, $a0_tools );
if ( ! in_array( 'stockland_product_search', $a0_names, true ) || in_array( 'stockland_agent_prepare_workflow_brief', $a0_names, true ) ) { $fail( 'A0 specialist model tool surface did not exclude A1 workflow-brief capability.' ); }
$outside_context = $gateway->invoke_capability( 'stockland_product_search', array( 'q' => 'synthetic', 'limit' => 1 ) );
if ( 'agent_capability_not_assigned' !== ( $outside_context['error'] ?? '' ) ) { $fail( 'Provider capability invocation outside an active specialist context was not rejected.' ); }
$current_registry = Stockland_Agent_Registry_Store::load( $known_capabilities );
if ( is_wp_error( $current_registry ) ) { $fail( 'A0 registry fixture could not be reloaded for cleanup.' ); }
$restored = Stockland_Agent_Registry_Store::replace(
	array(
		'schema_version' => '2.0.0',
		'registry_id' => 'stockland-operational-agents',
		'revision' => (int) $current_registry['revision'],
		'description' => (string) ( $original_registry['description'] ?? 'Restored original Owner registry.' ),
		'profiles' => $original_registry['profiles'],
	),
	(int) $current_registry['revision'],
	$known_capabilities,
	$fixtures['owner']
);
if ( is_wp_error( $restored ) ) { $fail( 'Could not restore the original agent registry after A0 QA: ' . $restored->get_error_message() ); }
$pass( 'A0 specialist cannot expose A1 capability and provider dispatch requires the active assigned specialist' );

// Finite PHP memory/post budgets that reach zero must disable intake, never restore defaults.
$memory_zero = Stockland_Agent_Attachment_Intake::calculate_limits( 25 * 1024 * 1024, 50 * 1024 * 1024, 32 * 1024 * 1024, 64 * 1024 * 1024, 128 * 1024 * 1024, 32 * 1024 * 1024, 112 * 1024 * 1024, 12 );
$post_zero = Stockland_Agent_Attachment_Intake::calculate_limits( 25 * 1024 * 1024, 50 * 1024 * 1024, 32 * 1024 * 1024, 1 * 1024 * 1024, 256 * 1024 * 1024, 32 * 1024 * 1024, 32 * 1024 * 1024, 12 );
if ( 0 !== $memory_zero['max_file_bytes'] || 0 !== $memory_zero['max_total_bytes'] || 0 !== $post_zero['max_file_bytes'] || 0 !== $post_zero['max_total_bytes'] ) { $fail( 'Exhausted finite PHP memory or POST budgets must fail closed with zero permitted file bytes.' ); }
$normal_budget = Stockland_Agent_Attachment_Intake::calculate_limits( 25 * 1024 * 1024, 50 * 1024 * 1024, 32 * 1024 * 1024, 64 * 1024 * 1024, 256 * 1024 * 1024, 32 * 1024 * 1024, 64 * 1024 * 1024, 12 );
if ( $normal_budget['max_file_bytes'] < 1 || $normal_budget['max_total_bytes'] < 1 ) { $fail( 'A host with positive memory and POST headroom should retain bounded file intake.' ); }
$pass( 'Attachment limits preserve zero as a hard stop and retain bounded limits when safe headroom exists' );

// Developer Agent signed callback replay protection uses one atomic option insert.
if ( ! class_exists( 'Stockland_Developer_Agent_Admin' ) ) { $fail( 'Developer Agent callback component was not loaded.' ); }
$developer_admin = new Stockland_Developer_Agent_Admin();
$nonce_method = new ReflectionMethod( 'Stockland_Developer_Agent_Admin', 'consume_callback_nonce' );
$nonce_method->setAccessible( true );
$callback_nonce = wp_generate_uuid4();
$nonce_first = $nonce_method->invoke( $developer_admin, $callback_nonce );
$nonce_replay = $nonce_method->invoke( $developer_admin, $callback_nonce );
if ( true !== $nonce_first || false !== $nonce_replay ) { $fail( 'Developer Agent callback nonce must be consumed exactly once under concurrent-safe option uniqueness.' ); }
delete_option( 'stockland_dev_cb_' . hash( 'sha256', $callback_nonce ) );
$pass( 'Developer Agent callback nonce is one-use and atomically recorded' );


/**
 * Exercise every bundled operational specialist through the same Gateway dispatch
 * method used by the inbox provider's function-call loop. These cases are bounded
 * read-only activities; no POS release, stock movement, PO commit or ledger write
 * is performed by this test.
 */
$active_agent_property = new ReflectionProperty( 'Stockland_Agent_Gateway', 'active_agent' );
$active_agent_property->setAccessible( true );
$tools_method = new ReflectionMethod( 'Stockland_Agent_Gateway', 'tools_for_agent' );
$tools_method->setAccessible( true );
$specialist_activity_cases = array(
	array(
		'id' => 'product-master',
		'role' => 'sales_employee',
		'capability' => 'stockland_product_search',
		'arguments' => array( 'q' => 'STK-001', 'limit' => 1 ),
		'denied_capability' => 'stockland_inventory_get_stock',
	),
	array(
		'id' => 'warehouse-inventory',
		'role' => 'warehouse_manager',
		'capability' => 'stockland_inventory_get_stock',
		'arguments' => array( 'sku' => 'STK-001', 'location_id' => null ),
		'denied_capability' => 'stockland_pos_list_import_jobs',
	),
	array(
		'id' => 'retail-pos',
		'role' => 'branch_manager',
		'capability' => 'stockland_pos_list_import_jobs',
		'arguments' => array(),
		'denied_capability' => 'stockland_inventory_get_stock',
	),
	array(
		'id' => 'procurement-receiving',
		'role' => 'management',
		'capability' => 'stockland_supplier_search',
		'arguments' => array( 'q' => '__stockland_agent_qa_no_match__' ),
		'denied_capability' => 'stockland_management_dashboard',
	),
	array(
		'id' => 'management-intelligence',
		'role' => 'management',
		'capability' => 'stockland_management_dashboard',
		'arguments' => array(),
		'denied_capability' => 'stockland_supplier_search',
	),
);

foreach ( $specialist_activity_cases as $case ) {
	$user_id = $fixtures[ $case['role'] ] ?? 0;
	if ( $user_id < 1 ) {
		$fail( 'Missing synthetic role fixture for specialist activity: ' . $case['id'] );
	}
	wp_set_current_user( $user_id );

	$listed = $gateway->list_available_agents();
	$listed_data = $listed instanceof WP_REST_Response ? $listed->get_data() : array();
	$listed_ids = array_map(
		static function ( $item ) {
			return (string) ( $item['id'] ?? '' );
		},
		(array) ( $listed_data['agents'] ?? array() )
	);
	if ( ! in_array( $case['id'], $listed_ids, true ) ) {
		$fail( 'The inbox did not list ' . $case['id'] . ' for its authorized ' . $case['role'] . ' role.' );
	}

	$profile = $gateway->resolve_agent_for_user( $case['id'] );
	if ( ! is_array( $profile ) ) {
		$fail( 'The inbox could not resolve specialist ' . $case['id'] . ' for ' . $case['role'] . '.' );
	}
	$available_tools = $tools_method->invoke( $gateway, $profile );
	$available_names = array_map(
		static function ( $tool ) {
			return (string) ( $tool['name'] ?? '' );
		},
		(array) $available_tools
	);
	if ( ! in_array( $case['capability'], $available_names, true ) ) {
		$fail( 'The inbox did not expose ' . $case['capability'] . ' to specialist ' . $case['id'] . '.' );
	}

	// Simulate an inbox provider function call against the actual Gateway. The
	// provider is deliberately not contacted; only the real ERP capability route
	// and server-side permissions are exercised.
	$active_agent_property->setValue( $gateway, $profile );
	try {
		$activity_result = $gateway->invoke_capability( $case['capability'], $case['arguments'] );
		$denied_result = $gateway->invoke_capability( $case['denied_capability'], array() );
	} finally {
		$active_agent_property->setValue( $gateway, null );
	}

	if ( ! is_array( $activity_result ) || empty( $activity_result['ok'] ) ) {
		$error_code = is_array( $activity_result ) ? (string) ( $activity_result['error'] ?? 'unknown_error' ) : 'invalid_result';
		$fail( 'Specialist activity failed for ' . $case['id'] . ' via ' . $case['capability'] . ': ' . $error_code );
	}
	if ( ! is_array( $denied_result ) || 'agent_capability_not_assigned' !== ( $denied_result['error'] ?? '' ) ) {
		$fail( 'Specialist ' . $case['id'] . ' was able to invoke unassigned capability ' . $case['denied_capability'] . '.' );
	}
	$pass( 'Inbox specialist ' . $case['id'] . ' completed ' . $case['capability'] . ' and denied unassigned ' . $case['denied_capability'] );
}

wp_set_current_user( 0 );
echo "STOCKLAND LIVE ROLE MATRIX E2E PASS" . PHP_EOL;

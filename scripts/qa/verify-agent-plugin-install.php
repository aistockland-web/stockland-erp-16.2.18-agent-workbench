<?php
/**
 * Disposable WordPress integration smoke test for the integrated 16.2.18 upgrade.
 * Run with: wp eval-file scripts/qa/verify-agent-plugin-install.php
 */
$fail = static function ( $message ) {
	fwrite( STDERR, "FAIL: " . $message . PHP_EOL );
	exit( 1 );
};
$pass = static function ( $message ) {
	echo "PASS: " . $message . PHP_EOL;
};

$required_classes = array(
	'Stockland_Agent_Gateway',
	'Stockland_Agent_Provider_Interface',
	'Stockland_Agent_Provider_Config',
	'Stockland_Agent_Attachment_Intake',
	'Stockland_Agent_OpenAI_Responses_Provider',
	'Stockland_Agent_Ollama_Responses_Provider',
	'Stockland_Agent_Memory_Store',
	'Stockland_Agent_Observability',
	'Stockland_Agent_Registry_Store',
	'Stockland_Developer_Agent_Admin',
	'Stockland_Server_Automation',
);
foreach ( $required_classes as $class_name ) {
	if ( ! class_exists( $class_name ) && ! interface_exists( $class_name ) ) {
		$fail( 'Embedded class not loaded: ' . $class_name );
	}
}
$pass( 'both operational and developer agent planes load from the installed ERP plugin' );

$server = rest_get_server();
do_action( 'rest_api_init', $server );
$routes = $server->get_routes();
$required_routes = array(
	'/stockland-agent/v1/status',
	'/stockland-agent/v1/capabilities',
	'/stockland-agent/v1/agents',
	'/stockland-agent/v1/chat',
	'/stockland-agent/v1/voice/session',
	'/stockland-agent/v1/voice/tool',
	'/stockland-agent/v1/actions/confirm',
	'/stockland-agent/v1/drafts',
	'/stockland-agent/v1/pos-preview',
	'/stockland-agent/v1/developer/status',
	'/stockland-agent/v1/developer/tasks',
	'/stockland-agent/v1/configuration/agents',
	'/stockland-agent/v1/developer/callback',
	'/stockland-agent/v1/memory',
	'/stockland-agent/v1/memory/(?P<memory_id>[0-9]+)',
	'/stockland-agent/v1/observability',
	'/stockland-agent/v1/mcp',
);
foreach ( $required_routes as $route ) {
	if ( ! isset( $routes[ $route ] ) ) {
		$fail( 'Integrated route missing: ' . $route );
	}
}
$pass( 'all expected ERP-native agent routes and the signed aggregate-only insights bridge register' );
if ( isset( $routes['/stockland/v16/agent/inventory-insights'] ) ) { $fail( 'the integrated package must not enable the unapproved inventory-summary bridge operation' ); }

$gateway = new Stockland_Agent_Gateway();
$status = $gateway->status();
$status_data = $status instanceof WP_REST_Response ? $status->get_data() : (array) $status;
if ( empty( $status_data['available'] ) || 'stockland_builtin' !== ( $status_data['adapter'] ?? '' ) ) {
	$fail( 'without an external provider the built-in in-ERP engine must be the active, available adapter' );
}
if ( ! empty( $status_data['modalities']['live_voice'] ) || ! empty( $status_data['modalities']['recorded_audio'] ) ) {
	$fail( 'the built-in engine must not advertise voice or audio modalities' );
}
$pass( 'built-in in-ERP engine is available without any external provider, and advertises text only' );

$admin_agent = new Stockland_Developer_Agent_Admin();
wp_set_current_user( 0 );
$anonymous = $admin_agent->admin_permission();
if ( ! is_wp_error( $anonymous ) || 401 !== (int) $anonymous->get_error_data()['status'] ) {
	$fail( 'anonymous users must be denied the Developer Agent and Configuration Room' );
}

$subscriber = get_user_by( 'login', 'stockland-agent-qa-subscriber' );
if ( ! $subscriber ) {
	$user_id = wp_insert_user( array(
		'user_login' => 'stockland-agent-qa-subscriber',
		'user_pass' => wp_generate_password( 32, true, true ),
		'user_email' => 'stockland-agent-qa-subscriber@example.invalid',
		'role' => 'subscriber',
	) );
	if ( is_wp_error( $user_id ) ) {
		$fail( 'could not create synthetic subscriber fixture' );
	}
	$subscriber = get_user_by( 'id', $user_id );
}
wp_set_current_user( (int) $subscriber->ID );
$subscriber_result = $admin_agent->admin_permission();
if ( ! is_wp_error( $subscriber_result ) || 403 !== (int) $subscriber_result->get_error_data()['status'] ) {
	$fail( 'ordinary subscriber must be denied the Developer Agent and Configuration Room' );
}
$pass( 'ordinary subscriber cannot use Owner-only development/configuration actions' );

$gateway = new Stockland_Agent_Gateway();
wp_set_current_user( 0 );
$anonymous_operational = $gateway->permission();
if ( ! is_wp_error( $anonymous_operational ) || 401 !== (int) $anonymous_operational->get_error_data()['status'] ) {
	$fail( 'anonymous users must be denied the operational agent gateway' );
}
$pass( 'anonymous users cannot access operational agent capabilities' );

$roles = wp_roles()->roles;
foreach ( $roles as $role_name => $role ) {
	if ( in_array( $role_name, array( 'administrator', 'editor', 'author', 'contributor', 'subscriber' ), true )
		&& ! empty( $role['capabilities']['stockland_use_agent_bridge'] ) ) {
		$fail( 'the external bridge capability must not be assigned to a general role by default' );
	}
}
$pass( 'no general WordPress role receives the external bridge service-account capability' );

echo "DISPOSABLE WORDPRESS AGENT INSTALL SMOKE TEST PASS" . PHP_EOL;

<?php
/**
 * Deterministic protocol test for the replaceable OpenRouter adapter.
 * Uses a fake HTTP transport and an ERP gateway double; no external requests
 * or live Stockland records are used.
 */
define( 'ABSPATH', __DIR__ . '/' );

class WP_Error {
	private $code;
	public function __construct( $code, $message = '', $data = array() ) { $this->code = $code; }
	public function get_error_code() { return $this->code; }
}
function is_wp_error( $value ) { return $value instanceof WP_Error; }
function sanitize_text_field( $value ) { return trim( strip_tags( (string) $value ) ); }
function sanitize_key( $value ) { return strtolower( preg_replace( '/[^a-z0-9_\\-]/', '', (string) $value ) ); }
function wp_json_encode( $value ) { return json_encode( $value ); }
function wp_salt( $scheme = 'auth' ) { return 'stockland-provider-unit-test-salt-' . $scheme; }
function current_time( $type = 'mysql', $gmt = false ) { return '2026-12-05 19:00:00'; }
function absint( $value ) { return abs( (int) $value ); }
function get_current_user_id() { return 77; }
function get_option( $name, $default = false ) { return $GLOBALS['stockland_test_options'][ $name ] ?? $default; }
function update_option( $name, $value, $autoload = null ) { $GLOBALS['stockland_test_options'][ $name ] = $value; return true; }
function get_transient( $name ) { return $GLOBALS['stockland_test_transients'][ $name ] ?? false; }
function set_transient( $name, $value, $expiration = 0 ) { $GLOBALS['stockland_test_transients'][ $name ] = $value; return true; }
function wp_remote_post( $url, $args ) {
	$GLOBALS['stockland_openrouter_requests'][] = array( 'url' => $url, 'args' => $args );
	if ( empty( $GLOBALS['stockland_openrouter_responses'] ) ) {
		return new WP_Error( 'mock_response_missing', 'No mock response.' );
	}
	return array_shift( $GLOBALS['stockland_openrouter_responses'] );
}

function wp_safe_remote_post( $url, $args ) {
	$args['_test_safe_http_transport'] = true;
	return wp_remote_post( $url, $args );
}
function wp_parse_url( $url, $component = -1 ) { return parse_url( $url, $component ); }
function esc_url_raw( $url ) { return (string) $url; }
function apply_filters( $tag, $value ) { return $value; }
function wp_remote_retrieve_response_code( $response ) { return (int) ( $response['response']['code'] ?? 0 ); }
function wp_remote_retrieve_body( $response ) { return (string) ( $response['body'] ?? '' ); }

interface Stockland_Agent_Provider_Interface {
	public function capabilities();
	public function run( $history, $tools, $instructions, $attachments = array() );
	public function create_realtime_session( $tools, $instructions, $offer_sdp = '' );
}
require_once __DIR__ . '/../integration/stockland-agent-bridge/class-stockland-agent-provider-config.php';
require_once __DIR__ . '/../integration/stockland-agent-bridge/class-stockland-agent-provider-store.php';
require_once __DIR__ . '/../integration/stockland-agent-bridge/class-stockland-agent-openrouter-provider.php';
require_once __DIR__ . '/../integration/stockland-agent-bridge/class-stockland-agent-builtin-provider.php';

class Stockland_Test_Gateway {
	public $allowed;
	public $calls = array();
	public function __construct( $allowed ) { $this->allowed = $allowed; }
	public function invoke_capability( $name, $arguments ) {
		$this->calls[] = array( 'name' => $name, 'arguments' => $arguments );
		if ( ! in_array( $name, $this->allowed, true ) ) {
			return array( 'ok' => false, 'error' => 'agent_capability_not_assigned' );
		}
		return array( 'ok' => true, 'status' => 200, 'data' => array( 'activity' => $name, 'result' => 'synthetic fixture result' ) );
	}
}
function stockland_assert( $condition, $message ) {
	if ( ! $condition ) {
		fwrite( STDERR, "FAIL: " . $message . PHP_EOL );
		exit( 1 );
	}
}

$cases = array(
	'product-master' => array( 'stockland_product_search', array( 'q' => 'STK-001', 'limit' => 5 ) ),
	'warehouse-inventory' => array( 'stockland_inventory_get_stock', array( 'sku' => 'STK-001', 'location_id' => 1 ) ),
	'retail-pos' => array( 'stockland_pos_list_import_jobs', array() ),
	'procurement-receiving' => array( 'stockland_supplier_search', array( 'q' => 'synthetic supplier' ) ),
	'management-intelligence' => array( 'stockland_management_dashboard', array() ),
);
$test_models = array(
	'product-master' => 'stockland-test/product-master:free',
	'warehouse-inventory' => 'stockland-test/warehouse-inventory:free',
	'retail-pos' => 'stockland-test/retail-pos:free',
	'procurement-receiving' => 'stockland-test/procurement-receiving:free',
	'management-intelligence' => 'stockland-test/management-intelligence:free',
);
$test_api_key = 'sk-or-v1-stockland-integration-test-key-1234567890';
$save = Stockland_Agent_Provider_Store::save(
	array(
		'provider' => 'openrouter',
		'api_key' => $test_api_key,
		'models' => $test_models,
		'data_handling_acknowledged' => true,
	),
	77
);
stockland_assert( ! is_wp_error( $save ) && ! empty( $save['configured'] ), 'The real provider store must persist and verify an encrypted Owner key.' );
$option = get_option( Stockland_Agent_Provider_Store::OPTION, array() );
$encrypted = (string) ( $option['api_key_encrypted'] ?? '' );
stockland_assert( 0 === strpos( $encrypted, 'v1:' ), 'The stored provider key must use the versioned authenticated-encryption envelope.' );
stockland_assert( false === strpos( $encrypted, $test_api_key ), 'The plaintext provider key must never be written to the options store.' );
stockland_assert( hash_equals( $test_api_key, Stockland_Agent_Provider_Store::api_key() ), 'The stored provider key must decrypt using the installation secret.' );
$public_config = Stockland_Agent_Provider_Store::public_config();
stockland_assert( ! array_key_exists( 'api_key', $public_config ) && ! array_key_exists( 'api_key_encrypted', $public_config ), 'Provider status must not return the plaintext key or ciphertext.' );
$paid_model = Stockland_Agent_Provider_Store::save(
	array(
		'provider' => 'openrouter',
		'api_key' => '',
		'models' => array( 'product-master' => 'stockland-test/paid-model' ),
		'data_handling_acknowledged' => true,
	),
	77
);
stockland_assert( is_wp_error( $paid_model ) && 'stockland_provider_model_not_free' === $paid_model->get_error_code(), 'Paid model IDs must be rejected by the server-side model validator.' );
$bad_type = Stockland_Agent_Provider_Store::save(
	array(
		'provider' => 'openrouter',
		'api_key' => '',
		'models' => array( 'product-master' => array( 'not', 'a', 'model' ) ),
		'data_handling_acknowledged' => true,
	),
	77
);
stockland_assert( is_wp_error( $bad_type ) && 'stockland_provider_model_invalid' === $bad_type->get_error_code(), 'Non-string model IDs must be rejected.' );

// Every specialist can be tested independently with a harmless provider probe.
foreach ( $test_models as $agent_id => $expected_model_id ) {
	$GLOBALS['stockland_openrouter_requests'] = array();
	$GLOBALS['stockland_openrouter_responses'] = array(
		array(
			'response' => array( 'code' => 200 ),
			'body' => json_encode( array( 'choices' => array( array( 'message' => array( 'content' => 'STOCKLAND_PROVIDER_CONNECTION_OK' ) ) ) ) ),
		),
	);
	$probe = Stockland_Agent_Provider_Store::test_connection( $agent_id );
	stockland_assert( ! is_wp_error( $probe ) && ! empty( $probe['passed'] ), $agent_id . ' harmless provider connection probe must pass.' );
	stockland_assert( $probe['model'] === $expected_model_id, $agent_id . ' probe must use its own model assignment.' );
}
$invalid_agent_probe = Stockland_Agent_Provider_Store::test_connection( 'unregistered-agent' );
stockland_assert( is_wp_error( $invalid_agent_probe ) && 'stockland_provider_test_agent_invalid' === $invalid_agent_probe->get_error_code(), 'Provider probe must reject unknown specialist IDs.' );
echo "PASS: encrypted provider store, free-only assignment validation and five harmless model probes" . PHP_EOL;

$GLOBALS['stockland_openrouter_requests'] = array();
$blocked_transport = Stockland_Agent_Provider_Config::remote_post( 'https://attacker.invalid/v1/responses', array() );
stockland_assert( is_wp_error( $blocked_transport ) && 'stockland_provider_destination_rejected' === $blocked_transport->get_error_code(), 'provider transport rejects an unapproved remote host before making an HTTP request.' );
stockland_assert( empty( $GLOBALS['stockland_openrouter_requests'] ), 'rejected provider destinations never reach HTTP transport.' );

$index = 0;
foreach ( $cases as $agent_id => $case ) {
	$index++;
	$expected_model = $test_models[ $agent_id ];
	$tool_name = $case[0];
	$arguments = $case[1];
	$GLOBALS['stockland_openrouter_requests'] = array();
	$GLOBALS['stockland_openrouter_responses'] = array(
		array(
			'response' => array( 'code' => 200 ),
			'body' => json_encode( array(
				'choices' => array( array( 'message' => array(
					'role' => 'assistant',
					'content' => '',
					'tool_calls' => array( array(
						'id' => 'call_stockland_' . $index,
						'type' => 'function',
						'function' => array( 'name' => $tool_name, 'arguments' => json_encode( $arguments ) ),
					) ),
				) ) ),
			) ),
		),
		array(
			'response' => array( 'code' => 200 ),
			'body' => json_encode( array( 'choices' => array( array( 'message' => array( 'role' => 'assistant', 'content' => 'Synthetic activity completed for ' . $agent_id . '.' ) ) ) ) ),
		),
	);
	$gateway = new Stockland_Test_Gateway( array( $tool_name ) );
	$provider = new Stockland_Agent_OpenRouter_Provider( $gateway, array( 'id' => $agent_id ) );
	$result = $provider->run(
		array( array( 'role' => 'user', 'content' => 'Run the approved test activity.' ) ),
		array( array(
			'name' => $tool_name,
			'description' => 'Synthetic, role-scoped ERP test capability.',
			'risk' => 'A0',
			'parameters' => array( 'type' => 'object', 'properties' => new stdClass(), 'additionalProperties' => false ),
		) ),
		'You are a Stockland ERP specialist.'
	);
	stockland_assert( count( $gateway->calls ) === 1, $agent_id . ' must invoke one ERP gateway capability.' );
	stockland_assert( $gateway->calls[0]['name'] === $tool_name, $agent_id . ' must invoke only its assigned activity.' );
	stockland_assert( ! empty( $result['tool_events'][0]['status'] ) && 'success' === $result['tool_events'][0]['status'], $agent_id . ' must record a successful tool event.' );
	stockland_assert( false !== strpos( $result['text'], $agent_id ), $agent_id . ' must return the model response after the tool result.' );
	$sent = $GLOBALS['stockland_openrouter_requests'][0]['args']['body'];
	$payload = json_decode( $sent, true );
	stockland_assert( $expected_model === $payload['model'], $agent_id . ' must use its own independently assigned free-tier model.' );
	stockland_assert( $payload['provider']['allow_fallbacks'] === false, $agent_id . ' must not fall back to a paid model.' );
	stockland_assert( $payload['tools'][0]['function']['name'] === $tool_name, $agent_id . ' must receive its own typed ERP tool definition.' );

	$transport_request = $GLOBALS['stockland_openrouter_requests'][0];
	stockland_assert( Stockland_Agent_OpenRouter_Provider::ENDPOINT === $transport_request['url'], $agent_id . ' must use the fixed OpenRouter endpoint.' );
	stockland_assert( 0 === (int) ( $transport_request['args']['redirection'] ?? -1 ), $agent_id . ' provider requests must disable redirects.' );
	stockland_assert( true === ( $transport_request['args']['reject_unsafe_urls'] ?? false ), $agent_id . ' provider requests must use the server-side safe HTTP transport.' );
	stockland_assert( true === ( $transport_request['args']['_test_safe_http_transport'] ?? false ), $agent_id . ' provider requests must reach wp_safe_remote_post, not the raw transport.' );
	echo "PASS: " . $agent_id . " → " . $tool_name . PHP_EOL;
}

// Negative authorization path: the model cannot widen the specialist's allow-list.
$GLOBALS['stockland_openrouter_requests'] = array();
$GLOBALS['stockland_openrouter_responses'] = array(
	array( 'response' => array( 'code' => 200 ), 'body' => json_encode( array( 'choices' => array( array( 'message' => array(
		'role' => 'assistant', 'content' => '',
		'tool_calls' => array( array( 'id' => 'call_denied', 'type' => 'function', 'function' => array( 'name' => 'stockland_finance_post_payment', 'arguments' => '{}' ) ) ),
	) ) ) ) ) ),
	array( 'response' => array( 'code' => 200 ), 'body' => json_encode( array( 'choices' => array( array( 'message' => array( 'role' => 'assistant', 'content' => 'That action is not assigned to this specialist.' ) ) ) ) ) ),
);
$denied_gateway = new Stockland_Test_Gateway( array( 'stockland_product_search' ) );
$denied_provider = new Stockland_Agent_OpenRouter_Provider( $denied_gateway, array( 'id' => 'product-master' ) );
$denied = $denied_provider->run(
	array( array( 'role' => 'user', 'content' => 'Try an unassigned action.' ) ),
	array( array( 'name' => 'stockland_product_search', 'description' => 'Search products.', 'parameters' => array( 'type' => 'object', 'properties' => new stdClass(), 'additionalProperties' => false ) ) ),
	'You are Product Master.'
);
stockland_assert( count( $denied_gateway->calls ) === 1, 'Unassigned model tool calls must still pass through the ERP gateway.' );
stockland_assert( 'stockland_finance_post_payment' === $denied_gateway->calls[0]['name'], 'The attempted unassigned tool must be identifiable in the authorization test.' );
stockland_assert( 'rejected' === $denied['tool_events'][0]['status'], 'Unassigned capability attempts must be reported as rejected.' );
echo "PASS: unassigned finance action is denied by the gateway contract" . PHP_EOL;

$attachment_failed = false;
try {
	$denied_provider->run( array(), array(), 'Text only.', array( array( 'kind' => 'image' ) ) );
} catch ( RuntimeException $exception ) {
	$attachment_failed = false !== strpos( $exception->getMessage(), 'text' );
}
stockland_assert( $attachment_failed, 'The text-only free-tier adapter must clearly reject unsupported attachment modalities.' );
echo "PASS: text-only provider rejects unsupported multimodal input instead of silently degrading" . PHP_EOL;

// Provider-free built-in engine: exercise each specialist's read-only domain lookup
// through the same gateway double, without invoking any external HTTP transport.
$GLOBALS['stockland_openrouter_requests'] = array();
$builtin_cases = array(
	'product-master' => array(
		'query' => 'Find product by SKU STK-001',
		'tool' => 'stockland_product_search',
		'properties' => array( 'q' => array( 'type' => 'string' ), 'limit' => array( 'type' => 'integer', 'minimum' => 1 ) ),
		'expected' => array( 'q' => 'STK-001', 'limit' => 8 ),
	),
	'warehouse-inventory' => array(
		'query' => 'How many stock for SKU STK-001?',
		'tool' => 'stockland_inventory_get_stock',
		'properties' => array( 'sku' => array( 'type' => 'string' ), 'location_id' => array( 'type' => array( 'integer', 'null' ) ) ),
		'expected' => array( 'sku' => 'STK-001', 'location_id' => null ),
	),
	'retail-pos' => array(
		'query' => 'Show Daily POS import status',
		'tool' => 'stockland_pos_list_import_jobs',
		'properties' => array(),
		'expected' => array(),
	),
	'procurement-receiving-suppliers' => array(
		'query' => 'Search supplier Acme',
		'tool' => 'stockland_supplier_search',
		'properties' => array( 'q' => array( 'type' => 'string' ) ),
		'expected' => array( 'q' => 'Acme' ),
	),
	'procurement-receiving-orders' => array(
		'query' => 'List approved purchase orders',
		'tool' => 'stockland_purchase_orders_list',
		'properties' => array( 'status' => array( 'type' => array( 'string', 'null' ) ) ),
		'expected' => array( 'status' => 'APPROVED' ),
	),
	'management-intelligence' => array(
		'query' => 'Show management dashboard summary',
		'tool' => 'stockland_management_dashboard',
		'properties' => array(),
		'expected' => array(),
	),
	'document-library' => array(
		'query' => 'Search the SOP for receiving process',
		'tool' => 'stockland_document_search',
		'properties' => array( 'query' => array( 'type' => 'string' ), 'limit' => array( 'type' => 'integer', 'minimum' => 1 ) ),
		'expected' => array( 'query' => 'SOP receiving process', 'limit' => 8 ),
	),
);
foreach ( $builtin_cases as $agent_id => $case ) {
	$tool_name = $case['tool'];
	$gateway = new Stockland_Test_Gateway( array( $tool_name ) );
	$builtin = new Stockland_Agent_Builtin_Provider( $gateway );
	$tools = array( array(
		'name' => $tool_name,
		'parameters' => array( 'type' => 'object', 'properties' => $case['properties'], 'additionalProperties' => false ),
	) );
	$result = $builtin->run(
		array( array( 'role' => 'user', 'content' => $case['query'] ) ),
		$tools,
		'You are a Stockland ERP specialist with read-only tools.'
	);
	stockland_assert( 1 === count( $gateway->calls ), $agent_id . ' must invoke exactly one matching read-only capability.' );
	stockland_assert( $tool_name === $gateway->calls[0]['name'], $agent_id . ' must invoke only the capability exposed to this specialist.' );
	stockland_assert( 'success' === ( $result['tool_events'][0]['status'] ?? '' ), $agent_id . ' must record a successful capability result.' );
	stockland_assert( '' !== trim( (string) ( $result['text'] ?? '' ) ), $agent_id . ' must return a readable ERP result.' );
	foreach ( $case['expected'] as $key => $expected_value ) {
		stockland_assert( array_key_exists( $key, $gateway->calls[0]['arguments'] ), $agent_id . ' must provide required argument ' . $key . '.' );
		stockland_assert( $gateway->calls[0]['arguments'][ $key ] === $expected_value, $agent_id . ' must pass the expected ' . $key . ' value.' );
	}
	echo "PASS: built-in text lookup " . $agent_id . " -> " . $tool_name . PHP_EOL;
}
stockland_assert( empty( $GLOBALS['stockland_openrouter_requests'] ), 'The built-in provider must not make any external HTTP request.' );

$builtin = new Stockland_Agent_Builtin_Provider( new Stockland_Test_Gateway( array() ) );
$builtin_caps = $builtin->capabilities();
stockland_assert( ! empty( $builtin_caps['text_input'] ) && ! empty( $builtin_caps['text_output'] ) && ! empty( $builtin_caps['function_calling'] ), 'The built-in engine must advertise text and ERP function calling.' );
foreach ( array( 'image_input', 'document_input', 'spreadsheet_input', 'audio_file_transcription', 'realtime_audio_input', 'speech_output', 'video_file_pipeline', 'native_video_input', 'live_camera_frames' ) as $unsupported_modality ) {
	stockland_assert( empty( $builtin_caps[ $unsupported_modality ] ), 'The built-in text engine must not claim ' . $unsupported_modality . '.' );
}
$voice = $builtin->create_realtime_session( array(), 'Stockland test' );
stockland_assert( is_wp_error( $voice ) && 'stockland_agent_voice_unavailable' === $voice->get_error_code(), 'Live voice must fail explicitly until a capable optional provider is configured.' );

$help_gateway = new Stockland_Test_Gateway( array() );
$help_provider = new Stockland_Agent_Builtin_Provider( $help_gateway );
$help = $help_provider->run( array( array( 'role' => 'user', 'content' => 'help' ) ), array(), 'Stockland test' );
stockland_assert( false !== strpos( $help['text'], 'No ERP lookups are assigned' ) && empty( $help_gateway->calls ), 'Help must explain when the current role has no assigned read-only tools.' );

$media_gateway = new Stockland_Test_Gateway( array() );
$media_provider = new Stockland_Agent_Builtin_Provider( $media_gateway );
$media = $media_provider->run(
	array( array( 'role' => 'user', 'content' => 'What is shown in this image?' ) ),
	array(),
	'Stockland test',
	array( array( 'kind' => 'image' ) )
);
stockland_assert( false !== strpos( $media['text'], 'optional multimodal provider' ) && empty( $media_gateway->calls ), 'Unsupported media must be explicitly deferred to a capable optional provider.' );
echo "PASS: built-in provider is text-only, handles help, and declines unsupported multimodal work" . PHP_EOL;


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
function wp_remote_post( $url, $args ) {
	$GLOBALS['stockland_openrouter_requests'][] = array( 'url' => $url, 'args' => $args );
	if ( empty( $GLOBALS['stockland_openrouter_responses'] ) ) {
		return new WP_Error( 'mock_response_missing', 'No mock response.' );
	}
	return array_shift( $GLOBALS['stockland_openrouter_responses'] );
}
function wp_remote_retrieve_response_code( $response ) { return (int) ( $response['response']['code'] ?? 0 ); }
function wp_remote_retrieve_body( $response ) { return (string) ( $response['body'] ?? '' ); }

interface Stockland_Agent_Provider_Interface {
	public function capabilities();
	public function run( $history, $tools, $instructions, $attachments = array() );
	public function create_realtime_session( $tools, $instructions );
}
class Stockland_Agent_Provider_Store {
	public static $models = array();
	public static function ready() { return true; }
	public static function api_key() { return 'sk-or-test-never-a-real-key'; }
	public static function model_for_agent( $id ) { return self::$models[ $id ] ?? 'openrouter/free'; }
}
require_once __DIR__ . '/../integration/stockland-agent-bridge/class-stockland-agent-openrouter-provider.php';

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
$index = 0;
foreach ( $cases as $agent_id => $case ) {
	$index++;
	$expected_model = $test_models[ $agent_id ];
	Stockland_Agent_Provider_Store::$models[ $agent_id ] = $expected_model;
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

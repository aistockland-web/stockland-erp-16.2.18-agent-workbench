<?php
/**
 * Disposable integration test for encrypted per-agent provider routes.
 *
 * @package Stockland_ERP_QA
 */
if ( ! defined( 'ABSPATH' ) || ! class_exists( 'Stockland_Agent_Route_Store' ) || ! class_exists( 'Stockland_Agent_Provider_Config' ) ) {
	fwrite( STDERR, "FAIL: WordPress and the agent route/provider classes must be loaded.\n" );
	exit( 1 );
}
function stockland_route_assert( $condition, $message ) {
	if ( ! $condition ) {
		fwrite( STDERR, 'FAIL: ' . $message . PHP_EOL );
		exit( 1 );
	}
	echo 'PASS: ' . $message . PHP_EOL;
}

const STOCKLAND_ROUTE_QA_AGENTS = array(
	'product-master',
	'warehouse-inventory',
	'retail-pos',
	'procurement-receiving',
	'management-intelligence',
);

delete_option( Stockland_Agent_Route_Store::OPTION );
wp_set_current_user( max( 1, get_current_user_id() ) );

$payload = array(
	'schema_version' => '1.0.0',
	'data_handling_acknowledged' => true,
	'routes' => array(),
);
$secrets = array();
foreach ( STOCKLAND_ROUTE_QA_AGENTS as $index => $agent_id ) {
	$secret = 'sk-route-qa-' . $index . '-0123456789abcdef';
	$secrets[ $agent_id ] = $secret;
	$payload['routes'][ $agent_id ] = array(
		'enabled' => true,
		'protocol' => 0 === $index ? 'anthropic_messages' : ( 2 === $index ? 'openai_responses' : 'openai_chat_completions' ),
		'auth_mode' => 0 === $index ? 'anthropic' : ( 1 === $index ? 'cloudflare_ai_gateway_rest' : 'bearer' ),
		'provider' => 0 === $index ? 'anthropic' : ( 1 === $index ? 'cloudflare_ai_gateway' : ( 2 === $index ? 'openai_responses' : 'qa-compatible-' . ( $index + 1 ) ) ),
		'gateway_id' => 1 === $index ? 'default' : '',
		'label' => 0 === $index ? 'Anthropic QA route' : ( 1 === $index ? 'Cloudflare AI Gateway QA route' : 'QA provider route ' . ( $index + 1 ) ),
		'endpoint' => 0 === $index ? 'https://api.anthropic.com/v1/messages' : ( 1 === $index ? 'https://api.cloudflare.com/client/v4/accounts/e74b389577416bb02b84ee0027581ce9/ai/v1/chat/completions' : ( 2 === $index ? 'https://api.openai.com/v1/responses' : 'https://api.openai.com/v1/stockland-qa/' . $agent_id ) ),
		'model' => 1 === $index ? '@cf/meta/llama-3.3-70b-instruct-fp8-fast' : ( 2 === $index ? 'gpt-6.1-terra' : 'qa/model-' . ( $index + 1 ) ),
		'api_key' => $secret,
		'function_calling' => true,
	);
}
$saved = Stockland_Agent_Route_Store::save( $payload, get_current_user_id() );
stockland_route_assert( ! is_wp_error( $saved ), 'Owner can save five independent HTTPS routes with separate model IDs and credentials' );
stockland_route_assert( 5 === (int) $saved['configured_agent_count'], 'all five independently configured routes report ready' );

// A provider switch must never inherit the previous provider's encrypted credential.
$switched_payload = $payload;
$switched_payload['routes']['product-master'] = array(
	'enabled' => false,
	'protocol' => 'openai_responses',
	'auth_mode' => 'bearer',
	'provider' => 'openai_responses',
	'gateway_id' => '',
	'label' => 'OpenAI Responses QA route',
	'endpoint' => 'https://api.openai.com/v1/responses',
	'model' => 'gpt-6.2-sol',
	'api_key' => '',
	'function_calling' => true,
);
$switched = Stockland_Agent_Route_Store::save( $switched_payload, get_current_user_id() );
$switched_option = get_option( Stockland_Agent_Route_Store::OPTION, array() );
stockland_route_assert(
	! is_wp_error( $switched ) && empty( $switched_option['routes']['product-master']['api_key_encrypted'] ) && empty( $switched['routes']['product-master']['api_key_present'] ),
	'changing a specialist provider clears the previous provider credential instead of carrying it into the new route'
);
$saved = Stockland_Agent_Route_Store::save( $payload, get_current_user_id() );
stockland_route_assert( ! is_wp_error( $saved ) && 5 === (int) $saved['configured_agent_count'], 'the original five encrypted routes can be restored after the credential-isolation check' );

$raw = (string) wp_json_encode( get_option( Stockland_Agent_Route_Store::OPTION, array() ) );
$public = (string) wp_json_encode( $saved );
$secrets_absent = true;
foreach ( $secrets as $secret ) {
	if ( false !== strpos( $raw, $secret ) || false !== strpos( $public, $secret ) ) {
		$secrets_absent = false;
	}
}
stockland_route_assert( $secrets_absent, 'plaintext provider tokens are absent from the database option and public configuration response' );
stockland_route_assert( false !== strpos( $raw, 'api_key_encrypted' ) && false !== strpos( $raw, 'v1:' ), 'each route token is stored as authenticated ciphertext' );

$independent = true;
$previous = array();
foreach ( STOCKLAND_ROUTE_QA_AGENTS as $agent_id ) {
	$route = Stockland_Agent_Route_Store::route_for_agent( $agent_id );
	if ( ! is_array( $route ) || $route['api_key'] !== $secrets[ $agent_id ] ) {
		$independent = false;
		continue;
	}
	$previous[] = $route['endpoint'];
}
stockland_route_assert( $independent && 5 === count( array_unique( $previous ) ), 'the runtime resolves five distinct endpoints and decrypts only each specialist credential' );

$bad = $payload;
$bad['routes']['product-master']['protocol'] = 'unsupported_wire_format';
$rejected = Stockland_Agent_Route_Store::save( $bad, get_current_user_id() );
stockland_route_assert( is_wp_error( $rejected ) && 'stockland_route_protocol_invalid' === $rejected->get_error_code(), 'unknown provider request protocols are rejected rather than guessed from the URL' );

$bad = $payload;
$bad['routes']['product-master']['endpoint'] = 'http://api.openai.com/v1/responses';
$rejected = Stockland_Agent_Route_Store::save( $bad, get_current_user_id() );
stockland_route_assert( is_wp_error( $rejected ) && 'stockland_route_endpoint_invalid' === $rejected->get_error_code(), 'plain HTTP provider routes are rejected' );

$bad = $payload;
$bad['routes']['product-master']['endpoint'] = 'https://127.0.0.1/private';
$rejected = Stockland_Agent_Route_Store::save( $bad, get_current_user_id() );
stockland_route_assert( is_wp_error( $rejected ) && 'stockland_route_endpoint_invalid' === $rejected->get_error_code(), 'loopback and private-address routes are rejected' );

$bad = $payload;
$bad['routes']['product-master']['function_calling'] = false;
$rejected = Stockland_Agent_Route_Store::save( $bad, get_current_user_id() );
stockland_route_assert( is_wp_error( $rejected ) && 'stockland_route_tools_required' === $rejected->get_error_code(), 'enabled operational routes cannot use a model without function calling' );

$bad = $payload;
unset( $bad['routes']['management-intelligence'] );
$rejected = Stockland_Agent_Route_Store::save( $bad, get_current_user_id() );
stockland_route_assert( is_wp_error( $rejected ) && 'stockland_routes_five_agents_required' === $rejected->get_error_code(), 'partial route JSON cannot silently disable or omit one of the five specialists' );

$expected_routes = $payload['routes'];
$http_calls = array();
$invalid_openai_probe = false;
add_filter(
	'pre_http_request',
	static function ( $preempt, $args, $url ) use ( &$http_calls, &$invalid_openai_probe ) {
		$request = json_decode( (string) ( $args['body'] ?? '' ), true );
		if ( false !== strpos( $url, '/v1/responses' ) ) {
			$body = array(
				'id' => 'resp_stockland_route_test',
				'object' => 'response',
				'model' => (string) ( $request['model'] ?? 'qa-model' ),
				'output' => array(
					array( 'type' => 'function_call', 'call_id' => 'call_stockland_responses_probe', 'name' => 'stockland_provider_route_probe', 'arguments' => $invalid_openai_probe ? '{"passed":false}' : '{"passed":true}' ),
				),
			);
		} elseif ( false !== strpos( $url, '/v1/messages' ) ) {
			$body = array(
				'id' => 'msg_stockland_route_test',
				'type' => 'message',
				'role' => 'assistant',
				'model' => (string) ( $request['model'] ?? 'qa-model' ),
				'content' => array(
					array( 'type' => 'tool_use', 'id' => 'toolu_stockland_route_probe', 'name' => 'stockland_provider_route_probe', 'input' => array( 'passed' => true ) ),
				),
				'stop_reason' => 'tool_use',
			);
		} else {
			$body = array(
				'choices' => array(
					array( 'message' => array(
						'tool_calls' => array(
							array( 'id' => 'call_stockland_route_probe', 'type' => 'function', 'function' => array( 'name' => 'stockland_provider_route_probe', 'arguments' => $invalid_openai_probe ? '{"passed":false}' : '{"passed":true}' ) ),
						),
					) ),
				),
			);
		}
		$http_calls[] = array( 'url' => $url, 'args' => $args, 'payload' => $request );
		return array(
			'headers' => array( 'content-type' => 'application/json' ),
			'body' => wp_json_encode( $body ),
			'response' => array( 'code' => 200, 'message' => 'OK' ),
			'cookies' => array(),
			'filename' => null,
		);
	},
	10,
	3
);

// A newly saved provider can be probed before it is enabled.
$draft_payload = $payload;
foreach ( $draft_payload['routes'] as &$draft_route ) {
	$draft_route['enabled'] = false;
}
unset( $draft_route );
$draft_saved = Stockland_Agent_Route_Store::save( $draft_payload, get_current_user_id() );
stockland_route_assert(
	! is_wp_error( $draft_saved ) && 0 === (int) $draft_saved['configured_agent_count'] && 5 === (int) $draft_saved['credentialed_agent_count'],
	'all five routes can be stored disabled with encrypted tokens before the connection probe'
);
$draft_probe = Stockland_Agent_Route_Store::test_connection( 'warehouse-inventory' );
stockland_route_assert( ! is_wp_error( $draft_probe ) && ! empty( $draft_probe['passed'] ), 'a disabled Cloudflare AI Gateway route can complete a real protocol-specific test before enablement' );
delete_transient( 'stockland_route_test_' . absint( get_current_user_id() ) . '_warehouse-inventory' );
$http_calls = array();
$restored_saved = Stockland_Agent_Route_Store::save( $payload, get_current_user_id() );
stockland_route_assert( ! is_wp_error( $restored_saved ) && 5 === (int) $restored_saved['configured_agent_count'], 'the original enabled test matrix can be restored after pre-enable draft testing' );

$all_probes_passed = true;
foreach ( STOCKLAND_ROUTE_QA_AGENTS as $agent_id ) {
	$result = Stockland_Agent_Route_Store::test_connection( $agent_id );
	if ( is_wp_error( $result ) || empty( $result['passed'] ) ) {
		$all_probes_passed = false;
	}
}
stockland_route_assert( $all_probes_passed && 5 === count( $http_calls ), 'all five independent provider routes complete protocol-specific function-calling handshakes using local HTTP fixtures' );

$openai_agent_id = '';
foreach ( $expected_routes as $candidate_id => $candidate_route ) {
    if ( 'openai_chat_completions' === ( $candidate_route['protocol'] ?? '' ) ) { $openai_agent_id = $candidate_id; break; }
}
stockland_route_assert( '' !== $openai_agent_id, 'the route fixture includes an OpenAI-compatible specialist for negative probe validation' );
delete_transient( 'stockland_route_test_' . absint( get_current_user_id() ) . '_' . $openai_agent_id );
$invalid_openai_probe = true;
$invalid_probe_result = Stockland_Agent_Route_Store::test_connection( $openai_agent_id );
stockland_route_assert(
    is_wp_error( $invalid_probe_result ) && 'stockland_route_tool_call_test_failed' === $invalid_probe_result->get_error_code(),
    'an OpenAI-compatible function name with a false probe argument is rejected'
);

remove_all_filters( 'pre_http_request' );

// Five normal handshakes plus one deliberate false-tool-result probe on an OpenAI route.
$dispatches_match = ( count( STOCKLAND_ROUTE_QA_AGENTS ) + 1 ) === count( $http_calls );
$protocols_match = true;
$dispatch_diagnostics = array();
foreach ( $http_calls as $index => $call ) {
	$agent_id = STOCKLAND_ROUTE_QA_AGENTS[ $index ] ?? ( count( STOCKLAND_ROUTE_QA_AGENTS ) === $index ? $openai_agent_id : '' );
	$expected_route = '' !== $agent_id ? ( $expected_routes[ $agent_id ] ?? array() ) : array();
	$headers = $call['args']['headers'] ?? array();
	$request_payload = is_array( $call['payload'] ?? null ) ? $call['payload'] : array();
	// pre_http_request receives the final arguments passed to wp_safe_remote_post().
	// Read those exact dispatched arguments: http_request_args runs after the preempt hook.
	$safe = is_array( $call['args'] ?? null ) ? $call['args'] : array();
	$is_anthropic = 'anthropic_messages' === ( $expected_route['protocol'] ?? '' );
	$is_cloudflare_gateway_rest = 'cloudflare_ai_gateway_rest' === ( $expected_route['auth_mode'] ?? '' );
	$is_openai_responses = 'openai_responses' === ( $expected_route['protocol'] ?? '' );
	if ( '' === $agent_id
		|| ! isset( $expected_route['endpoint'] )
		|| $call['url'] !== $expected_route['endpoint']
		|| 0 !== (int) ( $safe['redirection'] ?? -1 )
		|| true !== ( $safe['reject_unsafe_urls'] ?? false ) ) {
		$dispatches_match = false;
		$dispatch_diagnostics[] = array(
			'agent_id' => $agent_id,
			'actual_url' => (string) $call['url'],
			'expected_url' => (string) $expected_route['endpoint'],
			'redirection' => $safe['redirection'] ?? null,
			'reject_unsafe_urls' => $safe['reject_unsafe_urls'] ?? null,
		);
	}
	if ( $is_anthropic ) {
		if ( (string) ( $headers['x-api-key'] ?? '' ) !== $secrets[ $agent_id ]
			|| '2023-06-01' !== (string) ( $headers['anthropic-version'] ?? '' )
			|| isset( $headers['Authorization'] )
			|| (string) ( $request_payload['model'] ?? '' ) !== $expected_route['model']
			|| empty( $request_payload['tools'][0]['input_schema'] )
			|| 'tool' !== (string) ( $request_payload['tool_choice']['type'] ?? '' ) ) {
			$protocols_match = false;
		}
	} elseif ( $is_openai_responses ) {
		if ( 'Bearer ' . $secrets[ $agent_id ] !== (string) ( $headers['Authorization'] ?? '' )
			|| isset( $headers['x-api-key'] )
			|| isset( $headers['cf-aig-authorization'] )
			|| (string) ( $request_payload['model'] ?? '' ) !== 'gpt-6.1-terra'
			|| 'STOCKLAND_PROVIDER_TOOL_CALL_TEST' !== (string) ( $request_payload['input'] ?? '' )
			|| empty( $request_payload['tools'][0]['parameters'] )
			|| 'function' !== (string) ( $request_payload['tools'][0]['type'] ?? '' )
			|| 'stockland_provider_route_probe' !== (string) ( $request_payload['tools'][0]['name'] ?? '' )
			|| 'function' !== (string) ( $request_payload['tool_choice']['type'] ?? '' )
			|| 'stockland_provider_route_probe' !== (string) ( $request_payload['tool_choice']['name'] ?? '' )
			|| false !== ( $request_payload['store'] ?? true ) ) {
			$protocols_match = false;
		}
	} elseif ( $is_cloudflare_gateway_rest ) {
		if ( 'Bearer ' . $secrets[ $agent_id ] !== (string) ( $headers['Authorization'] ?? '' )
			|| 'default' !== (string) ( $headers['cf-aig-gateway-id'] ?? '' )
			|| (string) ( $request_payload['model'] ?? '' ) !== '@cf/meta/llama-3.3-70b-instruct-fp8-fast'
			|| empty( $request_payload['tools'][0]['function']['parameters'] )
			|| 'function' !== (string) ( $request_payload['tool_choice']['type'] ?? '' )
			|| 'stockland_provider_route_probe' !== (string) ( $request_payload['tool_choice']['function']['name'] ?? '' )
			|| isset( $headers['cf-aig-authorization'] )
			|| isset( $headers['x-api-key'] ) ) {
			$protocols_match = false;
		}
	} else {
		if ( 'Bearer ' . $secrets[ $agent_id ] !== (string) ( $headers['Authorization'] ?? '' )
			|| isset( $headers['x-api-key'] )
			|| isset( $headers['cf-aig-authorization'] )
			|| (string) ( $request_payload['model'] ?? '' ) !== $expected_route['model']
			|| empty( $request_payload['tools'][0]['function']['parameters'] )
			|| 'function' !== (string) ( $request_payload['tool_choice']['type'] ?? '' )
			|| 'stockland_provider_route_probe' !== (string) ( $request_payload['tool_choice']['function']['name'] ?? '' )
			|| isset( $request_payload['provider'] ) ) {
			$protocols_match = false;
		}
	}
}
if ( ! $dispatches_match ) {
	echo 'ROUTE_DISPATCH_DIAGNOSTICS=' . wp_json_encode( $dispatch_diagnostics ) . PHP_EOL;
}
stockland_route_assert( $dispatches_match, 'provider routes preserve the Owner-selected exact HTTPS endpoint, disable redirects and keep WordPress safe-URL validation active' );
stockland_route_assert( $protocols_match, 'Cloudflare Chat Completions, OpenAI Responses and Anthropic Messages routes use their protocol-specific payloads and credential headers' );

delete_option( Stockland_Agent_Route_Store::OPTION );
echo "PASS: five-agent provider route integration complete\n";

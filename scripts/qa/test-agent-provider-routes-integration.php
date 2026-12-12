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
		'protocol' => 0 === $index ? 'anthropic_messages' : 'openai_chat_completions',
		'provider' => 0 === $index ? 'anthropic' : 'qa-compatible-' . ( $index + 1 ),
		'label' => 'QA provider route ' . ( $index + 1 ),
		'endpoint' => 0 === $index ? 'https://api.anthropic.com/v1/messages' : 'https://api.openai.com/v1/stockland-qa/' . $agent_id,
		'model' => 'qa/model-' . ( $index + 1 ),
		'api_key' => $secret,
		'function_calling' => true,
	);
}
$saved = Stockland_Agent_Route_Store::save( $payload, get_current_user_id() );
stockland_route_assert( ! is_wp_error( $saved ), 'Owner can save five independent HTTPS routes with separate model IDs and credentials' );
stockland_route_assert( 5 === (int) $saved['configured_agent_count'], 'all five independently configured routes report ready' );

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
		if ( false !== strpos( $url, '/v1/messages' ) ) {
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
	} else {
		if ( 'Bearer ' . $secrets[ $agent_id ] !== (string) ( $headers['Authorization'] ?? '' )
			|| isset( $headers['x-api-key'] )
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
stockland_route_assert( $protocols_match, 'Cloudflare/OpenAI-compatible and direct Anthropic Messages routes use their distinct payloads and credential headers' );

// The hosted Stockland inference endpoint is intentionally public and keyless.
$public_endpoint = 'https://stockland-agent-router.aistockland.workers.dev/v1/chat/completions';
$public_payload = array(
    'schema_version' => '1.0.0',
    'data_handling_acknowledged' => true,
    'routes' => array(),
);
foreach ( STOCKLAND_ROUTE_QA_AGENTS as $agent_id ) {
    $public_payload['routes'][ $agent_id ] = array(
        'enabled' => true,
        'protocol' => 'openai_chat_completions',
        'provider' => 'cloudflare_workers_ai_public',
        'label' => 'Stockland public Cloudflare Workers AI',
        'endpoint' => $public_endpoint,
        'model' => '@cf/zai-org/glm-4.7-flash',
        'api_key' => '',
        'function_calling' => true,
    );
}
$public_saved = Stockland_Agent_Route_Store::save( $public_payload, get_current_user_id() );
stockland_route_assert(
    ! is_wp_error( $public_saved ) && 5 === (int) $public_saved['configured_agent_count'],
    'the five preconfigured public Cloudflare routes save and report ready with no provider API keys'
);
$public_runtime = array();
foreach ( STOCKLAND_ROUTE_QA_AGENTS as $agent_id ) {
    $route = Stockland_Agent_Route_Store::route_for_agent( $agent_id );
    $public_runtime[] = is_array( $route ) && '' === (string) $route['api_key']
        && 'cloudflare_workers_ai_public' === (string) $route['provider']
        && $public_endpoint === (string) $route['endpoint'];
}
stockland_route_assert(
    5 === count( array_filter( $public_runtime ) ),
    'each specialist resolves the exact public endpoint with an empty credential'
);

$bad_public = $public_payload;
$bad_public['routes']['product-master']['endpoint'] = 'https://example.com/v1/chat/completions';
$bad_public_result = Stockland_Agent_Route_Store::save( $bad_public, get_current_user_id() );
stockland_route_assert(
    is_wp_error( $bad_public_result ) && 'stockland_route_public_endpoint_invalid' === $bad_public_result->get_error_code(),
    'the keyless Cloudflare provider cannot be redirected to an arbitrary endpoint'
);
$bad_public = $public_payload;
$bad_public['routes']['product-master']['api_key'] = 'unexpected-public-route-key-0123456789';
$bad_public_result = Stockland_Agent_Route_Store::save( $bad_public, get_current_user_id() );
stockland_route_assert(
    is_wp_error( $bad_public_result ) && 'stockland_route_public_key_not_allowed' === $bad_public_result->get_error_code(),
    'the public route rejects unnecessary API keys rather than storing or exposing them'
);

$public_http_calls = array();
add_filter(
    'pre_http_request',
    static function ( $preempt, $args, $url ) use ( &$public_http_calls ) {
        $request = json_decode( (string) ( $args['body'] ?? '' ), true );
        $public_http_calls[] = array( 'url' => $url, 'args' => $args, 'payload' => $request );
        return array(
            'headers' => array( 'content-type' => 'application/json' ),
            'body' => wp_json_encode( array(
                'choices' => array(
                    array( 'message' => array(
                        'tool_calls' => array(
                            array(
                                'id' => 'call_stockland_public_probe',
                                'type' => 'function',
                                'function' => array(
                                    'name' => 'stockland_provider_route_probe',
                                    'arguments' => '{"passed":true}',
                                ),
                            ),
                        ),
                    ) ),
                ),
            ) ),
            'response' => array( 'code' => 200, 'message' => 'OK' ),
            'cookies' => array(),
            'filename' => null,
        );
    },
    10,
    3
);
$public_probes_passed = true;
foreach ( STOCKLAND_ROUTE_QA_AGENTS as $agent_id ) {
    delete_transient( 'stockland_route_test_' . absint( get_current_user_id() ) . '_' . $agent_id );
    $result = Stockland_Agent_Route_Store::test_connection( $agent_id );
    if ( is_wp_error( $result ) || empty( $result['passed'] ) ) { $public_probes_passed = false; }
}
$public_requests_are_keyless = 5 === count( $public_http_calls );
foreach ( $public_http_calls as $call ) {
    $headers = is_array( $call['args']['headers'] ?? null ) ? $call['args']['headers'] : array();
    if ( $call['url'] !== $public_endpoint || isset( $headers['Authorization'] ) || isset( $headers['x-api-key'] ) ) {
        $public_requests_are_keyless = false;
    }
}
stockland_route_assert(
    $public_probes_passed && $public_requests_are_keyless,
    'all five route test handshakes dispatch to the configured endpoint without Authorization or API-key headers'
);
remove_all_filters( 'pre_http_request' );

delete_option( Stockland_Agent_Route_Store::OPTION );
echo "PASS: five-agent provider route integration complete\n";

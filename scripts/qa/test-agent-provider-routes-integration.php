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
		'provider' => 'qa-compatible-' . ( $index + 1 ),
		'label' => 'QA provider route ' . ( $index + 1 ),
		'endpoint' => 'https://api.openai.com/v1/stockland-qa/' . $agent_id,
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
add_filter(
	'pre_http_request',
	static function ( $preempt, $args, $url ) use ( &$http_calls ) {
		$http_calls[] = array( 'url' => $url, 'args' => $args );
		return array(
			'headers' => array( 'content-type' => 'application/json' ),
			'body' => wp_json_encode( array(
				'choices' => array(
					array(
						'message' => array(
							'tool_calls' => array(
								array( 'function' => array( 'name' => 'stockland_provider_route_probe' ) ),
							),
						),
					),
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

$all_probes_passed = true;
foreach ( STOCKLAND_ROUTE_QA_AGENTS as $agent_id ) {
	$result = Stockland_Agent_Route_Store::test_connection( $agent_id );
	if ( is_wp_error( $result ) || empty( $result['passed'] ) ) {
		$all_probes_passed = false;
	}
}
remove_all_filters( 'pre_http_request' );
stockland_route_assert( $all_probes_passed && 5 === count( $http_calls ), 'all five providers complete an actual OpenAI-compatible function-calling handshake using local HTTP fixtures' );

$dispatches_match = true;
foreach ( $http_calls as $index => $call ) {
	$agent_id = STOCKLAND_ROUTE_QA_AGENTS[ $index ];
	$expected_url = $expected_routes[ $agent_id ]['endpoint'];
	$headers = $call['args']['headers'] ?? array();
	$authorization = (string) ( $headers['Authorization'] ?? '' );
	$request_payload = json_decode( (string) ( $call['args']['body'] ?? '' ), true );
	if ( $call['url'] !== $expected_url || 'Bearer ' . $secrets[ $agent_id ] !== $authorization
		|| ! is_array( $request_payload ) || isset( $request_payload['provider'] )
		|| 0 !== (int) ( $call['args']['redirection'] ?? -1 )
		|| true !== ( $call['args']['reject_unsafe_urls'] ?? false ) ) {
		$dispatches_match = false;
	}
}
stockland_route_assert( $dispatches_match, 'each compatible route uses the standard chat-completions payload, its saved endpoint and credential, redirects disabled and safe URL checks enabled' );

delete_option( Stockland_Agent_Route_Store::OPTION );
echo "PASS: five-agent provider route integration complete\n";

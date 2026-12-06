<?php
/**
 * Disposable integration contract for the server-mediated Realtime WebRTC handshake.
 * The provider is replaced with a deterministic HTTP response; no external call is made.
 *
 * @package Stockland_ERP_QA
 */
if ( ! defined( 'ABSPATH' ) || ! class_exists( 'Stockland_Agent_Gateway' ) || ! class_exists( 'Stockland_Agent_Provider_Config' ) ) {
	fwrite( STDERR, "FAIL: WordPress and the integrated Agent provider must be loaded.\n" );
	exit( 1 );
}
if ( 'yes' !== (string) getenv( 'STOCKLAND_DISPOSABLE_SITE' ) ) {
	fwrite( STDERR, "FAIL: Realtime integration tests are restricted to a disposable ERP site.\n" );
	exit( 1 );
}
$assert = static function ( $condition, $message ) {
	if ( ! $condition ) {
		fwrite( STDERR, 'FAIL: ' . $message . PHP_EOL );
		exit( 1 );
	}
	echo 'PASS: ' . $message . PHP_EOL;
};

global $wpdb;
$owner_id = 0;
if ( class_exists( 'Stockland_DB' ) ) {
	$owner_id = (int) Stockland_DB::read_var(
		$wpdb->prepare(
			"SELECT wp_user_id FROM %i WHERE role='owner' AND is_active=1 ORDER BY id ASC LIMIT 1",
			Stockland_DB::table( 'users' )
		)
	);
}
if ( ! $owner_id ) {
	$admins = get_users( array( 'role' => 'administrator', 'number' => 1, 'fields' => 'ID' ) );
	$owner_id = ! empty( $admins ) ? absint( $admins[0] ) : 0;
}
$assert( $owner_id > 0, 'synthetic Owner account is available' );
wp_set_current_user( $owner_id );

delete_option( Stockland_Agent_Provider_Config::OPTION );
$settings = Stockland_Agent_Provider_Config::save_settings(
	array(
		'adapter' => 'openai_responses',
		'endpoint' => 'https://api.openai.com/v1/responses',
		'allowed_hosts' => 'api.openai.com',
		'model' => 'qa-responses-model',
		'transcription_model' => 'gpt-transcribe',
		'realtime_model' => 'gpt-realtime-2.1',
		'api_key' => 'sk-test-stockland-realtime-only-not-a-real-key',
		'enabled' => true,
		'data_handling_acknowledged' => true,
	)
);
$assert( ! is_wp_error( $settings ), 'Owner can configure the synthetic OpenAI Responses and Realtime adapter' );
$assert( Stockland_Agent_Provider_Config::ready(), 'Responses provider is ready with its synthetic server credential' );
$assert( Stockland_Agent_Provider_Config::realtime_ready(), 'Realtime voice is ready only when its model and server endpoint are configured' );
$assert( '' !== Stockland_Agent_Provider_Config::transcription_endpoint(), 'recorded-audio transcription endpoint resolves from the configured Responses endpoint' );

$captured = array();
add_filter(
	'pre_http_request',
	static function ( $pre, $args, $url ) use ( &$captured ) {
		if ( false === strpos( (string) $url, '/v1/realtime/calls' ) ) {
			return $pre;
		}
		$captured = array( 'url' => (string) $url, 'args' => $args );
		return array(
			'headers' => array( 'content-type' => 'application/sdp' ),
			'body' => "v=0\r\no=stockland-qa 1 1 IN IP4 127.0.0.1\r\ns=Stockland QA Answer\r\nt=0 0\r\n",
			'response' => array( 'code' => 201, 'message' => 'Created' ),
			'cookies' => array(),
			'filename' => null,
		);
	},
	10,
	3
);

$request = new WP_REST_Request( 'POST', '/stockland-agent/v1/voice/session' );
$request->set_param( 'agent_id', 'product-master' );
$request->set_param( 'sdp', "v=0\r\no=stockland-browser 1 1 IN IP4 127.0.0.1\r\ns=Stockland QA Offer\r\nt=0 0\r\n" );
$gateway = new Stockland_Agent_Gateway();
$result = $gateway->voice_session( $request );
$assert( ! is_wp_error( $result ), 'authorized Owner can establish a Realtime WebRTC session' );
$data = $result instanceof WP_REST_Response ? $result->get_data() : $result;
$assert( is_array( $data ) && 'product-master' === ( $data['agent_id'] ?? '' ), 'voice session remains bound to the selected specialist' );
$assert( isset( $data['answer_sdp'] ) && 0 === strpos( (string) $data['answer_sdp'], 'v=0' ), 'ERP returns the provider SDP answer to the authenticated browser' );
$assert( ! isset( $data['ephemeral_key'] ) && ! isset( $data['api_key'] ) && ! isset( $data['calls_endpoint'] ), 'provider credentials and external call URL are never returned to browser JavaScript' );
$assert( false !== strpos( (string) ( $captured['url'] ?? '' ), 'https://api.openai.com/v1/realtime/calls' ), 'Realtime call is sent to the server-configured provider endpoint' );
$body = (string) ( $captured['args']['body'] ?? '' );
$assert( false !== strpos( $body, 'name="sdp"' ) && false !== strpos( $body, 'Stockland QA Offer' ), 'browser SDP offer is passed to the provider through the ERP server' );
$assert( false !== strpos( $body, 'name="session"' ) && false !== strpos( $body, 'gpt-realtime-2.1' ), 'Realtime session uses the Owner-configured model and session envelope' );
$authorization = (string) ( $captured['args']['headers']['Authorization'] ?? '' );
$assert( 'Bearer sk-test-stockland-realtime-only-not-a-real-key' === $authorization, 'only the ERP server attaches the synthetic provider credential' );
$assert( false === strpos( wp_json_encode( $data ), 'sk-test-stockland-realtime-only-not-a-real-key' ), 'provider credential does not appear in the REST response' );

echo "PASS: server-mediated Realtime WebRTC integration complete\n";

<?php
/**
 * Disposable integration test for Owner-entered AI provider settings.
 *
 * @package Stockland_ERP_QA
 */
if ( ! defined( 'ABSPATH' ) || ! class_exists( 'Stockland_Agent_Provider_Config' ) ) {
	fwrite( STDERR, "FAIL: WordPress and the provider config class must be loaded.\n" );
	exit( 1 );
}
function stockland_provider_assert( $condition, $message ) {
	if ( ! $condition ) {
		fwrite( STDERR, 'FAIL: ' . $message . PHP_EOL );
		exit( 1 );
	}
	echo 'PASS: ' . $message . PHP_EOL;
}
delete_option( Stockland_Agent_Provider_Config::OPTION );
if ( class_exists( 'Stockland_Agent_Provider_Store' ) ) {
	delete_option( Stockland_Agent_Provider_Store::OPTION );
}
putenv( 'STOCKLAND_AGENT_PROVIDER_ADAPTER' );
putenv( 'STOCKLAND_AGENT_API_KEY' );

$bad = Stockland_Agent_Provider_Config::save_settings( array( 'adapter' => 'no_such_adapter' ) );
stockland_provider_assert( is_wp_error( $bad ), 'unknown adapter is rejected' );
$bad = Stockland_Agent_Provider_Config::save_settings( array( 'model' => 'bad model; drop' ) );
stockland_provider_assert( is_wp_error( $bad ), 'malformed model name is rejected' );
$bad = Stockland_Agent_Provider_Config::save_settings( array( 'endpoint' => 'http://api.example.com/v1/responses' ) );
stockland_provider_assert( is_wp_error( $bad ), 'plain-http endpoint is rejected' );
$bad = Stockland_Agent_Provider_Config::save_settings( array( 'endpoint' => 'https://127.0.0.1/v1/responses' ) );
stockland_provider_assert( is_wp_error( $bad ), 'private-address endpoint is rejected' );
stockland_provider_assert( '' === (string) ( get_option( Stockland_Agent_Provider_Config::OPTION, array() )['endpoint'] ?? '' ), 'a rejected endpoint is not persisted' );

if ( class_exists( 'Stockland_Agent_Provider_Store' ) ) {
	$store_result = Stockland_Agent_Provider_Store::save(
		array(
			'provider' => 'openrouter',
			'api_key' => 'sk-test-openrouter-QA-0123456789abcdef',
			'models' => Stockland_Agent_Provider_Store::default_models(),
			'data_handling_acknowledged' => true,
		),
		max( 1, get_current_user_id() )
	);
	stockland_provider_assert( ! is_wp_error( $store_result ), 'five specialist OpenRouter settings can be saved independently' );
	stockland_provider_assert( 'openrouter' === Stockland_Agent_Provider_Config::adapter_id(), 'OpenRouter is used as the fallback only when no explicit adapter is selected' );
}

$secret = 'sk-test-QA-0123456789abcdef';
$view   = Stockland_Agent_Provider_Config::save_settings(
	array(
		'adapter'  => 'openai_responses',
		'endpoint' => 'https://api.openai.com/v1/responses',
		'model'    => 'qa-model-1',
		'api_key'  => $secret,
		'enabled'  => true,
	)
);
stockland_provider_assert( ! is_wp_error( $view ), 'valid provider settings are saved' );
stockland_provider_assert( 'openai_responses' === Stockland_Agent_Provider_Config::adapter_id(), 'an explicit Owner-selected multimodal adapter takes precedence over a configured OpenRouter fallback' );
stockland_provider_assert( true === $view['api_key']['set'] && '…cdef' === $view['api_key']['hint'], 'view reports the key only as set with a four-character hint' );
stockland_provider_assert( false === strpos( wp_json_encode( $view ), $secret ), 'the API key never appears in the Owner view' );
$raw = (string) wp_json_encode( get_option( Stockland_Agent_Provider_Config::OPTION ) );
stockland_provider_assert( false === strpos( $raw, $secret ), 'the API key is not stored in plain text' );
stockland_provider_assert( Stockland_Agent_Provider_Config::api_key() === $secret, 'the adapter receives the decrypted key' );
stockland_provider_assert( 'qa-model-1' === Stockland_Agent_Provider_Config::model(), 'the saved model drives the adapter' );
stockland_provider_assert( 'https://api.openai.com/v1/responses' === Stockland_Agent_Provider_Config::endpoint(), 'the saved endpoint passes the host allow-list' );
stockland_provider_assert( Stockland_Agent_Provider_Config::ready(), 'provider is ready after the Owner saves endpoint, model, key and enable' );

$transport_calls = array();
add_filter(
	'pre_http_request',
	static function ( $preempt, $args, $url ) use ( &$transport_calls ) {
		$transport_calls[] = array( 'url' => $url, 'args' => $args );
		return array(
			'headers' => array( 'content-type' => 'application/json' ),
			'body' => wp_json_encode( array( 'id' => 'stockland-provider-transport-test' ) ),
			'response' => array( 'code' => 200, 'message' => 'OK' ),
			'cookies' => array(),
			'filename' => null,
		);
	},
	10,
	3
);
$transport_response = Stockland_Agent_Provider_Config::remote_post(
	Stockland_Agent_Provider_Config::endpoint(),
	array( 'redirection' => 5, 'headers' => array( 'Content-Type' => 'application/json' ), 'body' => '{}' )
);
stockland_provider_assert( ! is_wp_error( $transport_response ) && 200 === (int) wp_remote_retrieve_response_code( $transport_response ), 'approved provider endpoint responds through the centralized safe transport' );
stockland_provider_assert( 1 === count( $transport_calls ) && 'https://api.openai.com/v1/responses' === $transport_calls[0]['url'], 'safe transport reaches only the saved approved endpoint' );
stockland_provider_assert( 0 === (int) ( $transport_calls[0]['args']['redirection'] ?? -1 ), 'safe transport forcibly disables redirects even if a caller asks for them' );
stockland_provider_assert( true === ( $transport_calls[0]['args']['reject_unsafe_urls'] ?? false ), 'safe transport requests WordPress unsafe-URL rejection' );
$blocked = Stockland_Agent_Provider_Config::remote_post( 'https://attacker.invalid/v1/responses', array() );
stockland_provider_assert( is_wp_error( $blocked ) && 'stockland_provider_destination_rejected' === $blocked->get_error_code(), 'unapproved provider destinations are refused before HTTP dispatch' );
stockland_provider_assert( 1 === count( $transport_calls ), 'a rejected destination never reaches the HTTP transport' );
remove_all_filters( 'pre_http_request' );


$view = Stockland_Agent_Provider_Config::save_settings( array( 'model' => 'qa-model-2' ) );
stockland_provider_assert( Stockland_Agent_Provider_Config::api_key() === $secret, 'saving without a key keeps the stored key' );
$view = Stockland_Agent_Provider_Config::save_settings( array( 'clear_api_key' => true ) );
stockland_provider_assert( false === $view['api_key']['set'] && ! Stockland_Agent_Provider_Config::ready(), 'removing the key stops the provider' );
delete_option( Stockland_Agent_Provider_Config::OPTION );
if ( class_exists( 'Stockland_Agent_Provider_Store' ) ) {
	delete_option( Stockland_Agent_Provider_Store::OPTION );
}
echo "PASS: provider settings integration complete\n";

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
		'endpoint' => 'https://example.com/v1/responses',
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
stockland_provider_assert( 'https://example.com/v1/responses' === Stockland_Agent_Provider_Config::endpoint(), 'the saved endpoint passes the host allow-list' );
stockland_provider_assert( Stockland_Agent_Provider_Config::ready(), 'provider is ready after the Owner saves endpoint, model, key and enable' );

$provider_http_calls = 0;
$provider_http_args = array();
add_filter( 'pre_http_request', static function ( $preempt, $args, $url ) use ( &$provider_http_calls, &$provider_http_args ) {
	++$provider_http_calls;
	$provider_http_args = array( 'url' => (string) $url, 'args' => $args );
	return array( 'headers' => array( 'content-type' => 'application/json' ), 'body' => wp_json_encode( array( 'id' => 'resp_qa_16218', 'output' => array() ) ), 'response' => array( 'code' => 200, 'message' => 'OK' ), 'cookies' => array(), 'filename' => null );
}, 10, 3 );
$adapter = Stockland_Agent_Provider_Config::make_adapter( null );
stockland_provider_assert( ! is_wp_error( $adapter ) && method_exists( $adapter, 'test_connection' ), 'selected provider adapter exposes the Owner connection-test contract' );
$connection = $adapter->test_connection();
stockland_provider_assert( is_array( $connection ) && true === ( $connection['ok'] ?? false ), 'minimal saved-credential connection test succeeds using a mocked provider response' );
stockland_provider_assert( 1 === $provider_http_calls && 'https://example.com/v1/responses' === $provider_http_args['url'], 'connection test calls only the saved allow-listed provider endpoint' );
stockland_provider_assert( 0 === (int) ( $provider_http_args['args']['redirection'] ?? -1 ), 'provider HTTP requests disable redirects' );
stockland_provider_assert( false === strpos( (string) ( $provider_http_args['args']['body'] ?? '' ), $secret ), 'connection test sends no API key in the request body' );
remove_all_filters( 'pre_http_request' );
add_filter( 'pre_http_request', static function ( $preempt ) { return array( 'headers' => array( 'content-type' => 'application/json' ), 'body' => wp_json_encode( array( 'error' => array( 'message' => 'invalid key' ) ) ), 'response' => array( 'code' => 401, 'message' => 'Unauthorized' ), 'cookies' => array(), 'filename' => null ); }, 10, 3 );
$auth_failure = $adapter->test_connection();
stockland_provider_assert( is_wp_error( $auth_failure ) && 'stockland_provider_authentication_failed' === $auth_failure->get_error_code(), 'invalid saved provider credentials produce a clear authentication error' );
stockland_provider_assert( false === strpos( $auth_failure->get_error_message(), $secret ), 'connection-test errors never include the stored API key' );
remove_all_filters( 'pre_http_request' );

$ollama_http_calls = 0;
$ollama_http_args = array();
add_filter( 'pre_http_request', static function ( $preempt, $args, $url ) use ( &$ollama_http_calls, &$ollama_http_args ) {
	++$ollama_http_calls;
	$ollama_http_args = array( 'url' => (string) $url, 'args' => $args );
	return array( 'headers' => array( 'content-type' => 'application/json' ), 'body' => wp_json_encode( array( 'id' => 'resp_ollama_qa_16218', 'output' => array() ) ), 'response' => array( 'code' => 200, 'message' => 'OK' ), 'cookies' => array(), 'filename' => null );
}, 10, 3 );
$ollama_view = Stockland_Agent_Provider_Config::save_settings( array(
	'adapter' => 'ollama_local',
	'endpoint' => 'http://127.0.0.1:11434/v1/responses',
	'model' => 'qa-local-model',
	'enabled' => true,
) );
stockland_provider_assert( ! is_wp_error( $ollama_view ), 'exact local Ollama loopback endpoint is accepted for its selected adapter' );
$ollama_adapter = Stockland_Agent_Provider_Config::make_adapter( null );
stockland_provider_assert( ! is_wp_error( $ollama_adapter ) && method_exists( $ollama_adapter, 'test_connection' ), 'local Ollama exposes the server-side connection-test contract' );
$ollama_connection = $ollama_adapter->test_connection();
stockland_provider_assert( is_array( $ollama_connection ) && true === ( $ollama_connection['ok'] ?? false ), 'local Ollama connection test succeeds against a mocked response' );
stockland_provider_assert( 1 === $ollama_http_calls && 'http://127.0.0.1:11434/v1/responses' === $ollama_http_args['url'], 'local connection test calls only the exact loopback endpoint' );
stockland_provider_assert( ! isset( $ollama_http_args['args']['headers']['Authorization'] ), 'local Ollama test does not attach a cloud bearer credential' );
remove_all_filters( 'pre_http_request' );
$openai_restored = Stockland_Agent_Provider_Config::save_settings( array( 'adapter' => 'openai_responses', 'endpoint' => 'https://example.com/v1/responses', 'model' => 'qa-model-1', 'enabled' => true ) );
stockland_provider_assert( ! is_wp_error( $openai_restored ) && 'openai_responses' === Stockland_Agent_Provider_Config::adapter_id(), 'the provider selector can return to the saved cloud provider after local connection diagnostics' );

$view = Stockland_Agent_Provider_Config::save_settings( array( 'model' => 'qa-model-2' ) );
stockland_provider_assert( Stockland_Agent_Provider_Config::api_key() === $secret, 'saving without a key keeps the stored key' );
$view = Stockland_Agent_Provider_Config::save_settings( array( 'clear_api_key' => true ) );
stockland_provider_assert( false === $view['api_key']['set'] && ! Stockland_Agent_Provider_Config::ready(), 'removing the key stops the provider' );
delete_option( Stockland_Agent_Provider_Config::OPTION );
if ( class_exists( 'Stockland_Agent_Provider_Store' ) ) {
	delete_option( Stockland_Agent_Provider_Store::OPTION );
}
echo "PASS: provider settings integration complete\n";

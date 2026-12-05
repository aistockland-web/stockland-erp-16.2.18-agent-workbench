<?php
/**
 * Encrypted, Owner-managed OpenRouter free-tier configuration for Stockland agents.
 *
 * The browser can submit a new key over the authenticated ERP REST API, but
 * the key is encrypted before it is written to wp_options and is never returned.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) { exit; }

class Stockland_Agent_Provider_Store {
	const OPTION = 'stockland_agent_provider_settings_v1';
	const CIPHER_VERSION = 'v1';
	const FREE_MODEL = 'openrouter/free';
	const ENDPOINT = 'https://openrouter.ai/api/v1/chat/completions';
	const REQUEST_TIMEOUT = 25;

	private static function agent_ids() {
		return array(
			'product-master',
			'warehouse-inventory',
			'retail-pos',
			'procurement-receiving',
			'management-intelligence',
		);
	}

	public static function default_models() {
		$models = array();
		foreach ( self::agent_ids() as $agent_id ) {
			$models[ $agent_id ] = self::FREE_MODEL;
		}
		return $models;
	}

	private static function encryption_key() {
		if ( ! function_exists( 'openssl_encrypt' ) || ! function_exists( 'openssl_decrypt' ) || ! function_exists( 'wp_salt' ) ) {
			return '';
		}
		$external = getenv( 'STOCKLAND_AGENT_PROVIDER_ENCRYPTION_KEY' );
		$material = false !== $external && '' !== trim( (string) $external )
			? trim( (string) $external )
			: wp_salt( 'auth' ) . '|' . wp_salt( 'secure_auth' ) . '|' . wp_salt( 'logged_in' );
		if ( '' === trim( (string) $material ) ) {
			return '';
		}
		return hash_hmac( 'sha256', 'Stockland Agent Provider Store v1', $material, true );
	}

	private static function encrypt_key( $plain ) {
		$key = self::encryption_key();
		if ( '' === $key || ! function_exists( 'openssl_random_pseudo_bytes' ) ) {
			return new WP_Error( 'stockland_provider_encryption_unavailable', 'Server-side encryption is unavailable. Configure the provider key as a server environment secret instead.', array( 'status' => 503 ) );
		}
		try {
			$iv = random_bytes( 12 );
		} catch ( Throwable $error ) {
			return new WP_Error( 'stockland_provider_encryption_unavailable', 'A secure encryption nonce could not be generated.', array( 'status' => 503 ) );
		}
		$tag = '';
		$ciphertext = openssl_encrypt( (string) $plain, 'aes-256-gcm', $key, OPENSSL_RAW_DATA, $iv, $tag, 'Stockland ERP Agent Provider v1', 16 );
		if ( false === $ciphertext || 16 !== strlen( $tag ) ) {
			return new WP_Error( 'stockland_provider_encryption_failed', 'The provider key could not be encrypted for server storage.', array( 'status' => 500 ) );
		}
		return self::CIPHER_VERSION . ':' . base64_encode( $iv . $tag . $ciphertext );
	}

	private static function decrypt_key( $stored ) {
		$external = getenv( 'STOCKLAND_OPENROUTER_API_KEY' );
		if ( false !== $external && '' !== trim( (string) $external ) ) {
			return trim( (string) $external );
		}
		if ( defined( 'STOCKLAND_OPENROUTER_API_KEY' ) && is_string( STOCKLAND_OPENROUTER_API_KEY ) && '' !== trim( STOCKLAND_OPENROUTER_API_KEY ) ) {
			return trim( STOCKLAND_OPENROUTER_API_KEY );
		}
		if ( ! is_string( $stored ) || 0 !== strpos( $stored, self::CIPHER_VERSION . ':' ) ) {
			return '';
		}
		$key = self::encryption_key();
		$raw = base64_decode( substr( $stored, strlen( self::CIPHER_VERSION ) + 1 ), true );
		if ( '' === $key || false === $raw || strlen( $raw ) < 29 ) {
			return '';
		}
		$iv = substr( $raw, 0, 12 );
		$tag = substr( $raw, 12, 16 );
		$ciphertext = substr( $raw, 28 );
		$plain = openssl_decrypt( $ciphertext, 'aes-256-gcm', $key, OPENSSL_RAW_DATA, $iv, $tag, 'Stockland ERP Agent Provider v1' );
		return is_string( $plain ) ? $plain : '';
	}

	private static function stored() {
		$value = get_option( self::OPTION, array() );
		return is_array( $value ) ? $value : array();
	}

	private static function normalize_models( $input, $existing = array() ) {
		$defaults = self::default_models();
		$models = array_merge( $defaults, is_array( $existing ) && isset( $existing['models'] ) && is_array( $existing['models'] ) ? $existing['models'] : array() );
		if ( ! is_array( $input ) ) {
			return new WP_Error( 'stockland_provider_models_invalid', 'Provide a model ID for each of the five Stockland specialists.', array( 'status' => 400 ) );
		}
		$unknown = array_diff( array_keys( $input ), self::agent_ids() );
		if ( ! empty( $unknown ) ) {
			return new WP_Error( 'stockland_provider_agent_invalid', 'Model assignments may only reference the five installed Stockland specialist IDs.', array( 'status' => 400 ) );
		}
		foreach ( self::agent_ids() as $agent_id ) {
			if ( ! array_key_exists( $agent_id, $input ) ) {
				continue;
			}
			if ( ! is_string( $input[ $agent_id ] ) ) {
				return new WP_Error( 'stockland_provider_model_invalid', 'Each specialist model must be a text model ID.', array( 'status' => 400 ) );
			}
			$model = trim( $input[ $agent_id ] );
			if ( self::FREE_MODEL !== $model && ! preg_match( '~^[a-z0-9][a-z0-9._-]*/[a-z0-9][a-z0-9._-]*:free$~i', $model ) ) {
				return new WP_Error( 'stockland_provider_model_not_free', 'For this free-tier setup, each model must be openrouter/free or a model ID ending in :free. Paid model IDs are not accepted here.', array( 'status' => 400 ) );
			}
			$models[ $agent_id ] = $model;
		}
		foreach ( self::agent_ids() as $agent_id ) {
			$current_value = $models[ $agent_id ] ?? self::FREE_MODEL;
			$current = is_string( $current_value ) ? trim( $current_value ) : self::FREE_MODEL;
			if ( self::FREE_MODEL !== $current && ! preg_match( '~^[a-z0-9][a-z0-9._-]*/[a-z0-9][a-z0-9._-]*:free$~i', $current ) ) {
				$models[ $agent_id ] = self::FREE_MODEL;
			}
		}
		return $models;
	}

	public static function model_for_agent( $agent_id ) {
		$agent_id = sanitize_key( (string) $agent_id );
		$stored = self::stored();
		$models = is_array( $stored['models'] ?? null ) ? $stored['models'] : array();
		$model = isset( $models[ $agent_id ] ) ? (string) $models[ $agent_id ] : self::FREE_MODEL;
		return ( self::FREE_MODEL === $model || preg_match( '~^[a-z0-9][a-z0-9._-]*/[a-z0-9][a-z0-9._-]*:free$~i', $model ) ) ? $model : self::FREE_MODEL;
	}

	public static function api_key() {
		$stored = self::stored();
		return self::decrypt_key( (string) ( $stored['api_key_encrypted'] ?? '' ) );
	}

	public static function configured() {
		$stored = self::stored();
		return ! empty( $stored['data_handling_acknowledged'] )
			&& '' !== self::api_key()
			&& function_exists( 'wp_remote_post' );
	}

	public static function ready() {
		return self::configured();
	}

	/** Public settings deliberately omit the API key and its ciphertext. */
	public static function public_config() {
		$stored = self::stored();
		$models = self::normalize_models( array(), $stored );
		if ( is_wp_error( $models ) ) {
			$models = self::default_models();
		}
		$key_present = '' !== self::api_key();
		return array(
			'provider' => 'openrouter',
			'label' => 'OpenRouter free models',
			'configured' => self::ready(),
			'api_key_present' => $key_present,
			'data_handling_acknowledged' => ! empty( $stored['data_handling_acknowledged'] ),
			'models' => $models,
			'endpoint' => self::ENDPOINT,
			'free_tier_only' => true,
			'updated_at_gmt' => (string) ( $stored['updated_at_gmt'] ?? '' ),
			'capabilities' => array(
				'text' => true,
				'erp_function_calling' => true,
				'image' => false,
				'document' => false,
				'spreadsheet' => false,
				'recorded_audio' => false,
				'live_voice' => false,
				'video' => false,
			),
		);
	}

	/** Save an Owner-approved provider key and five independent free-model assignments. */
	public static function save( $input, $user_id ) {
		if ( ! is_array( $input ) ) {
			return new WP_Error( 'stockland_provider_settings_invalid', 'Submit a provider settings object.', array( 'status' => 400 ) );
		}
		$allowed = array( 'provider', 'api_key', 'models', 'data_handling_acknowledged' );
		if ( array_diff( array_keys( $input ), $allowed ) ) {
			return new WP_Error( 'stockland_provider_settings_fields_invalid', 'Unsupported provider settings fields were supplied.', array( 'status' => 400 ) );
		}
		if ( ! is_string( $input['provider'] ?? null ) || 'openrouter' !== sanitize_key( $input['provider'] ) ) {
			return new WP_Error( 'stockland_provider_not_supported', 'The current in-product free-tier adapter is OpenRouter. Other installed provider adapters remain replaceable through the provider interface.', array( 'status' => 400 ) );
		}
		if ( true !== ( $input['data_handling_acknowledged'] ?? false ) ) {
			return new WP_Error( 'stockland_provider_data_ack_required', 'Confirm that the selected external free-tier provider may process the data you choose to send before enabling the connection.', array( 'status' => 400 ) );
		}
		$stored = self::stored();
		$models = self::normalize_models( $input['models'] ?? array(), $stored );
		if ( is_wp_error( $models ) ) {
			return $models;
		}
		if ( isset( $input['api_key'] ) && ! is_string( $input['api_key'] ) ) {
			return new WP_Error( 'stockland_provider_key_invalid', 'The provider key must be submitted as text.', array( 'status' => 400 ) );
		}
		$key = isset( $input['api_key'] ) ? trim( $input['api_key'] ) : '';
		$encrypted = (string) ( $stored['api_key_encrypted'] ?? '' );
		if ( '' !== $key ) {
			if ( strlen( $key ) < 24 || strlen( $key ) > 512 || preg_match( '/\s/', $key ) ) {
				return new WP_Error( 'stockland_provider_key_invalid', 'The provider key format or length is invalid.', array( 'status' => 400 ) );
			}
			$encrypted_result = self::encrypt_key( $key );
			if ( is_wp_error( $encrypted_result ) ) {
				return $encrypted_result;
			}
			$encrypted = $encrypted_result;
		}
		if ( '' === $encrypted && '' === self::api_key() ) {
			return new WP_Error( 'stockland_provider_key_required', 'Enter an OpenRouter API key from your OpenRouter account. It is encrypted server-side and never returned to the browser.', array( 'status' => 400 ) );
		}
		$next = array(
			'schema_version' => '1.0.0',
			'provider' => 'openrouter',
			'api_key_encrypted' => $encrypted,
			'models' => $models,
			'data_handling_acknowledged' => true,
			'updated_at_gmt' => current_time( 'mysql', true ),
			'updated_by' => absint( $user_id ),
		);
		update_option( self::OPTION, $next, false );
		$saved = self::stored();
		if ( ! hash_equals( hash( 'sha256', wp_json_encode( $next ) ), hash( 'sha256', wp_json_encode( $saved ) ) ) ) {
			return new WP_Error( 'stockland_provider_settings_save_failed', 'Provider settings could not be verified after saving.', array( 'status' => 500 ) );
		}
		return self::public_config();
	}

	/** Harmless network probe: no Stockland ERP data or tool definitions are sent. */
	public static function test_connection( $agent_id = 'product-master' ) {
		$user_id = get_current_user_id();
		$agent_id = sanitize_key( (string) $agent_id );
		if ( ! in_array( $agent_id, self::agent_ids(), true ) ) {
			return new WP_Error( 'stockland_provider_test_agent_invalid', 'Select one of the five installed Stockland specialists.', array( 'status' => 400 ) );
		}
		$lock_key = 'stockland_openrouter_test_' . absint( $user_id ) . '_' . $agent_id;
		if ( get_transient( $lock_key ) ) {
			return new WP_Error( 'stockland_provider_test_rate_limited', 'A provider test was run recently. Wait 30 seconds before testing again.', array( 'status' => 429 ) );
		}
		set_transient( $lock_key, 1, 30 );
		$key = self::api_key();
		if ( '' === $key || empty( self::stored()['data_handling_acknowledged'] ) ) {
			return new WP_Error( 'stockland_provider_not_configured', 'Save an Owner-approved OpenRouter key before testing the provider.', array( 'status' => 503 ) );
		}
		$model = self::model_for_agent( $agent_id );
		$payload = array(
			'model' => $model,
			'messages' => array(
				array( 'role' => 'system', 'content' => 'Reply with the exact text STOCKLAND_PROVIDER_CONNECTION_OK and nothing else.' ),
				array( 'role' => 'user', 'content' => 'STOCKLAND_PROVIDER_CONNECTION_TEST' ),
			),
			'temperature' => 0,
			'max_tokens' => 32,
			'provider' => array( 'allow_fallbacks' => false ),
		);
		$response = wp_remote_post( self::ENDPOINT, array(
			'timeout' => self::REQUEST_TIMEOUT,
			'redirection' => 0,
			'reject_unsafe_urls' => true,
			'sslverify' => true,
			'headers' => array(
				'Authorization' => 'Bearer ' . $key,
				'Content-Type' => 'application/json',
				'Accept' => 'application/json',
				'X-Title' => 'Stockland Ethiopia ERP Agent Workbench',
			),
			'body' => wp_json_encode( $payload ),
		) );
		if ( is_wp_error( $response ) ) {
			return new WP_Error( 'stockland_provider_connection_failed', 'OpenRouter could not be reached from the ERP server. Check network access and try again.', array( 'status' => 502 ) );
		}
		$status = (int) wp_remote_retrieve_response_code( $response );
		$data = json_decode( wp_remote_retrieve_body( $response ), true );
		$content = is_array( $data ) ? (string) ( $data['choices'][0]['message']['content'] ?? '' ) : '';
		$expected_marker = 'STOCKLAND_PROVIDER_CONNECTION_OK';
		if ( $status < 200 || $status >= 300 || false === strpos( $content, $expected_marker ) ) {
			return new WP_Error( 'stockland_provider_connection_rejected', 'The provider did not return the required connection-test marker. Check the key, selected free model, tool-free model compatibility and free-tier request limits. HTTP ' . $status . '.', array( 'status' => 502 ) );
		}
		return array(
			'passed' => true,
			'provider' => 'openrouter',
			'model' => $model,
			'message' => 'Provider connection verified with a harmless test prompt. No Stockland ERP records were sent.',
			'response' => substr( sanitize_text_field( $content ), 0, 120 ),
		);
	}
}

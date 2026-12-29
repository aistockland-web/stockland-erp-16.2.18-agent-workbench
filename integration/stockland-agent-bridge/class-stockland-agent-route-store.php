<?php
/**
 * Owner-managed per-specialist OpenAI-compatible provider routes.
 *
 * Secrets are encrypted at rest. The route endpoint is an Owner-controlled
 * exact HTTPS URL, and all network calls still use the central safe transport.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) { exit; }

final class Stockland_Agent_Route_Store {
	const OPTION = 'stockland_agent_provider_routes_v1';
	const CIPHER_VERSION = 'v1';

	private static function agent_ids() {
		return array(
			'product-master',
			'warehouse-inventory',
			'retail-pos',
			'procurement-receiving',
			'management-intelligence',
		);
	}

	private static function stored() {
		$value = get_option( self::OPTION, array() );
		return is_array( $value ) ? $value : array();
	}

	private static function encryption_key() {
		if ( ! function_exists( 'openssl_encrypt' ) || ! function_exists( 'openssl_decrypt' ) || ! function_exists( 'wp_salt' ) ) {
			return '';
		}
		$external = getenv( 'STOCKLAND_AGENT_PROVIDER_ENCRYPTION_KEY' );
		$material = false !== $external && '' !== trim( (string) $external )
			? trim( (string) $external )
			: wp_salt( 'auth' ) . '|' . wp_salt( 'secure_auth' ) . '|' . wp_salt( 'logged_in' );
		if ( '' === trim( (string) $material ) ) { return ''; }
		return hash_hmac( 'sha256', 'Stockland Agent Route Store v1', $material, true );
	}

	private static function encrypt_secret( $plain ) {
		$key = self::encryption_key();
		if ( '' === $key || ! function_exists( 'openssl_random_pseudo_bytes' ) ) {
			return new WP_Error( 'stockland_route_encryption_unavailable', 'Server-side route-secret encryption is unavailable.', array( 'status' => 503 ) );
		}
		try { $iv = random_bytes( 12 ); }
		catch ( Throwable $error ) {
			return new WP_Error( 'stockland_route_encryption_unavailable', 'A secure route-secret nonce could not be generated.', array( 'status' => 503 ) );
		}
		$tag = '';
		$ciphertext = openssl_encrypt( (string) $plain, 'aes-256-gcm', $key, OPENSSL_RAW_DATA, $iv, $tag, 'Stockland ERP Agent Route Store v1', 16 );
		if ( false === $ciphertext || 16 !== strlen( $tag ) ) {
			return new WP_Error( 'stockland_route_encryption_failed', 'The route secret could not be encrypted.', array( 'status' => 500 ) );
		}
		return self::CIPHER_VERSION . ':' . base64_encode( $iv . $tag . $ciphertext );
	}

	private static function decrypt_secret( $stored ) {
		if ( ! is_string( $stored ) || 0 !== strpos( $stored, self::CIPHER_VERSION . ':' ) ) { return ''; }
		$key = self::encryption_key();
		$raw = base64_decode( substr( $stored, strlen( self::CIPHER_VERSION ) + 1 ), true );
		if ( '' === $key || false === $raw || strlen( $raw ) < 29 ) { return ''; }
		$iv = substr( $raw, 0, 12 );
		$tag = substr( $raw, 12, 16 );
		$ciphertext = substr( $raw, 28 );
		$plain = openssl_decrypt( $ciphertext, 'aes-256-gcm', $key, OPENSSL_RAW_DATA, $iv, $tag, 'Stockland ERP Agent Route Store v1' );
		return is_string( $plain ) ? $plain : '';
	}

	private static function valid_endpoint( $endpoint ) {
		$endpoint = trim( (string) $endpoint );
		if ( '' === $endpoint || strlen( $endpoint ) > 2048 || ! filter_var( $endpoint, FILTER_VALIDATE_URL ) ) { return false; }
		$parts = wp_parse_url( $endpoint );
		if ( ! is_array( $parts ) || 'https' !== strtolower( (string) ( $parts['scheme'] ?? '' ) )
			|| empty( $parts['host'] ) || isset( $parts['user'] ) || isset( $parts['pass'] )
			|| isset( $parts['query'] ) || isset( $parts['fragment'] )
			|| ( isset( $parts['port'] ) && 443 !== (int) $parts['port'] ) ) {
			return false;
		}
		$host = strtolower( rtrim( (string) $parts['host'], '.' ) );
		if ( 'localhost' === $host || substr( $host, -6 ) === '.local' || substr( $host, -9 ) === '.internal'
			|| filter_var( $host, FILTER_VALIDATE_IP )
			|| ! filter_var( $host, FILTER_VALIDATE_DOMAIN, FILTER_FLAG_HOSTNAME ) ) {
			return false;
		}
		return true;
	}

	private static function valid_model( $model ) {
		return is_string( $model ) && strlen( $model ) <= 160
			&& (bool) preg_match( '/^[A-Za-z0-9_@.\/:-]{1,160}$/', $model );
	}

	private static function valid_secret( $secret ) {
		return is_string( $secret ) && strlen( $secret ) >= 16 && strlen( $secret ) <= 4096
			&& ! preg_match( '/[\r\n\t ]/', $secret );
	}

	/** Save the complete five-agent route map. A blank secret retains its saved encrypted value. */
	public static function save( $input, $user_id ) {
		if ( ! is_array( $input ) || array_diff( array_keys( $input ), array( 'schema_version', 'routes', 'data_handling_acknowledged' ) ) ) {
			return new WP_Error( 'stockland_routes_payload_invalid', 'Submit only schema_version, routes and data_handling_acknowledged.', array( 'status' => 400 ) );
		}
		if ( true !== ( $input['data_handling_acknowledged'] ?? false ) ) {
			return new WP_Error( 'stockland_routes_data_ack_required', 'Confirm that the selected external model providers may process prompts and ERP results before saving.', array( 'status' => 400 ) );
		}
		$routes = $input['routes'] ?? null;
		if ( ! is_array( $routes ) || array_diff( self::agent_ids(), array_keys( $routes ) ) || array_diff( array_keys( $routes ), self::agent_ids() ) ) {
			return new WP_Error( 'stockland_routes_five_agents_required', 'The route JSON must define exactly the five installed Stockland specialist IDs.', array( 'status' => 400 ) );
		}
		$existing = self::stored();
		$old_routes = is_array( $existing['routes'] ?? null ) ? $existing['routes'] : array();
		$next_routes = array();
		$allowed_fields = array( 'enabled', 'provider', 'protocol', 'auth_mode', 'gateway_id', 'label', 'endpoint', 'model', 'api_key', 'function_calling' );
		foreach ( self::agent_ids() as $agent_id ) {
			$route = $routes[ $agent_id ];
			if ( ! is_array( $route ) || array_diff( array_keys( $route ), $allowed_fields ) ) {
				return new WP_Error( 'stockland_route_fields_invalid', 'Each route may contain only enabled, provider, protocol, auth_mode, gateway_id, label, endpoint, model, api_key and function_calling.', array( 'status' => 400 ) );
			}
			$enabled = true === ( $route['enabled'] ?? false );
			$provider = sanitize_key( (string) ( $route['provider'] ?? 'openai_compatible' ) );
			$protocol = sanitize_key( (string) ( $route['protocol'] ?? 'openai_chat_completions' ) );
			if ( ! in_array( $protocol, array( 'openai_chat_completions', 'anthropic_messages' ), true ) ) {
				return new WP_Error( 'stockland_route_protocol_invalid', 'The route protocol must be openai_chat_completions or anthropic_messages.', array( 'status' => 400 ) );
			}
			$auth_mode = sanitize_key( (string) ( $route['auth_mode'] ?? ( 'anthropic_messages' === $protocol ? 'anthropic' : 'bearer' ) ) );
			if ( ! in_array( $auth_mode, array( 'bearer', 'cloudflare_ai_gateway', 'cloudflare_ai_gateway_rest', 'anthropic' ), true )
				|| ( 'anthropic_messages' === $protocol && 'anthropic' !== $auth_mode )
				|| ( 'anthropic_messages' !== $protocol && 'anthropic' === $auth_mode ) ) {
				return new WP_Error( 'stockland_route_auth_mode_invalid', 'Choose a compatible authentication mode for the selected provider protocol.', array( 'status' => 400 ) );
			}
			$gateway_id = sanitize_text_field( (string) ( $route['gateway_id'] ?? '' ) );
			if ( 'cloudflare_ai_gateway_rest' === $auth_mode && ( '' === $gateway_id || strlen( $gateway_id ) > 64 || ! preg_match( '/^[A-Za-z0-9_-]+$/D', $gateway_id ) ) ) {
				return new WP_Error( 'stockland_route_gateway_id_invalid', 'Cloudflare AI Gateway name must contain 1–64 letters, numbers, underscores or hyphens.', array( 'status' => 400 ) );
			}
			$label = sanitize_text_field( (string) ( $route['label'] ?? $provider ) );
			$endpoint = trim( (string) ( $route['endpoint'] ?? '' ) );
			$model = trim( (string) ( $route['model'] ?? '' ) );
			$function_calling = true === ( $route['function_calling'] ?? false );
			if ( '' === $provider || strlen( $provider ) > 48 || strlen( $label ) > 100 ) {
				return new WP_Error( 'stockland_route_identity_invalid', 'A route provider ID or label is invalid.', array( 'status' => 400 ) );
			}
			$secret = $route['api_key'] ?? '';
			$unconfigured = ! $enabled && '' === $endpoint && '' === $model && '' === $secret;
			if ( ! $unconfigured && ! self::valid_endpoint( $endpoint ) ) {
				return new WP_Error( 'stockland_route_endpoint_invalid', 'A configured route needs an HTTPS endpoint without credentials, query parameters, fragments, nonstandard ports or local/private addresses.', array( 'status' => 400 ) );
			}
			if ( ! $unconfigured && ! self::valid_model( $model ) ) {
				return new WP_Error( 'stockland_route_model_invalid', 'Each configured specialist model ID must be 1–160 characters using letters, numbers, @, dot, slash, underscore, colon or hyphen.', array( 'status' => 400 ) );
			}
			if ( $enabled && ! $function_calling ) {
				return new WP_Error( 'stockland_route_tools_required', 'All five operational agents require a model that supports function/tool calling. Do not enable a text-only route.', array( 'status' => 400 ) );
			}
			$previous = is_array( $old_routes[ $agent_id ] ?? null ) ? $old_routes[ $agent_id ] : array();
			$encrypted = (string) ( $previous['api_key_encrypted'] ?? '' );
			$previous_identity_matches = (string) ( $previous['provider'] ?? '' ) === $provider
				&& (string) ( $previous['protocol'] ?? '' ) === $protocol
				&& (string) ( $previous['auth_mode'] ?? '' ) === $auth_mode
				&& (string) ( $previous['gateway_id'] ?? '' ) === $gateway_id
				&& (string) ( $previous['endpoint'] ?? '' ) === $endpoint;
			if ( ! $previous_identity_matches ) {
				$encrypted = '';
			}
			if ( '' !== $secret ) {
				if ( ! self::valid_secret( $secret ) ) {
					return new WP_Error( 'stockland_route_secret_invalid', 'A provider API token must be a single non-whitespace string between 16 and 4096 characters.', array( 'status' => 400 ) );
				}
				$sealed = self::encrypt_secret( $secret );
				if ( is_wp_error( $sealed ) ) { return $sealed; }
				$encrypted = $sealed;
			}
			if ( $enabled && '' === self::decrypt_secret( $encrypted ) ) {
				return new WP_Error( 'stockland_route_secret_required', 'Enter a server-side API token for every enabled specialist route.', array( 'status' => 400 ) );
			}
			$next_routes[ $agent_id ] = array(
				'enabled' => $enabled,
				'provider' => $provider,
				'protocol' => $protocol,
				'auth_mode' => $auth_mode,
				'gateway_id' => $gateway_id,
				'label' => $label,
				'endpoint' => esc_url_raw( $endpoint ),
				'model' => $model,
				'api_key_encrypted' => $encrypted,
				'function_calling' => $function_calling,
			);
		}
		$next = array(
			'schema_version' => '1.0.0',
			'data_handling_acknowledged' => true,
			'routes' => $next_routes,
			'updated_at_gmt' => current_time( 'mysql', true ),
			'updated_by' => absint( $user_id ),
		);
		update_option( self::OPTION, $next, false );
		$saved = self::stored();
		if ( ! hash_equals( hash( 'sha256', wp_json_encode( $next ) ), hash( 'sha256', wp_json_encode( $saved ) ) ) ) {
			return new WP_Error( 'stockland_routes_save_failed', 'Provider routes could not be verified after saving.', array( 'status' => 500 ) );
		}
		return self::public_config();
	}

	/**
	 * Build the complete persistence payload from the current server-side map.
	 * API keys are deliberately omitted; save() preserves a key only when that
	 * same specialist's provider/protocol/auth/gateway/endpoint identity matches.
	 */
	private static function current_save_payload() {
		$stored = self::stored();
		$old_routes = is_array( $stored['routes'] ?? null ) ? $stored['routes'] : array();
		$routes = array();
		foreach ( self::agent_ids() as $agent_id ) {
			$current = is_array( $old_routes[ $agent_id ] ?? null ) ? $old_routes[ $agent_id ] : array();
			$routes[ $agent_id ] = array(
				'enabled' => ! empty( $current['enabled'] ),
				'provider' => (string) ( $current['provider'] ?? 'openai_compatible' ),
				'protocol' => (string) ( $current['protocol'] ?? 'openai_chat_completions' ),
				'auth_mode' => (string) ( $current['auth_mode'] ?? 'bearer' ),
				'gateway_id' => (string) ( $current['gateway_id'] ?? '' ),
				'label' => (string) ( $current['label'] ?? 'Not configured' ),
				'endpoint' => (string) ( $current['endpoint'] ?? '' ),
				'model' => (string) ( $current['model'] ?? '' ),
				'api_key' => '',
				'function_calling' => array_key_exists( 'function_calling', $current ) ? ! empty( $current['function_calling'] ) : true,
			);
		}
		return array(
			'schema_version' => '1.0.0',
			'data_handling_acknowledged' => ! empty( $stored['data_handling_acknowledged'] ),
			'routes' => $routes,
		);
	}

	/** Save one Owner-managed route draft without accepting or returning secrets. */
	public static function save_agent_draft( $agent_id, $route, $user_id ) {
		$agent_id = sanitize_key( (string) $agent_id );
		if ( ! in_array( $agent_id, self::agent_ids(), true ) || ! is_array( $route ) ) {
			return new WP_Error( 'stockland_route_agent_invalid', 'Choose one of the five installed Stockland specialists.', array( 'status' => 400 ) );
		}
		$allowed = array( 'provider', 'protocol', 'auth_mode', 'gateway_id', 'label', 'endpoint', 'model', 'function_calling' );
		if ( array_diff( array_keys( $route ), $allowed ) || array_diff( $allowed, array_keys( $route ) ) ) {
			return new WP_Error( 'stockland_route_draft_fields_invalid', 'Supply only provider, protocol, authentication, gateway, label, HTTPS endpoint, model and function-calling fields. API keys are never accepted by MCP.', array( 'status' => 400 ) );
		}
		$payload = self::current_save_payload();
		if ( empty( $payload['data_handling_acknowledged'] ) ) {
			return new WP_Error( 'stockland_routes_data_ack_required', 'Open the Owner Agent Configuration Room and approve external provider data handling before configuring an external route.', array( 'status' => 403 ) );
		}
		$payload['routes'][ $agent_id ] = array_merge(
			$payload['routes'][ $agent_id ],
			array_map(
				static function ( $value ) { return is_string( $value ) ? trim( $value ) : $value; },
				$route
			),
			array( 'enabled' => false, 'api_key' => '' )
		);
		return self::save( $payload, $user_id );
	}

	/** Test the route first, then enable only that specialist after the harmless probe succeeds. */
	public static function activate_agent_route( $agent_id, $user_id ) {
		$agent_id = sanitize_key( (string) $agent_id );
		if ( ! in_array( $agent_id, self::agent_ids(), true ) ) {
			return new WP_Error( 'stockland_route_agent_invalid', 'Choose one of the five installed Stockland specialists.', array( 'status' => 400 ) );
		}
		$payload = self::current_save_payload();
		if ( empty( $payload['data_handling_acknowledged'] ) ) {
			return new WP_Error( 'stockland_routes_data_ack_required', 'The Owner must approve external provider data handling in the Agent Configuration Room before activation.', array( 'status' => 403 ) );
		}
		$test = self::test_connection( $agent_id );
		if ( is_wp_error( $test ) || empty( $test['passed'] ) ) {
			return is_wp_error( $test ) ? $test : new WP_Error( 'stockland_route_test_failed', 'The specialist route did not pass its provider test and remains disabled.', array( 'status' => 502 ) );
		}
		$payload['routes'][ $agent_id ]['enabled'] = true;
		$saved = self::save( $payload, $user_id );
		if ( is_wp_error( $saved ) ) {
			return $saved;
		}
		return array( 'test' => $test, 'configuration' => $saved );
	}

	/** Disable exactly one specialist without changing the other four routes. */
	public static function disable_agent_route( $agent_id, $user_id ) {
		$agent_id = sanitize_key( (string) $agent_id );
		if ( ! in_array( $agent_id, self::agent_ids(), true ) ) {
			return new WP_Error( 'stockland_route_agent_invalid', 'Choose one of the five installed Stockland specialists.', array( 'status' => 400 ) );
		}
		$payload = self::current_save_payload();
		if ( empty( $payload['data_handling_acknowledged'] ) ) {
			return new WP_Error( 'stockland_routes_data_ack_required', 'Approve the provider settings notice before changing route status.', array( 'status' => 403 ) );
		}
		$payload['routes'][ $agent_id ]['enabled'] = false;
		return self::save( $payload, $user_id );
	}

	public static function route_for_agent( $agent_id, $require_enabled = true ) {
		$agent_id = sanitize_key( (string) $agent_id );
		$stored = self::stored();
		$route = $stored['routes'][ $agent_id ] ?? null;
		if ( ! is_array( $route ) || ( $require_enabled && empty( $route['enabled'] ) ) ) { return null; }
		$secret = self::decrypt_secret( (string) ( $route['api_key_encrypted'] ?? '' ) );
		if ( '' === $secret || ! self::valid_endpoint( (string) ( $route['endpoint'] ?? '' ) )
			|| ! self::valid_model( (string) ( $route['model'] ?? '' ) ) || empty( $route['function_calling'] ) ) {
			return null;
		}
		return array(
			'agent_id' => $agent_id,
			'provider' => (string) ( $route['provider'] ?? 'openai_compatible' ),
			'protocol' => (string) ( $route['protocol'] ?? 'openai_chat_completions' ),
			'auth_mode' => (string) ( $route['auth_mode'] ?? ( 'anthropic_messages' === ( $route['protocol'] ?? '' ) ? 'anthropic' : 'bearer' ) ),
			'gateway_id' => (string) ( $route['gateway_id'] ?? '' ),
			'label' => (string) ( $route['label'] ?? '' ),
			'endpoint' => (string) $route['endpoint'],
			'model' => (string) $route['model'],
			'api_key' => $secret,
			'function_calling' => true,
		);
	}

	public static function ready_for_agent( $agent_id ) {
		return is_array( self::route_for_agent( $agent_id ) );
	}

	/** Exact URL allow-list; a saved route cannot authorize another path or host. */
	public static function endpoint_allowed( $allowed, $host, $url ) {
		if ( $allowed ) { return true; }
		$stored = self::stored();
		foreach ( self::agent_ids() as $agent_id ) {
			$route = self::route_for_agent( $agent_id, false );
			if ( is_array( $route ) && hash_equals( (string) $route['endpoint'], (string) $url ) ) {
				return true;
			}
		}
		return false;
	}

	public static function public_config() {
		$stored = self::stored();
		$routes = is_array( $stored['routes'] ?? null ) ? $stored['routes'] : array();
		$public = array();
		$configured = 0;
		$credentialed_count = 0;
		foreach ( self::agent_ids() as $agent_id ) {
			$route = is_array( $routes[ $agent_id ] ?? null ) ? $routes[ $agent_id ] : array();
			$ready = self::ready_for_agent( $agent_id );
			$credentialed = '' !== self::decrypt_secret( (string) ( $route['api_key_encrypted'] ?? '' ) );
			if ( $ready ) { $configured++; }
			if ( $credentialed ) { $credentialed_count++; }
			$public[ $agent_id ] = array(
				'enabled' => ! empty( $route['enabled'] ),
				'provider' => (string) ( $route['provider'] ?? 'openai_compatible' ),
				'protocol' => (string) ( $route['protocol'] ?? 'openai_chat_completions' ),
				'auth_mode' => (string) ( $route['auth_mode'] ?? ( 'anthropic_messages' === ( $route['protocol'] ?? '' ) ? 'anthropic' : 'bearer' ) ),
				'gateway_id' => (string) ( $route['gateway_id'] ?? '' ),
				'label' => (string) ( $route['label'] ?? '' ),
				'endpoint' => (string) ( $route['endpoint'] ?? '' ),
				'model' => (string) ( $route['model'] ?? '' ),
				'api_key_present' => $credentialed,
				'function_calling' => ! empty( $route['function_calling'] ),
				'ready' => $ready,
			);
		}
		return array(
			'schema_version' => '1.0.0',
			'configured_agent_count' => $configured,
			'credentialed_agent_count' => $credentialed_count,
			'data_handling_acknowledged' => ! empty( $stored['data_handling_acknowledged'] ),
			'updated_at_gmt' => (string) ( $stored['updated_at_gmt'] ?? '' ),
			'routes' => $public,
		);
	}

	/** Test that a configured model can perform the same function-calling protocol without ERP data. */
	public static function test_connection( $agent_id ) {
		$user_id = get_current_user_id();
		$agent_id = sanitize_key( (string) $agent_id );
		$route = self::route_for_agent( $agent_id, false );
		if ( ! is_array( $route ) || '' === (string) ( $route['api_key'] ?? '' ) ) {
			return new WP_Error( 'stockland_route_not_ready', 'Save the endpoint, API token and tool-capable model for this specialist before testing. The route can remain disabled until it passes.', array( 'status' => 503 ) );
		}
		$lock = 'stockland_route_test_' . absint( $user_id ) . '_' . $agent_id;
		if ( get_transient( $lock ) ) {
			return new WP_Error( 'stockland_route_test_rate_limited', 'This specialist route was tested recently. Wait 30 seconds before testing again.', array( 'status' => 429 ) );
		}
		set_transient( $lock, 1, 30 );
		$probe = 'stockland_provider_route_probe';
		$anthropic = 'anthropic_messages' === (string) ( $route['protocol'] ?? 'openai_chat_completions' );
		$payload = $anthropic
			? array(
				'model' => $route['model'],
				'max_tokens' => 64,
				'system' => 'This is a Stockland provider compatibility test. Call the provided tool exactly once with {"passed":true}. Do not provide any other response.',
				'messages' => array( array( 'role' => 'user', 'content' => 'STOCKLAND_PROVIDER_TOOL_CALL_TEST' ) ),
				'tools' => array( array(
					'name' => $probe,
					'description' => 'A harmless compatibility probe. It has no ERP side effects.',
					'input_schema' => array(
						'type' => 'object',
						'properties' => array( 'passed' => array( 'type' => 'boolean' ) ),
						'required' => array( 'passed' ),
						'additionalProperties' => false,
					),
				) ),
				'tool_choice' => array( 'type' => 'tool', 'name' => $probe ),
			)
			: array(

			'model' => $route['model'],
			'messages' => array(
				array( 'role' => 'system', 'content' => 'This is a Stockland provider compatibility test. Call the provided function exactly once with {"passed":true}. Do not provide any other response.' ),
				array( 'role' => 'user', 'content' => 'STOCKLAND_PROVIDER_TOOL_CALL_TEST' ),
			),
			'temperature' => 0,
			'max_tokens' => 64,
			'parallel_tool_calls' => false,
			'tools' => array( array(
				'type' => 'function',
				'function' => array(
					'name' => $probe,
					'description' => 'A harmless compatibility probe. It has no ERP side effects.',
					'parameters' => array(
						'type' => 'object',
						'properties' => array( 'passed' => array( 'type' => 'boolean' ) ),
						'required' => array( 'passed' ),
						'additionalProperties' => false,
					),
				),
			) ),
			'tool_choice' => array( 'type' => 'function', 'function' => array( 'name' => $probe ) ),
			);
		$auth_mode = (string) ( $route['auth_mode'] ?? ( $anthropic ? 'anthropic' : 'bearer' ) );
		if ( $anthropic || 'anthropic' === $auth_mode ) {
			$headers = array( 'x-api-key' => $route['api_key'], 'anthropic-version' => '2023-06-01', 'Content-Type' => 'application/json', 'Accept' => 'application/json' );
		} elseif ( 'cloudflare_ai_gateway_rest' === $auth_mode ) {
			$headers = array(
				'Authorization' => 'Bearer ' . $route['api_key'],
				'cf-aig-gateway-id' => (string) ( $route['gateway_id'] ?? 'default' ),
				'Content-Type' => 'application/json',
				'Accept' => 'application/json',
			);
		} elseif ( 'cloudflare_ai_gateway' === $auth_mode ) {
			// Legacy provider-native Gateway compatibility mode. New Workers AI setups use the REST mode above.
			$headers = array(
				'cf-aig-authorization' => 'Bearer ' . $route['api_key'],
				'Content-Type' => 'application/json',
				'Accept' => 'application/json',
			);
		} else {
			$headers = array( 'Authorization' => 'Bearer ' . $route['api_key'], 'Content-Type' => 'application/json', 'Accept' => 'application/json', 'X-Title' => 'Stockland Ethiopia ERP Agent Workbench' );
		}
		$response = Stockland_Agent_Provider_Config::remote_post( $route['endpoint'], array(
			'timeout' => 30,
			'redirection' => 0,
			'reject_unsafe_urls' => true,
			'sslverify' => true,
			'headers' => $headers,
			'body' => wp_json_encode( $payload ),
		) );
		if ( is_wp_error( $response ) ) {
			return new WP_Error( 'stockland_route_connection_failed', 'The configured HTTPS provider endpoint could not be reached using the ERP safe HTTP transport.', array( 'status' => 502 ) );
		}
		$status = (int) wp_remote_retrieve_response_code( $response );
		$data = json_decode( wp_remote_retrieve_body( $response ), true );
		$calls = $anthropic ? ( $data['content'] ?? array() ) : ( $data['choices'][0]['message']['tool_calls'] ?? array() );
		$called = false;
		foreach ( (array) $calls as $call ) {
			$name = $anthropic ? (string) ( $call['name'] ?? '' ) : (string) ( $call['function']['name'] ?? '' );
			$input = $anthropic ? ( $call['input'] ?? array() ) : json_decode( (string) ( $call['function']['arguments'] ?? '{}' ), true );
			if ( 'tool_use' === ( $call['type'] ?? '' ) && $anthropic && $probe === $name && is_array( $input ) && true === ( $input['passed'] ?? false ) ) { $called = true; break; }
			if ( ! $anthropic && 'function' === ( $call['type'] ?? '' ) && $probe === $name && is_array( $input ) && true === ( $input['passed'] ?? false ) ) { $called = true; break; }
		}
		if ( $status < 200 || $status >= 300 || ! $called ) {
			return new WP_Error( 'stockland_route_tool_call_test_failed', 'The endpoint did not complete the selected function-calling protocol probe. Check its protocol, model, account quota and tool-call support. HTTP ' . $status . '.', array( 'status' => 502 ) );
		}
		return array(
			'passed' => true,
			'agent_id' => $agent_id,
			'provider' => $route['provider'],
			'label' => $route['label'],
			'model' => $route['model'],
			'message' => 'The endpoint passed the selected function-calling protocol probe. No Stockland business records or ERP tools were sent.',
		);
	}
}

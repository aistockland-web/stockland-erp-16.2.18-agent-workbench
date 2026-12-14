<?php
/**
 * Provider configuration and trusted adapter selection.
 *
 * Endpoints and credentials are server-owned. A model, browser, or JSON agent
 * profile cannot change the provider destination or credential reference.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) { exit; }

class Stockland_Agent_Provider_Config {
	const DEFAULT_ADAPTER = 'openai_responses';
	const DEFAULT_ENDPOINT = 'https://api.openai.com/v1/responses';
	const DEFAULT_ALLOWED_HOSTS = 'api.openai.com';

	private static function setting( $constant, $environment, $default = '' ) {
		if ( defined( $constant ) ) {
			$value = constant( $constant );
			if ( is_scalar( $value ) && '' !== (string) $value ) {
				return trim( (string) $value );
			}
		}
		$value = getenv( $environment );
		if ( false !== $value && '' !== (string) $value ) {
			return trim( (string) $value );
		}
		$stored = self::stored_value( $constant );
		return '' !== $stored ? $stored : (string) $default;
	}

	const OPTION = 'stockland_agent_provider_settings';

	/** Settings screen field => server constant/environment name. */
	private static function field_map() {
		return array(
			'enabled'            => 'STOCKLAND_AGENT_ENABLED',
			'adapter'            => 'STOCKLAND_AGENT_PROVIDER_ADAPTER',
			'endpoint'           => 'STOCKLAND_AGENT_ENDPOINT',
			'model'              => 'STOCKLAND_AGENT_MODEL',
			'transcription_model' => 'STOCKLAND_AGENT_TRANSCRIPTION_MODEL',
			'realtime_model'     => 'STOCKLAND_AGENT_REALTIME_MODEL',
			'allowed_hosts'      => 'STOCKLAND_AGENT_PROVIDER_ALLOWED_HOSTS',
		);
	}

	private static function stored_all() {
		$stored = get_option( self::OPTION, array() );
		return is_array( $stored ) ? $stored : array();
	}

	private static function stored_value( $constant ) {
		if ( 'STOCKLAND_AGENT_API_KEY' === $constant ) {
			return self::stored_api_key();
		}
		$field = array_search( $constant, self::field_map(), true );
		if ( false === $field ) { return ''; }
		$stored = self::stored_all();
		return isset( $stored[ $field ] ) && is_scalar( $stored[ $field ] ) ? trim( (string) $stored[ $field ] ) : '';
	}

	/** True when a constant or environment variable fixes the value, so the screen cannot change it. */
	private static function server_locked( $constant ) {
		if ( defined( $constant ) && is_scalar( constant( $constant ) ) && '' !== (string) constant( $constant ) ) { return true; }
		$value = getenv( $constant );
		return false !== $value && '' !== (string) $value;
	}

	private static function secret_key() {
		$salt = function_exists( 'wp_salt' ) ? (string) wp_salt( 'auth' ) : '';
		return '' === $salt ? '' : hash_hmac( 'sha256', 'stockland-agent-provider-key-v1', $salt, true );
	}

	private static function seal( $plain ) {
		$key = self::secret_key();
		if ( '' === $key || ! function_exists( 'openssl_encrypt' ) ) { return ''; }
		$iv  = random_bytes( 12 );
		$tag = '';
		$ct  = openssl_encrypt( $plain, 'aes-256-gcm', $key, OPENSSL_RAW_DATA, $iv, $tag, '', 16 );
		return false === $ct || 16 !== strlen( $tag ) ? '' : base64_encode( $iv . $tag . $ct );
	}

	private static function unseal( $encoded ) {
		$key = self::secret_key();
		$raw = base64_decode( (string) $encoded, true );
		if ( '' === $key || false === $raw || strlen( $raw ) < 29 || ! function_exists( 'openssl_decrypt' ) ) { return ''; }
		$plain = openssl_decrypt( substr( $raw, 28 ), 'aes-256-gcm', $key, OPENSSL_RAW_DATA, substr( $raw, 0, 12 ), substr( $raw, 12, 16 ), '' );
		return false === $plain ? '' : $plain;
	}

	private static function stored_api_key() {
		$stored = self::stored_all();
		return empty( $stored['api_key_sealed'] ) ? '' : self::unseal( $stored['api_key_sealed'] );
	}

	/** Owner view: never contains the key; shows where each value comes from. */
	public static function settings_view() {
		$view   = array();
		$stored = self::stored_all();
		foreach ( self::field_map() as $field => $constant ) {
			$locked = self::server_locked( $constant );
			$view[ $field ] = array(
				'value'  => $locked ? '' : ( isset( $stored[ $field ] ) ? (string) $stored[ $field ] : '' ),
				'source' => $locked ? 'server' : ( isset( $stored[ $field ] ) && '' !== (string) $stored[ $field ] ? 'settings' : 'default' ),
			);
		}
		$key_locked = self::server_locked( 'STOCKLAND_AGENT_API_KEY' );
		$key        = self::api_key();
		$view['api_key'] = array(
			'set'    => '' !== $key && 'stockland-local-runtime-no-key' !== $key,
			'hint'   => '' !== $key && 'stockland-local-runtime-no-key' !== $key ? '…' . substr( $key, -4 ) : '',
			'source' => $key_locked ? 'server' : ( ! empty( $stored['api_key_sealed'] ) ? 'settings' : 'none' ),
		);
		$view['data_handling_acknowledged'] = ! empty( $stored['data_handling_acknowledged'] );
		$is_openai = 'openai_responses' === self::adapter_id();
		$view['adapter_id'] = self::adapter_id();
		$view['modalities'] = array(
			'recorded_audio' => $is_openai && self::ready() && '' !== self::transcription_endpoint(),
			'live_voice' => $is_openai && self::realtime_ready(),
		);
		$view['adapters'] = array_keys( (array) apply_filters( 'stockland_agent_provider_adapters', array( 'openai_responses' => 1, 'ollama_local' => 1, 'openrouter' => 1 ) ) );
		$view['ready']    = self::ready();
		return $view;
	}

	/**
	 * Save Owner-entered provider settings. Returns the new view or WP_Error.
	 * The key is write-only; an empty key keeps the stored one.
	 */
	public static function save_settings( $input ) {
		if ( ! is_array( $input ) ) {
			return new WP_Error( 'stockland_provider_input', 'Send the provider settings as a JSON object.', array( 'status' => 400 ) );
		}
		$stored  = self::stored_all();
		$adapter = isset( $input['adapter'] ) ? sanitize_key( $input['adapter'] ) : ( $stored['adapter'] ?? '' );
		$adapters = array_keys( (array) apply_filters( 'stockland_agent_provider_adapters', array( 'openai_responses' => 1, 'ollama_local' => 1, 'openrouter' => 1 ) ) );
		if ( '' !== $adapter && ! in_array( $adapter, $adapters, true ) ) {
			return new WP_Error( 'stockland_provider_adapter', 'That provider adapter is not installed.', array( 'status' => 400 ) );
		}
		$next = $stored;
		$next['adapter'] = $adapter;
		foreach ( array( 'model', 'transcription_model', 'realtime_model' ) as $field ) {
			if ( array_key_exists( $field, $input ) ) {
				$value = trim( (string) $input[ $field ] );
				if ( '' !== $value && ! preg_match( '/^[A-Za-z0-9._:\/-]{1,120}$/', $value ) ) {
					return new WP_Error( 'stockland_provider_model', 'Model names may use letters, digits and . _ : / - only.', array( 'status' => 400 ) );
				}
				$next[ $field ] = $value;
			}
		}
		if ( array_key_exists( 'enabled', $input ) ) {
			$next['enabled'] = filter_var( $input['enabled'], FILTER_VALIDATE_BOOLEAN ) ? '1' : '0';
		}
		if ( array_key_exists( 'data_handling_acknowledged', $input ) ) {
			$next['data_handling_acknowledged'] = filter_var( $input['data_handling_acknowledged'], FILTER_VALIDATE_BOOLEAN ) ? 1 : 0;
		}
		if ( array_key_exists( 'allowed_hosts', $input ) ) {
			$hosts = array();
			foreach ( preg_split( '/[\s,]+/', strtolower( (string) $input['allowed_hosts'] ), -1, PREG_SPLIT_NO_EMPTY ) as $host ) {
				if ( ! preg_match( '/^(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,}$/', $host ) ) {
					return new WP_Error( 'stockland_provider_hosts', 'Allowed hosts must be valid domain names such as api.example.com.', array( 'status' => 400 ) );
				}
				$hosts[] = $host;
			}
			$next['allowed_hosts'] = implode( ',', array_unique( $hosts ) );
		}
		if ( array_key_exists( 'endpoint', $input ) ) {
			$endpoint = trim( (string) $input['endpoint'] );
			if ( '' !== $endpoint ) {
				$host = strtolower( (string) wp_parse_url( $endpoint, PHP_URL_HOST ) );
				if ( 'https' === strtolower( (string) wp_parse_url( $endpoint, PHP_URL_SCHEME ) ) && '' !== $host ) {
					$hosts = array_filter( explode( ',', (string) ( $next['allowed_hosts'] ?? '' ) ) );
					if ( ! in_array( $host, $hosts, true ) ) { $hosts[] = $host; }
					$next['allowed_hosts'] = implode( ',', $hosts );
				}
			}
			$next['endpoint'] = $endpoint;
		}
		$new_key = isset( $input['api_key'] ) ? trim( (string) $input['api_key'] ) : '';
		if ( '' !== $new_key ) {
			if ( strlen( $new_key ) > 512 || preg_match( '/\s/', $new_key ) ) {
				return new WP_Error( 'stockland_provider_key', 'The API key looks malformed.', array( 'status' => 400 ) );
			}
			$sealed = self::seal( $new_key );
			if ( '' === $sealed ) {
				return new WP_Error( 'stockland_provider_encrypt', 'The key could not be encrypted on this server.', array( 'status' => 500 ) );
			}
			$next['api_key_sealed'] = $sealed;
		} elseif ( ! empty( $input['clear_api_key'] ) ) {
			unset( $next['api_key_sealed'] );
		}
		// Validate the endpoint under the candidate settings before persisting them.
		$previous = $stored;
		update_option( self::OPTION, $next, false );
		if ( '' !== (string) ( $next['endpoint'] ?? '' ) && '' === self::endpoint() ) {
			update_option( self::OPTION, $previous, false );
			return new WP_Error( 'stockland_provider_endpoint', 'The endpoint must be an https address on an allowed host (or the local Ollama loopback address).', array( 'status' => 400 ) );
		}
		return self::settings_view();
	}

	public static function enabled() {
		$value = self::setting( 'STOCKLAND_AGENT_ENABLED', 'STOCKLAND_AGENT_ENABLED', '0' );
		return in_array( strtolower( $value ), array( '1', 'true', 'yes', 'on' ), true );
	}

	public static function adapter_id() {
		// A server or Owner-saved explicit adapter selection is authoritative.
		// The five-agent OpenRouter room is an optional fallback; it must never
		// silently replace an Owner-selected multimodal OpenAI/Ollama adapter.
		$selected_adapter = self::setting( 'STOCKLAND_AGENT_PROVIDER_ADAPTER', 'STOCKLAND_AGENT_PROVIDER_ADAPTER' );
		if ( '' !== $selected_adapter ) {
			return sanitize_key( $selected_adapter );
		}
		if ( class_exists( 'Stockland_Agent_Provider_Store' ) && Stockland_Agent_Provider_Store::configured() ) {
			return 'openrouter';
		}
		return self::DEFAULT_ADAPTER;
	}

	public static function provider_id() {
		if ( 'openrouter' === self::adapter_id() ) {
			return 'openrouter_free';
		}
		return sanitize_key( self::setting( 'STOCKLAND_AGENT_PROVIDER_ID', 'STOCKLAND_AGENT_PROVIDER_ID', 'primary' ) );
	}

	public static function api_key() {
		if ( 'openrouter' === self::adapter_id() && class_exists( 'Stockland_Agent_Provider_Store' ) ) {
			return Stockland_Agent_Provider_Store::api_key();
		}
		$key = self::setting( 'STOCKLAND_AGENT_API_KEY', 'STOCKLAND_AGENT_API_KEY' );
		// The local adapter runs only on the exact loopback endpoint below and
		// does not require a cloud provider credential.
		return 'ollama_local' === self::adapter_id() ? ( '' !== $key ? $key : 'stockland-local-runtime-no-key' ) : $key;
	}

	public static function model() {
		return self::setting( 'STOCKLAND_AGENT_MODEL', 'STOCKLAND_AGENT_MODEL' );
	}

	public static function endpoint() {
		$default = 'ollama_local' === self::adapter_id() ? 'http://127.0.0.1:11434/v1/responses' : self::DEFAULT_ENDPOINT;
		return self::safe_endpoint(
			self::setting( 'STOCKLAND_AGENT_ENDPOINT', 'STOCKLAND_AGENT_ENDPOINT', $default )
		);
	}

	public static function audio_transcription_model() {
		return self::setting( 'STOCKLAND_AGENT_TRANSCRIPTION_MODEL', 'STOCKLAND_AGENT_TRANSCRIPTION_MODEL', 'gpt-transcribe' );
	}

	public static function realtime_model() {
		return self::setting( 'STOCKLAND_AGENT_REALTIME_MODEL', 'STOCKLAND_AGENT_REALTIME_MODEL' );
	}

	public static function realtime_secret_endpoint() {
		$custom = self::setting( 'STOCKLAND_AGENT_REALTIME_SECRET_ENDPOINT', 'STOCKLAND_AGENT_REALTIME_SECRET_ENDPOINT' );
		if ( '' !== $custom ) {
			return self::safe_endpoint( $custom );
		}
		$endpoint = self::endpoint();
		if ( '' === $endpoint ) { return ''; }
		$host = wp_parse_url( $endpoint, PHP_URL_HOST );
		$scheme = wp_parse_url( $endpoint, PHP_URL_SCHEME );
		if ( ! $host || ! $scheme ) { return ''; }
		return self::safe_endpoint( $scheme . '://' . $host . '/v1/realtime/client_secrets' );
	}

	public static function realtime_calls_endpoint() {
		$custom = self::setting( 'STOCKLAND_AGENT_REALTIME_CALLS_ENDPOINT', 'STOCKLAND_AGENT_REALTIME_CALLS_ENDPOINT' );
		if ( '' !== $custom ) { return self::safe_endpoint( $custom ); }
		$endpoint = self::endpoint();
		if ( '' === $endpoint ) { return ''; }
		$host = wp_parse_url( $endpoint, PHP_URL_HOST );
		$scheme = wp_parse_url( $endpoint, PHP_URL_SCHEME );
		return $host && $scheme ? self::safe_endpoint( $scheme . '://' . $host . '/v1/realtime/calls' ) : '';
	}

	public static function transcription_endpoint() {
		$custom = self::setting( 'STOCKLAND_AGENT_TRANSCRIPTION_ENDPOINT', 'STOCKLAND_AGENT_TRANSCRIPTION_ENDPOINT' );
		if ( '' !== $custom ) { return self::safe_endpoint( $custom ); }
		$endpoint = self::endpoint();
		if ( '' === $endpoint ) { return ''; }
		$derived = preg_replace( '~/responses/?$~', '/audio/transcriptions', $endpoint );
		return $derived === $endpoint ? '' : self::safe_endpoint( $derived );
	}

	/**
	 * Validate remote HTTPS destinations against an Owner-controlled hostname allow-list.
	 * The sole HTTP exception is the explicitly selected local Ollama adapter,
	 * pinned to loopback, port 11434 and the exact /v1/responses path.
	 */
	public static function safe_endpoint( $url ) {
		$url = trim( (string) $url );
		if ( '' === $url || ! filter_var( $url, FILTER_VALIDATE_URL ) ) { return ''; }
		$parts = wp_parse_url( $url );
		if ( ! is_array( $parts ) || empty( $parts['scheme'] ) || empty( $parts['host'] )
			|| isset( $parts['user'] ) || isset( $parts['pass'] ) || isset( $parts['query'] ) || isset( $parts['fragment'] ) ) {
			return '';
		}
		$host = strtolower( rtrim( (string) $parts['host'], '.' ) );
		$is_local_ollama = 'ollama_local' === self::adapter_id()
			&& 'http' === strtolower( (string) $parts['scheme'] )
			&& in_array( $host, array( '127.0.0.1', 'localhost', '::1' ), true )
			&& isset( $parts['port'] ) && 11434 === (int) $parts['port']
			&& isset( $parts['path'] ) && preg_match( '#^/v1/responses/?$#', (string) $parts['path'] );
		if ( ! $is_local_ollama && ( 'https' !== strtolower( (string) $parts['scheme'] )
			|| ( isset( $parts['port'] ) && 443 !== (int) $parts['port'] )
			|| 'localhost' === $host || substr( $host, -6 ) === '.local' ) ) {
			return '';
		}
		if ( filter_var( $host, FILTER_VALIDATE_IP ) && ! $is_local_ollama ) {
			$flags = FILTER_FLAG_NO_PRIV_RANGE | FILTER_FLAG_NO_RES_RANGE;
			if ( ! filter_var( $host, FILTER_VALIDATE_IP, $flags ) ) { return ''; }
		}
		if ( $is_local_ollama ) {
			return esc_url_raw( $url );
		}
		$configured = self::setting( 'STOCKLAND_AGENT_PROVIDER_ALLOWED_HOSTS', 'STOCKLAND_AGENT_PROVIDER_ALLOWED_HOSTS', self::DEFAULT_ALLOWED_HOSTS );
		$allowed_hosts = array_filter( array_map( 'trim', explode( ',', strtolower( $configured ) ) ) );
		$allowed = false;
		foreach ( $allowed_hosts as $allowed_host ) {
			$allowed_host = trim( $allowed_host, ". 	

 " );
			if ( '' !== $allowed_host && ( $host === $allowed_host || substr( $host, -strlen( '.' . $allowed_host ) ) === '.' . $allowed_host ) ) {
				$allowed = true;
				break;
			}
		}
		$allowed = (bool) apply_filters( 'stockland_agent_provider_endpoint_allowed', $allowed, $host, $url );
		return $allowed ? esc_url_raw( $url ) : '';
	}


	/**
	 * Send a request only to an Owner-approved HTTPS provider endpoint.
	 * Redirects are disabled and WordPress revalidates the destination at request time.
	 *
	 * @param string $url Configured provider endpoint.
	 * @param array  $args HTTP arguments.
	 * @return array|WP_Error
	 */
	public static function remote_post( $url, $args = array() ) {
		$url = trim( (string) $url );
		$is_openrouter = 'openrouter' === self::adapter_id()
			&& 'https://openrouter.ai/api/v1/chat/completions' === $url;
		$url = self::safe_endpoint( $url );
		if ( '' === $url && ! $is_openrouter ) {
			return new WP_Error( 'stockland_provider_destination_rejected', 'The provider destination is not an approved endpoint.', array( 'status' => 400 ) );
		}
		if ( $is_openrouter ) {
			// This exact vendor endpoint is fixed in code and is not user-configurable.
			$url = esc_url_raw( 'https://openrouter.ai/api/v1/chat/completions' );
		}
		$args = is_array( $args ) ? $args : array();
		$args['redirection'] = 0;
		$parts = wp_parse_url( $url );
		$host = is_array( $parts ) ? strtolower( rtrim( (string) ( $parts['host'] ?? '' ), '.' ) ) : '';
		$is_local_ollama = 'ollama_local' === self::adapter_id()
			&& is_array( $parts )
			&& 'http' === strtolower( (string) ( $parts['scheme'] ?? '' ) )
			&& in_array( $host, array( '127.0.0.1', 'localhost', '::1' ), true )
			&& isset( $parts['port'] ) && 11434 === (int) $parts['port']
			&& isset( $parts['path'] ) && preg_match( '#^/v1/responses/?$#', (string) $parts['path'] );
		if ( $is_local_ollama ) {
			// This exact loopback exception is scoped to the Owner-selected local adapter.
			unset( $args['reject_unsafe_urls'] );
			return wp_remote_post( $url, $args );
		}
		$args['reject_unsafe_urls'] = true;
		if ( ! function_exists( 'wp_safe_remote_post' ) ) {
			return new WP_Error( 'stockland_provider_safe_http_unavailable', 'Safe remote HTTP validation is unavailable on this server.', array( 'status' => 503 ) );
		}
		return wp_safe_remote_post( $url, $args );
	}
	public static function ready() {
		if ( 'openrouter' === self::adapter_id() ) {
			return class_exists( 'Stockland_Agent_Provider_Store' ) && Stockland_Agent_Provider_Store::ready();
		}
		$key_ready = 'ollama_local' === self::adapter_id() || '' !== self::api_key();
		return self::enabled() && $key_ready && '' !== self::model() && '' !== self::endpoint()
			&& function_exists( 'wp_remote_post' );
	}

	/**
	 * Provider adapters declare Realtime support through a server-side filter.
	 * The OpenAI adapter is the built-in implementation; replacing providers
	 * does not require changing the Stockland assistant frontend.
	 */
	public static function ollama_vision_enabled() {
		$value = self::setting( 'STOCKLAND_OLLAMA_VISION_ENABLED', 'STOCKLAND_OLLAMA_VISION_ENABLED', '0' );
		return in_array( strtolower( $value ), array( '1', 'true', 'yes', 'on' ), true );
	}

	public static function realtime_supported() {
		// The local Ollama adapter never advertises Realtime. A server-side
		// filter may further disable Realtime for cloud adapters.
		$supported = ! in_array( self::adapter_id(), array( 'ollama_local', 'openrouter' ), true );
		return (bool) apply_filters( 'stockland_agent_provider_realtime_supported', $supported, self::adapter_id() );
	}

	public static function realtime_ready() {
		return self::ready() && self::realtime_supported()
			&& '' !== self::realtime_model()
			&& '' !== self::realtime_calls_endpoint();
	}

	/**
	 * Only these currently published Realtime models are declared to accept image input.
	 * Voice readiness alone does not imply live camera-frame support.
	 */
	public static function realtime_image_input_supported() {
		if ( ! self::realtime_ready() ) {
			return false;
		}
		$model = self::realtime_model();
		$supported_models = array(
			'gpt-realtime-2.1',
			'gpt-realtime-2.1-mini',
		);
		$supported = in_array( $model, $supported_models, true );
		return (bool) apply_filters( 'stockland_agent_realtime_image_input_supported', $supported, $model, self::adapter_id() );
	}

	public static function make_adapter( $gateway, $agent = null, $attachments = array() ) {
		$agent_id = is_array( $agent ) ? sanitize_key( (string) ( $agent['id'] ?? '' ) ) : '';
		$route = '' !== $agent_id && class_exists( 'Stockland_Agent_Route_Store' )
			? Stockland_Agent_Route_Store::route_for_agent( $agent_id )
			: null;
		if ( is_array( $route ) && empty( $attachments ) ) {
			if ( 'openai_responses' === ( $route['protocol'] ?? '' ) ) {
				return new Stockland_Agent_OpenAI_Responses_Provider( $gateway, $agent, $route );
			}
			return new Stockland_Agent_Compatible_Chat_Provider( $gateway, $agent );
		}
		if ( is_array( $route ) && ! empty( $attachments ) ) {
			$shared_adapter = self::adapter_id();
			$shared_ready = self::ready();
			$ollama_images_only = 'ollama_local' === $shared_adapter && Stockland_Agent_Provider_Config::ollama_vision_enabled();
			if ( $ollama_images_only ) {
				foreach ( (array) $attachments as $attachment ) {
					if ( ! is_array( $attachment ) || 'image' !== ( $attachment['kind'] ?? '' ) ) {
						$ollama_images_only = false;
						break;
					}
				}
			}
			$usable_shared_fallback = $shared_ready && ( 'openai_responses' === $shared_adapter || $ollama_images_only );
			if ( ! $usable_shared_fallback ) {
				return new WP_Error( 'stockland_agent_route_modality_unsupported', 'This specialist route supports text and ERP function calling only. Configure and test an eligible multimodal provider before sending documents, images, recorded audio or live voice.', array( 'status' => 503 ) );
			}
		}
		if ( ! self::ready() && class_exists( 'Stockland_Agent_Builtin_Provider' ) ) {
			return new Stockland_Agent_Builtin_Provider( $gateway );
		}
		$adapter_id = self::adapter_id();
		$map = array(
			'openai_responses' => 'Stockland_Agent_OpenAI_Responses_Provider',
			'ollama_local' => 'Stockland_Agent_Ollama_Responses_Provider',
			'openrouter' => 'Stockland_Agent_OpenRouter_Provider',
		);
		$map = apply_filters( 'stockland_agent_provider_adapters', $map );
		if ( ! is_array( $map ) || empty( $map[ $adapter_id ] ) || ! is_string( $map[ $adapter_id ] ) ) {
			return new WP_Error( 'stockland_agent_adapter_unavailable', 'The selected provider adapter is not installed.', array( 'status' => 503 ) );
		}
		$class = $map[ $adapter_id ];
		if ( ! class_exists( $class ) || ! is_subclass_of( $class, 'Stockland_Agent_Provider_Interface' ) ) {
			return new WP_Error( 'stockland_agent_adapter_invalid', 'The selected provider adapter does not implement the Stockland provider contract.', array( 'status' => 503 ) );
		}
		return 'openrouter' === $adapter_id ? new $class( $gateway, $agent ) : new $class( $gateway );
	}
}

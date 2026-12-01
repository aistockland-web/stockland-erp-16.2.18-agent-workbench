<?php
/**
 * Replaceable Responses-compatible provider adapter.
 *
 * ERP permissions, data and transaction rules remain in Stockland services.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Responses-compatible provider. The adapter ID and endpoint are selected by
 * server-side configuration; no endpoint, model, secret or PHP class can be
 * selected by browser or model input.
 */
class Stockland_Agent_Responses_Provider implements Stockland_Agent_Provider_Contract {
	const MAX_ROUNDS = 5;
	const MAX_RESPONSE_BYTES = 2097152;
	const MAX_AUDIO_BYTES = 26214400;

	private $gateway;
	private $provider_id;

	public function __construct( $gateway, $provider_id = 'openai_responses' ) {
		$this->gateway = $gateway;
		$this->provider_id = sanitize_key( (string) $provider_id );
	}

	public function provider_id() {
		return $this->provider_id;
	}

	private function setting( $constant, $environment, $default = '' ) {
		return Stockland_Agent_Provider_Factory::setting( $constant, $environment, $default );
	}

	private function truthy_setting( $constant, $environment, $default = false ) {
		$value = $this->setting( $constant, $environment, $default );
		return true === $value || 1 === $value || '1' === (string) $value || 'true' === strtolower( (string) $value );
	}

	private function api_key() {
		return trim( (string) $this->setting( 'STOCKLAND_AGENT_API_KEY', 'STOCKLAND_AGENT_API_KEY' ) );
	}

	private function model() {
		return trim( (string) $this->setting( 'STOCKLAND_AGENT_MODEL', 'STOCKLAND_AGENT_MODEL' ) );
	}

	/**
	 * Resolve a configured HTTPS endpoint. Private-network destinations require
	 * an explicit server-only allow flag; redirects are disabled on every call.
	 *
	 * @return string|WP_Error
	 */
	private function endpoint_base() {
		$base = 'openai_responses' === $this->provider_id
			? 'https://api.openai.com/v1'
			: trim( (string) $this->setting( 'STOCKLAND_AGENT_BASE_URL', 'STOCKLAND_AGENT_BASE_URL' ) );
		if ( '' === $base ) {
			return new WP_Error( 'stockland_agent_endpoint_missing', 'The selected compatible provider has no server-side base URL.', array( 'status' => 503 ) );
		}
		$parts = wp_parse_url( $base );
		if ( ! is_array( $parts ) || 'https' !== strtolower( (string) ( $parts['scheme'] ?? '' ) )
			|| empty( $parts['host'] ) || isset( $parts['user'] ) || isset( $parts['pass'] )
			|| isset( $parts['query'] ) || isset( $parts['fragment'] ) ) {
			return new WP_Error( 'stockland_agent_endpoint_invalid', 'Provider base URL must be a clean HTTPS origin/path without credentials, query or fragment.', array( 'status' => 503 ) );
		}
		$host = strtolower( rtrim( (string) $parts['host'], '.' ) );
		$allow_private = $this->truthy_setting( 'STOCKLAND_AGENT_ALLOW_PRIVATE_ENDPOINT', 'STOCKLAND_AGENT_ALLOW_PRIVATE_ENDPOINT', false );
		if ( ! $allow_private && ( 'localhost' === $host || str_ends_with( $host, '.localhost' ) || str_ends_with( $host, '.local' ) ) ) {
			return new WP_Error( 'stockland_agent_endpoint_private', 'Local provider endpoints require the explicit server-side private-endpoint setting.', array( 'status' => 503 ) );
		}
		if ( ! $allow_private && filter_var( $host, FILTER_VALIDATE_IP ) ) {
			$flags = FILTER_FLAG_NO_PRIV_RANGE | FILTER_FLAG_NO_RES_RANGE;
			if ( false === filter_var( $host, FILTER_VALIDATE_IP, $flags ) ) {
				return new WP_Error( 'stockland_agent_endpoint_private', 'Private or reserved provider IP addresses are not allowed without the explicit server-side private-endpoint setting.', array( 'status' => 503 ) );
			}
		}
		$path = isset( $parts['path'] ) ? '/' . trim( (string) $parts['path'], '/' ) : '';
		return 'https://' . $host . ( isset( $parts['port'] ) ? ':' . absint( $parts['port'] ) : '' ) . $path;
	}

	private function request_json( $url, $payload, $timeout = 30 ) {
		if ( ! $this->is_ready() ) {
			throw new RuntimeException( 'Provider is disabled or missing server-side configuration.' );
		}
		if ( ! is_string( $url ) || ( function_exists( 'wp_http_validate_url' ) && false === wp_http_validate_url( $url ) ) ) {
			throw new RuntimeException( 'Provider endpoint is not a valid HTTP destination.' );
		}
		$body = wp_json_encode( $payload );
		if ( ! is_string( $body ) || strlen( $body ) > self::MAX_RESPONSE_BYTES ) {
			throw new RuntimeException( 'Provider request payload is invalid or exceeds the configured limit.' );
		}
		$response = wp_remote_post(
			$url,
			array(
				'timeout'             => max( 5, min( 90, (int) $timeout ) ),
				'redirection'         => 0,
				'limit_response_size' => self::MAX_RESPONSE_BYTES,
				'headers'             => array(
					'Authorization' => 'Bearer ' . $this->api_key(),
					'Content-Type'  => 'application/json',
					'Accept'        => 'application/json',
				),
				'body'                => $body,
			)
		);
		if ( is_wp_error( $response ) ) {
			throw new RuntimeException( 'Provider network request failed.' );
		}
		$status = (int) wp_remote_retrieve_response_code( $response );
		$data = json_decode( wp_remote_retrieve_body( $response ), true );
		if ( $status < 200 || $status >= 300 || ! is_array( $data ) ) {
			throw new RuntimeException( 'Provider returned an unsuccessful or invalid response (' . $status . ').' );
		}
		return $data;
	}

	public function is_ready() {
		if ( ! $this->truthy_setting( 'STOCKLAND_AGENT_ENABLED', 'STOCKLAND_AGENT_ENABLED', false )
			|| '' === $this->api_key() || '' === $this->model() || ! function_exists( 'wp_remote_post' ) ) {
			return false;
		}
		return ! is_wp_error( $this->endpoint_base() );
	}

	public function capabilities() {
		$ready = $this->is_ready();
		$realtime_model = trim( (string) $this->setting( 'STOCKLAND_AGENT_REALTIME_MODEL', 'STOCKLAND_AGENT_REALTIME_MODEL' ) );
		$transcription_endpoint = trim( (string) $this->setting( 'STOCKLAND_AGENT_TRANSCRIPTION_ENDPOINT', 'STOCKLAND_AGENT_TRANSCRIPTION_ENDPOINT' ) );
		return array(
			'text_input'              => $ready,
			'text_output'             => $ready,
			'function_calling'        => $ready,
			'structured_outputs'      => $ready,
			'streaming'               => false,
			'image_input'             => $ready,
			'document_input'          => $ready,
			'spreadsheet_input'       => $ready,
			'audio_file_transcription'=> $ready && ( 'openai_responses' === $this->provider_id || '' !== $transcription_endpoint ),
			'realtime_audio'          => $ready && '' !== $realtime_model,
			'speech_output'           => $ready && '' !== $realtime_model,
			'video_input'             => false,
			'video_frame_analysis'    => $ready,
		);
	}

	/** Run a bounded Responses-compatible function-call loop. */
	public function run( $history, $tools, $instructions ) {
		$input = array_values( $history );
		$events = array();
		$response = $this->request( $input, $tools, $instructions );
		for ( $round = 0; $round < self::MAX_ROUNDS; $round++ ) {
			$output = isset( $response['output'] ) && is_array( $response['output'] ) ? $response['output'] : array();
			$calls = array_values(
				array_filter(
					$output,
					static function ( $item ) {
						return isset( $item['type'] ) && 'function_call' === $item['type'];
					}
				)
			);
			if ( empty( $calls ) ) {
				return array( 'text' => $this->extract_text( $output ), 'tool_events' => $events );
			}
			foreach ( $output as $item ) {
				$input[] = $item;
			}
			foreach ( $calls as $call ) {
				$name = isset( $call['name'] ) && is_string( $call['name'] ) ? $call['name'] : '';
				$args = json_decode( (string) ( $call['arguments'] ?? '{}' ), true );
				$result = preg_match( '/^stockland_[a-z0-9_]{1,55}$/', $name )
					? $this->gateway->invoke_capability( $name, is_array( $args ) ? $args : array() )
					: array( 'ok' => false, 'error' => 'unknown_capability' );
				$call_id = isset( $call['call_id'] ) ? (string) $call['call_id'] : '';
				$events[] = array( 'name' => $name, 'status' => ! empty( $result['ok'] ) ? 'success' : 'rejected' );
				$input[] = array(
					'type' => 'function_call_output',
					'call_id' => $call_id,
					'output' => wp_json_encode( $result ),
				);
			}
			$response = $this->request( $input, $tools, $instructions );
		}
		return array( 'text' => 'The request reached the registered tool-call limit. Continue in the relevant ERP screen.', 'tool_events' => $events );
	}

	private function request( $input, $tools, $instructions ) {
		$base = $this->endpoint_base();
		if ( is_wp_error( $base ) ) {
			throw new RuntimeException( 'Provider endpoint configuration is invalid.' );
		}
		$functions = array();
		foreach ( $tools as $tool ) {
			$functions[] = array(
				'type' => 'function',
				'name' => $tool['name'],
				'description' => $tool['description'],
				'parameters' => $tool['parameters'],
				'strict' => true,
			);
		}
		return $this->request_json(
			rtrim( $base, '/' ) . '/responses',
			array(
				'model' => $this->model(),
				'instructions' => $instructions,
				'input' => $input,
				'tools' => $functions,
				'parallel_tool_calls' => false,
				'store' => false,
				'max_output_tokens' => 1600,
			),
			45
		);
	}

	/** Transcribe a bounded audio upload using the configured provider's audio endpoint. */
	public function transcribe_audio( $file ) {
		if ( ! $this->is_ready() || ! is_array( $file ) || empty( $file['tmp_name'] ) || ! is_uploaded_file( $file['tmp_name'] ) ) {
			return new WP_Error( 'stockland_agent_audio_invalid', 'The audio upload is missing or invalid.', array( 'status' => 400 ) );
		}
		$size = (int) ( $file['size'] ?? 0 );
		if ( $size < 1 || $size > self::MAX_AUDIO_BYTES ) {
			return new WP_Error( 'stockland_agent_audio_size', 'Audio files must be smaller than 25 MB.', array( 'status' => 413 ) );
		}
		$name = sanitize_file_name( (string) ( $file['name'] ?? 'recording.webm' ) );
		$extension = strtolower( pathinfo( $name, PATHINFO_EXTENSION ) );
		$allowed = array( 'flac', 'mp3', 'mp4', 'mpeg', 'mpga', 'm4a', 'ogg', 'wav', 'webm' );
		if ( ! in_array( $extension, $allowed, true ) ) {
			return new WP_Error( 'stockland_agent_audio_type', 'The audio format is not supported by the configured transcription adapter.', array( 'status' => 415 ) );
		}
		$bytes = file_get_contents( $file['tmp_name'] ); // phpcs:ignore WordPress.WP.AlternativeFunctions.file_get_contents_file_get_contents -- Read only a PHP upload temporary file within the enforced 25 MB limit.
		if ( ! is_string( $bytes ) || strlen( $bytes ) !== $size ) {
			return new WP_Error( 'stockland_agent_audio_read', 'The audio upload could not be read safely.', array( 'status' => 400 ) );
		}
		$base = $this->endpoint_base();
		if ( is_wp_error( $base ) ) {
			return new WP_Error( 'stockland_agent_provider_endpoint', 'Audio provider endpoint is unavailable.', array( 'status' => 503 ) );
		}
		$transcription_model = trim( (string) $this->setting( 'STOCKLAND_AGENT_TRANSCRIPTION_MODEL', 'STOCKLAND_AGENT_TRANSCRIPTION_MODEL', 'gpt-transcribe' ) );
		$url = trim( (string) $this->setting( 'STOCKLAND_AGENT_TRANSCRIPTION_ENDPOINT', 'STOCKLAND_AGENT_TRANSCRIPTION_ENDPOINT', rtrim( $base, '/' ) . '/audio/transcriptions' ) );
		$boundary = 'StocklandBoundary' . wp_generate_password( 24, false, false );
		$body  = '--' . $boundary . "\r\n";
		$body .= 'Content-Disposition: form-data; name="model"' . "\r\n\r\n" . $transcription_model . "\r\n";
		$body .= '--' . $boundary . "\r\n";
		$body .= 'Content-Disposition: form-data; name="file"; filename="' . $name . '"' . "\r\n";
		$body .= 'Content-Type: application/octet-stream' . "\r\n\r\n" . $bytes . "\r\n";
		$body .= '--' . $boundary . "--\r\n";
		$response = wp_remote_post(
			$url,
			array(
				'timeout' => 60,
				'redirection' => 0,
				'limit_response_size' => self::MAX_RESPONSE_BYTES,
				'headers' => array(
					'Authorization' => 'Bearer ' . $this->api_key(),
					'Content-Type' => 'multipart/form-data; boundary=' . $boundary,
					'Accept' => 'application/json',
				),
				'body' => $body,
			)
		);
		if ( is_wp_error( $response ) ) {
			return new WP_Error( 'stockland_agent_transcription_failed', 'The configured transcription service could not be reached.', array( 'status' => 502 ) );
		}
		$status = (int) wp_remote_retrieve_response_code( $response );
		$data = json_decode( wp_remote_retrieve_body( $response ), true );
		if ( $status < 200 || $status >= 300 || ! is_array( $data ) || empty( $data['text'] ) ) {
			return new WP_Error( 'stockland_agent_transcription_failed', 'The transcription service did not return a usable transcript.', array( 'status' => 502 ) );
		}
		return array( 'text' => sanitize_textarea_field( (string) $data['text'] ), 'model' => $transcription_model );
	}

	/** Create a short-lived browser credential; the long-lived key never leaves PHP. */
	public function create_realtime_session( $tools, $instructions ) {
		if ( ! $this->is_ready() ) {
			return new WP_Error( 'stockland_agent_provider_unconfigured', 'The model provider is not configured.', array( 'status' => 503 ) );
		}
		$realtime_model = trim( (string) $this->setting( 'STOCKLAND_AGENT_REALTIME_MODEL', 'STOCKLAND_AGENT_REALTIME_MODEL' ) );
		if ( '' === $realtime_model ) {
			return new WP_Error( 'stockland_agent_realtime_disabled', 'The selected provider has no configured real-time voice model.', array( 'status' => 503 ) );
		}
		$base = $this->endpoint_base();
		if ( is_wp_error( $base ) ) {
			return new WP_Error( 'stockland_agent_provider_endpoint', 'Realtime provider endpoint is unavailable.', array( 'status' => 503 ) );
		}
		$functions = array();
		foreach ( $tools as $tool ) {
			$functions[] = array(
				'type' => 'function',
				'name' => $tool['name'],
				'description' => $tool['description'],
				'parameters' => $tool['parameters'],
			);
		}
		$session = array(
			'type' => 'realtime',
			'model' => $realtime_model,
			'instructions' => $instructions,
			'audio' => array(
				'input' => array( 'turn_detection' => array( 'type' => 'server_vad' ) ),
				'output' => array( 'voice' => 'marin' ),
			),
			'tools' => $functions,
			'tool_choice' => 'auto',
		);
		$client_url = trim( (string) $this->setting( 'STOCKLAND_AGENT_REALTIME_CONNECT_URL', 'STOCKLAND_AGENT_REALTIME_CONNECT_URL', 'https://api.openai.com/v1/realtime/calls' ) );
		$url_parts = wp_parse_url( $client_url );
		if ( ! is_array( $url_parts ) || 'https' !== strtolower( (string) ( $url_parts['scheme'] ?? '' ) ) || empty( $url_parts['host'] ) ) {
			return new WP_Error( 'stockland_agent_realtime_url', 'The real-time connection URL is invalid.', array( 'status' => 503 ) );
		}
		$endpoint = trim( (string) $this->setting( 'STOCKLAND_AGENT_REALTIME_SESSION_ENDPOINT', 'STOCKLAND_AGENT_REALTIME_SESSION_ENDPOINT', rtrim( $base, '/' ) . '/realtime/client_secrets' ) );
		try {
			$data = $this->request_json(
				$endpoint,
				array(
					'expires_after' => array( 'anchor' => 'created_at', 'seconds' => 600 ),
					'session' => $session,
				),
				20
			);
		} catch ( Throwable $error ) {
			return new WP_Error( 'stockland_agent_realtime_session_failed', 'Could not create the short-lived real-time session.', array( 'status' => 502 ) );
		}
		$secret = $data['value'] ?? ( $data['client_secret']['value'] ?? '' );
		if ( ! is_string( $secret ) || '' === $secret ) {
			return new WP_Error( 'stockland_agent_realtime_session_invalid', 'The real-time session service returned no client credential.', array( 'status' => 502 ) );
		}
		return array(
			'client_secret' => $secret,
			'expires_at' => absint( $data['expires_at'] ?? 0 ),
			'connect_url' => $client_url . '?model=' . rawurlencode( $realtime_model ),
			'model' => $realtime_model,
		);
	}

	private function extract_text( $output ) {
		$text = array();
		foreach ( $output as $item ) {
			if ( 'message' !== ( $item['type'] ?? '' ) || empty( $item['content'] ) || ! is_array( $item['content'] ) ) {
				continue;
			}
			foreach ( $item['content'] as $part ) {
				if ( isset( $part['type'], $part['text'] ) && in_array( $part['type'], array( 'output_text', 'refusal' ), true ) ) {
					$text[] = (string) $part['text'];
				}
			}
		}
		return implode( "\n", $text );
	}
}

/** Backwards-compatible class name for the original integrated v1 adapter. */
class Stockland_Agent_OpenAI_Responses_Provider extends Stockland_Agent_Responses_Provider {
}

<?php
/**
 * OpenAI Responses / Realtime provider adapter.
 *
 * This class handles provider transport only. Stockland permissions, typed
 * capability dispatch, business transactions, audit and location scoping stay
 * in Stockland_Agent_Gateway and the owning ERP domain controllers.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/** Provider adapter for the OpenAI Responses and Realtime APIs. */
class Stockland_Agent_OpenAI_Responses_Provider implements Stockland_Agent_Provider_Interface {
	const MAX_ROUNDS = 8;
	const RESPONSE_TIMEOUT = 55;
	const TRANSCRIPTION_TIMEOUT = 60;

	/** @var Stockland_Agent_Gateway */
	private $gateway;

	public function __construct( $gateway ) {
		$this->gateway = $gateway;
	}

	/**
	 * Capabilities for this concrete Responses/Realtime adapter configuration.
	 * Video uploads use sampled frames; live camera images are sent as time-ordered Realtime image frames. Native video tracks are not advertised.
	 *
	 * @return array<string,bool>
	 */
	public function capabilities() {
		return array(
			'text_input' => true,
			'text_output' => true,
			'streaming' => false,
			'function_calling' => true,
			'structured_outputs' => true,
			'image_input' => true,
			'document_input' => true,
			'spreadsheet_input' => true,
			'audio_file_transcription' => '' !== Stockland_Agent_Provider_Config::transcription_endpoint(),
			'realtime_audio_input' => Stockland_Agent_Provider_Config::realtime_ready(),
			'speech_output' => Stockland_Agent_Provider_Config::realtime_ready(),
			'audio_interruption' => Stockland_Agent_Provider_Config::realtime_ready(),
			'video_file_pipeline' => '' !== Stockland_Agent_Provider_Config::transcription_endpoint(),
			'native_video_input' => false,
			'live_camera_frames' => Stockland_Agent_Provider_Config::realtime_image_input_supported(),
		);
	}

	/**
	 * Run one bounded model turn. Attachments are request-scoped and are never
	 * written to conversation history or the public WordPress media library.
	 *
	 * @param array  $history      Current user's conversation messages.
	 * @param array  $tools        Server-filtered typed Stockland tools.
	 * @param string $instructions Server-generated Stockland policy.
	 * @param array  $attachments Validated request-scoped file payloads.
	 * @return array
	 */
	public function run( $history, $tools, $instructions, $attachments = array() ) {
		$input    = $this->build_input( $history, $attachments );
		$events   = array();
		$response = $this->request( $input, $tools, $instructions );

		for ( $round = 0; $round < self::MAX_ROUNDS; $round++ ) {
			$output = isset( $response['output'] ) && is_array( $response['output'] ) ? $response['output'] : array();
			$calls  = array_values(
				array_filter(
					$output,
					static function ( $item ) {
						return isset( $item['type'] ) && 'function_call' === $item['type'];
					}
				)
			);

			if ( empty( $calls ) ) {
				return array(
					'text'        => $this->extract_text( $output ),
					'tool_events' => $events,
				);
			}

			foreach ( $output as $item ) {
				$input[] = $item;
			}

			foreach ( $calls as $call ) {
				$name = isset( $call['name'] ) && is_string( $call['name'] ) ? $call['name'] : '';
				$args = json_decode( (string) ( $call['arguments'] ?? '{}' ), true );
				if ( ! preg_match( '/^stockland_[a-z0-9_]{1,55}$/', $name ) || ! is_array( $args ) ) {
					$result = array( 'ok' => false, 'error' => 'invalid_or_unknown_capability' );
					$event_name = 'unknown_tool';
				} else {
					$result = $this->gateway->invoke_capability( $name, $args );
					$event_name = $name;
				}
				$call_id = isset( $call['call_id'] ) ? (string) $call['call_id'] : '';
				$event = array(
					'name'   => $event_name,
					'status' => ! empty( $result['requires_confirmation'] ) ? 'awaiting_confirmation' : ( ! empty( $result['ok'] ) ? 'success' : 'rejected' ),
				);
				if ( ! empty( $result['requires_confirmation'] ) ) {
					$event['confirmation'] = array(
						'action_id' => (string) ( $result['action_id'] ?? '' ),
						'action_type' => (string) ( $result['action_type'] ?? '' ),
						'summary' => (string) ( $result['summary'] ?? '' ),
						'expires_at' => absint( $result['expires_at'] ?? 0 ),
					);
				}
				$events[] = $event;
				$input[] = array(
					'type'    => 'function_call_output',
					'call_id' => $call_id,
					'output'  => wp_json_encode( $result ),
				);
			}
			$response = $this->request( $input, $tools, $instructions );
		}

		return array(
			'text'        => 'The conversation reached the registered ERP tool-call limit. Continue from the current Stockland module.',
			'tool_events' => $events,
		);
	}

	/**
	 * Convert stored text history and newly validated attachments to Responses
	 * input. PDF page rendering, office document extraction and image handling
	 * are performed by the provider's documented input_file/input_image path.
	 */
	private function build_input( $history, $attachments ) {
		$messages = array();
		foreach ( array_values( (array) $history ) as $index => $item ) {
			if ( ! is_array( $item ) || ! in_array( $item['role'] ?? '', array( 'user', 'assistant', 'system', 'developer' ), true ) ) {
				continue;
			}
			$content = isset( $item['content'] ) && is_string( $item['content'] ) ? $item['content'] : '';
			$messages[] = array(
				'type'    => 'message',
				'role'    => $item['role'],
				'content' => array(
					array(
						'type' => 'input_text',
						'text' => $content,
					),
				),
			);
		}
		if ( empty( $messages ) ) {
			$messages[] = array(
				'type' => 'message',
				'role' => 'user',
				'content' => array( array( 'type' => 'input_text', 'text' => 'Review the attached material.' ) ),
			);
		}

		foreach ( (array) $attachments as $attachment ) {
			if ( ! is_array( $attachment ) || empty( $attachment['base64'] ) || empty( $attachment['mime_type'] ) ) {
				continue;
			}
			$bytes = base64_decode( (string) $attachment['base64'], true );
			if ( false === $bytes ) {
				throw new RuntimeException( 'A validated attachment could not be decoded.' );
			}
			$kind = (string) ( $attachment['kind'] ?? 'file' );
			$name = sanitize_file_name( (string) ( $attachment['filename'] ?? 'attachment' ) );
			$mime = strtolower( (string) $attachment['mime_type'] );

			if ( 'image' === $kind ) {
				if ( 0 !== strpos( $mime, 'image/' ) ) {
					throw new RuntimeException( 'The image attachment MIME type is invalid.' );
				}
				$part = array(
					'type'      => 'input_image',
					'image_url' => 'data:' . $mime . ';base64,' . base64_encode( $bytes ),
					'detail'    => 'auto',
				);
				$messages[ count( $messages ) - 1 ]['content'][] = $part;
				if ( isset( $attachment['timestamp_ms'] ) && null !== $attachment['timestamp_ms'] ) {
					$messages[ count( $messages ) - 1 ]['content'][] = array(
						'type' => 'input_text',
						'text' => 'Video frame source ' . $name . ' at ' . absint( $attachment['timestamp_ms'] ) . ' milliseconds.',
					);
				}
				continue;
			}

			if ( in_array( $kind, array( 'audio', 'video' ), true ) ) {
				$transcript = $this->transcribe( $bytes, $name, $mime );
				$label = 'Transcript of ' . $name . ': ';
				if ( 'video' === $kind ) {
					$label = 'Audio transcript from video ' . $name . ': ';
				}
				$messages[ count( $messages ) - 1 ]['content'][] = array(
					'type' => 'input_text',
					'text' => $label . $transcript,
				);
				continue;
			}

			$messages[ count( $messages ) - 1 ]['content'][] = array(
				'type'      => 'input_file',
				'filename'  => $name,
				'file_data' => 'data:' . $mime . ';base64,' . base64_encode( $bytes ),
				'detail'    => 'auto',
			);
		}
		return $messages;
	}

	/**
	 * Transcribe a bounded uploaded audio/video container with the configured
	 * transcription model. The raw upload stays in this PHP request only.
	 */
	private function transcribe( $bytes, $filename, $mime ) {
		$endpoint = Stockland_Agent_Provider_Config::transcription_endpoint();
		$model    = Stockland_Agent_Provider_Config::audio_transcription_model();
		$key      = Stockland_Agent_Provider_Config::api_key();
		if ( '' === $endpoint || '' === $model || '' === $key ) {
			throw new RuntimeException( 'The selected provider has no compatible recorded-audio transcription adapter configured.' );
		}
		$boundary = '----StocklandAudio' . wp_generate_password( 24, false, false );
		$body  = '--' . $boundary . "\r\n";
		$body .= 'Content-Disposition: form-data; name="model"' . "\r\n\r\n" . $model . "\r\n";
		$body .= '--' . $boundary . "\r\n";
		$body .= 'Content-Disposition: form-data; name="response_format"' . "\r\n\r\njson\r\n";
		$body .= '--' . $boundary . "\r\n";
		$body .= 'Content-Disposition: form-data; name="file"; filename="' . str_replace( array( '"', "\r", "\n" ), '', $filename ) . '"' . "\r\n";
		$body .= 'Content-Type: ' . $mime . "\r\n\r\n" . $bytes . "\r\n";
		$body .= '--' . $boundary . "--\r\n";

		$response = Stockland_Agent_Provider_Config::remote_post(
			$endpoint,
			array(
				'timeout'     => self::TRANSCRIPTION_TIMEOUT,
				'redirection' => 0,
			'reject_unsafe_urls' => true,
				'headers'     => array(
					'Authorization' => 'Bearer ' . $key,
					'Content-Type'  => 'multipart/form-data; boundary=' . $boundary,
				),
				'body' => $body,
			)
		);
		if ( is_wp_error( $response ) ) {
			throw new RuntimeException( 'The audio transcription request could not reach the configured provider.' );
		}
		$status = (int) wp_remote_retrieve_response_code( $response );
		$result = json_decode( wp_remote_retrieve_body( $response ), true );
		if ( $status < 200 || $status >= 300 || ! is_array( $result ) || empty( $result['text'] ) ) {
			throw new RuntimeException( 'The configured provider could not transcribe the selected audio/video file.' );
		}
		return sanitize_textarea_field( (string) $result['text'] );
	}

	/** Call the configured Responses adapter using server-held credentials only. */
	private function request( $input, $tools, $instructions ) {
		$model = Stockland_Agent_Provider_Config::model();
		$key   = Stockland_Agent_Provider_Config::api_key();
		$endpoint = Stockland_Agent_Provider_Config::endpoint();
		if ( '' === $model || '' === $key || '' === $endpoint ) {
			throw new RuntimeException( 'The selected model provider is not configured.' );
		}
		$functions = array();
		foreach ( $tools as $tool ) {
			$functions[] = array(
				'type'        => 'function',
				'name'        => $tool['name'],
				'description' => $tool['description'],
				'parameters'  => $tool['parameters'],
				'strict'      => true,
			);
		}
		$response = Stockland_Agent_Provider_Config::remote_post(
			$endpoint,
			array(
				'timeout'     => self::RESPONSE_TIMEOUT,
				'redirection' => 0,
			'reject_unsafe_urls' => true,
				'headers'     => array(
					'Authorization' => 'Bearer ' . $key,
					'Content-Type'  => 'application/json',
				),
				'body' => wp_json_encode(
					array(
						'model'               => $model,
						'instructions'        => $instructions,
						'input'               => $input,
						'tools'               => $functions,
						'parallel_tool_calls' => false,
						'store'               => false,
						'max_output_tokens'   => max( 512, min( 8192, (int) apply_filters( 'stockland_agent_max_output_tokens', 4096 ) ) ),
					)
				),
			)
		);
		if ( is_wp_error( $response ) ) {
			throw new RuntimeException( 'The configured model provider could not be reached.' );
		}
		$status = (int) wp_remote_retrieve_response_code( $response );
		$body   = json_decode( wp_remote_retrieve_body( $response ), true );
		if ( $status < 200 || $status >= 300 || ! is_array( $body ) ) {
			throw new RuntimeException( 'The configured model provider rejected the request.' );
		}
		return $body;
	}

	/**
	 * Verify the saved endpoint, API key and model with one bounded Responses call.
	 *
	 * @return array|WP_Error
	 */
	public function test_connection() {
		$endpoint = Stockland_Agent_Provider_Config::endpoint();
		$model = Stockland_Agent_Provider_Config::model();
		$key = Stockland_Agent_Provider_Config::api_key();
		$is_local = 'ollama_local' === Stockland_Agent_Provider_Config::adapter_id();
		if ( ! Stockland_Agent_Provider_Config::enabled() || '' === $endpoint || '' === $model || ( ! $is_local && '' === $key ) ) {
			return new WP_Error( 'stockland_provider_not_configured', 'Save and enable the provider endpoint, model and credential before testing the connection.', array( 'status' => 400 ) );
		}
		$body = wp_json_encode( array( 'model' => $model, 'input' => 'Reply with exactly the word OK.', 'max_output_tokens' => 8, 'store' => false ) );
		if ( ! is_string( $body ) ) {
			return new WP_Error( 'stockland_provider_test_payload', 'The provider test request could not be prepared.', array( 'status' => 500 ) );
		}
		$response = Stockland_Agent_Provider_Config::remote_post( $endpoint, array(
			'timeout' => 20,
			'redirection' => 0,
			'headers' => $is_local ? array( 'Content-Type' => 'application/json', 'Accept' => 'application/json' ) : array( 'Authorization' => 'Bearer ' . $key, 'Content-Type' => 'application/json', 'Accept' => 'application/json' ),
			'body' => $body,
		) );
		if ( is_wp_error( $response ) ) {
			return new WP_Error( 'stockland_provider_connection_failed', 'The approved provider connection test could not reach the endpoint (' . sanitize_key( $response->get_error_code() ) . ').', array( 'status' => 503 ) );
		}
		$status = (int) wp_remote_retrieve_response_code( $response );
		$data = json_decode( (string) wp_remote_retrieve_body( $response ), true );
		if ( $status < 200 || $status >= 300 || ! is_array( $data ) ) {
			$code = 401 === $status || 403 === $status ? 'stockland_provider_authentication_failed' : ( 429 === $status ? 'stockland_provider_rate_limited' : 'stockland_provider_request_rejected' );
			$message = 401 === $status ? 'The provider rejected the saved API credential.' : ( 403 === $status ? 'The provider denied access to this account or model.' : ( 429 === $status ? 'The provider is rate-limiting connection tests. Retry later.' : ( $status >= 500 ? 'The provider returned a server error during the connection test.' : 'The provider did not accept the selected endpoint or model.' ) ) );
			return new WP_Error( $code, $message, array( 'status' => $status >= 400 && $status <= 599 ? $status : 502 ) );
		}
		return array( 'ok' => true, 'model' => $model, 'request_id' => isset( $data['id'] ) ? sanitize_text_field( (string) $data['id'] ) : '' );
	}

	/** Mint an ephemeral Realtime session key and attach only allowed ERP tools. */
	public function create_realtime_session( $tools, $instructions ) {
		if ( ! Stockland_Agent_Provider_Config::realtime_ready() ) {
			return new WP_Error( 'stockland_agent_realtime_unconfigured', 'Live voice is not enabled for the selected provider/model.', array( 'status' => 503 ) );
		}
		$functions = array();
		foreach ( (array) $tools as $tool ) {
			if ( ! isset( $tool['name'], $tool['description'], $tool['parameters'] ) ) { continue; }
			$functions[] = array(
				'type' => 'function',
				'name' => $tool['name'],
				'description' => $tool['description'],
				'parameters' => $tool['parameters'],
				'strict' => true,
			);
		}
		$session = array(
			'session' => array(
				'type' => 'realtime',
				'model' => Stockland_Agent_Provider_Config::realtime_model(),
				'instructions' => (string) $instructions,
				'audio' => array(
					'output' => array( 'voice' => 'marin' ),
				),
				'tools' => $functions,
				'tool_choice' => 'auto',
			),
		);
		$safety_identifier = substr( hash_hmac( 'sha256', 'stockland-user:' . get_current_user_id(), wp_salt( 'auth' ) ), 0, 64 );
		$response = Stockland_Agent_Provider_Config::remote_post(
			Stockland_Agent_Provider_Config::realtime_secret_endpoint(),
			array(
				'timeout' => 15,
				'redirection' => 0,
			'reject_unsafe_urls' => true,
				'headers' => array(
					'Authorization' => 'Bearer ' . Stockland_Agent_Provider_Config::api_key(),
					'Content-Type' => 'application/json',
					'OpenAI-Safety-Identifier' => $safety_identifier,
				),
				'body' => wp_json_encode( $session ),
			)
		);
		if ( is_wp_error( $response ) ) {
			return new WP_Error( 'stockland_agent_realtime_session_failed', 'A live voice session could not be created.', array( 'status' => 502 ) );
		}
		$status = (int) wp_remote_retrieve_response_code( $response );
		$data = json_decode( wp_remote_retrieve_body( $response ), true );
		$secret = '';
		if ( is_array( $data ) ) {
			$secret = (string) ( $data['value'] ?? $data['client_secret']['value'] ?? '' );
		}
		if ( $status < 200 || $status >= 300 || '' === $secret ) {
			return new WP_Error( 'stockland_agent_realtime_session_rejected', 'The configured provider rejected the live voice session.', array( 'status' => 502 ) );
		}
		return array(
			'ephemeral_key' => $secret,
			'model' => Stockland_Agent_Provider_Config::realtime_model(),
			'calls_endpoint' => Stockland_Agent_Provider_Config::realtime_calls_endpoint(),
			'expires_at' => isset( $data['expires_at'] ) ? absint( $data['expires_at'] ) : null,
		);
	}

	/** Extract readable message/refusal text from the Responses output list. */
	private function extract_text( $output ) {
		$text = array();
		foreach ( (array) $output as $item ) {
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

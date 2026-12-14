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

	/** @var array Optional per-specialist Responses route override. */
	private $route = array();

	public function __construct( $gateway, $agent = null, $route = null ) {
		$this->gateway = $gateway;
		$this->route = is_array( $route ) ? $route : array();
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
		$model = ! empty( $this->route['model'] ) ? (string) $this->route['model'] : Stockland_Agent_Provider_Config::model();
		$key   = ! empty( $this->route['api_key'] ) ? (string) $this->route['api_key'] : Stockland_Agent_Provider_Config::api_key();
		$endpoint = ! empty( $this->route['endpoint'] ) ? (string) $this->route['endpoint'] : Stockland_Agent_Provider_Config::endpoint();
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
			// Only the Owner-selected local Ollama adapter may use its loopback address; every other provider keeps the SSRF block.
			'reject_unsafe_urls' => ! ( 'ollama_local' === Stockland_Agent_Provider_Config::adapter_id() && in_array( (string) wp_parse_url( $endpoint, PHP_URL_HOST ), array( '127.0.0.1', 'localhost', '[::1]', '::1' ), true ) ),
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
	 * Create a WebRTC Realtime call through the server-side unified interface.
	 * The long-lived provider key never leaves the ERP server; only SDP is returned.
	 */
	public function create_realtime_session( $tools, $instructions, $offer_sdp = '' ) {
		if ( ! Stockland_Agent_Provider_Config::realtime_ready() ) {
			return new WP_Error( 'stockland_agent_realtime_unconfigured', 'Live voice is not enabled for the selected provider/model.', array( 'status' => 503 ) );
		}
		$offer_sdp = trim( (string) $offer_sdp );
		if ( '' === $offer_sdp || strlen( $offer_sdp ) > 50000 || 0 !== strpos( $offer_sdp, 'v=' ) ) {
			return new WP_Error( 'stockland_agent_realtime_offer_invalid', 'The browser WebRTC offer is invalid or exceeds the allowed size.', array( 'status' => 400 ) );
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
			'type' => 'realtime',
			'model' => Stockland_Agent_Provider_Config::realtime_model(),
			'instructions' => (string) $instructions,
			'audio' => array( 'output' => array( 'voice' => 'marin' ) ),
			'tools' => $functions,
			'tool_choice' => 'auto',
		);
		$boundary = '----StocklandRealtime' . wp_generate_password( 24, false, false );
		$body  = '--' . $boundary . "\r\n";
		$body .= 'Content-Disposition: form-data; name="sdp"' . "\r\n";
		$body .= 'Content-Type: application/sdp' . "\r\n\r\n";
		$body .= $offer_sdp . "\r\n";
		$body .= '--' . $boundary . "\r\n";
		$body .= 'Content-Disposition: form-data; name="session"' . "\r\n";
		$body .= 'Content-Type: application/json' . "\r\n\r\n";
		$body .= wp_json_encode( $session ) . "\r\n";
		$body .= '--' . $boundary . "--\r\n";
		$safety_identifier = substr( hash_hmac( 'sha256', 'stockland-user:' . get_current_user_id(), wp_salt( 'auth' ) ), 0, 64 );
		$response = Stockland_Agent_Provider_Config::remote_post(
			Stockland_Agent_Provider_Config::realtime_calls_endpoint(),
			array(
				'timeout' => 30,
				'headers' => array(
					'Authorization' => 'Bearer ' . Stockland_Agent_Provider_Config::api_key(),
					'Content-Type' => 'multipart/form-data; boundary=' . $boundary,
					'OpenAI-Safety-Identifier' => $safety_identifier,
				),
				'body' => $body,
			)
		);
		if ( is_wp_error( $response ) ) {
			return new WP_Error( 'stockland_agent_realtime_session_failed', 'The ERP server could not establish the provider WebRTC session.', array( 'status' => 502 ) );
		}
		$status = (int) wp_remote_retrieve_response_code( $response );
		$answer_sdp = trim( (string) wp_remote_retrieve_body( $response ) );
		if ( $status < 200 || $status >= 300 || ! preg_match( '/^v=0\\r?\\n/m', $answer_sdp ) ) {
			return new WP_Error( 'stockland_agent_realtime_session_rejected', 'The configured provider rejected the live voice WebRTC offer.', array( 'status' => 502 ) );
		}
		return array(
			'answer_sdp' => $answer_sdp,
			'model' => Stockland_Agent_Provider_Config::realtime_model(),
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

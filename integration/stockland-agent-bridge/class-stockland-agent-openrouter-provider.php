<?php
/**
 * OpenRouter Chat Completions adapter. This adapter transports text and typed
 * tool calls only; the Stockland gateway remains the authorization boundary.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) { exit; }

class Stockland_Agent_Compatible_Chat_Provider implements Stockland_Agent_Provider_Interface {
	const MAX_ROUNDS = 4;
	const MAX_TOOL_CALLS = 12;
	/** Legacy public constant retained for existing Stockland integrations. */
	const ENDPOINT = 'https://openrouter.ai/api/v1/chat/completions';
	const DEFAULT_ENDPOINT = self::ENDPOINT;

	private $gateway;
	private $agent_id;

	public function __construct( $gateway, $agent = null ) {
		$this->gateway = $gateway;
		$this->agent_id = is_array( $agent ) && ! empty( $agent['id'] ) ? sanitize_key( (string) $agent['id'] ) : 'product-master';
	}

	public function capabilities() {
		return array(
			'text_input' => true,
			'text_output' => true,
			'streaming' => false,
			'function_calling' => true,
			'structured_outputs' => false,
			'image_input' => false,
			'document_input' => false,
			'spreadsheet_input' => false,
			'audio_file_transcription' => false,
			'realtime_audio_input' => false,
			'speech_output' => false,
			'audio_interruption' => false,
			'video_file_pipeline' => false,
			'native_video_input' => false,
			'live_camera_frames' => false,
		);
	}

	public function run( $history, $tools, $instructions, $attachments = array() ) {
		if ( ! empty( $attachments ) ) {
			throw new RuntimeException( 'The selected compatible text model accepts text and ERP tool calls only. Use an image/document/audio-capable provider for attachments.' );
		}
		$route = class_exists( 'Stockland_Agent_Route_Store' ) ? Stockland_Agent_Route_Store::route_for_agent( $this->agent_id ) : null;
		if ( is_array( $route ) ) {
			$key = (string) $route['api_key'];
			$model = (string) $route['model'];
			$endpoint = (string) $route['endpoint'];
			$provider_id = sanitize_key( (string) $route['provider'] );
			$protocol = (string) ( $route['protocol'] ?? 'openai_chat_completions' );
			$auth_mode = (string) ( $route['auth_mode'] ?? ( 'anthropic_messages' === $protocol ? 'anthropic' : 'bearer' ) );
			$gateway_id = (string) ( $route['gateway_id'] ?? 'default' );
		} else {
			$key = Stockland_Agent_Provider_Store::api_key();
			if ( '' === $key || ! Stockland_Agent_Provider_Store::ready() ) {
				throw new RuntimeException( 'The Owner has not configured an enabled provider route for this specialist.' );
			}
			$model = Stockland_Agent_Provider_Store::model_for_agent( $this->agent_id );
			$endpoint = self::DEFAULT_ENDPOINT;
			$provider_id = 'openrouter';
			$protocol = 'openai_chat_completions';
			$auth_mode = 'bearer';
			$gateway_id = '';
		}
		$messages = array(
			array( 'role' => 'system', 'content' => (string) $instructions ),
		);
		foreach ( array_values( (array) $history ) as $message ) {
			if ( ! is_array( $message ) ) { continue; }
			$role = (string) ( $message['role'] ?? '' );
			if ( ! in_array( $role, array( 'user', 'assistant' ), true ) ) { continue; }
			$content = isset( $message['content'] ) && is_string( $message['content'] ) ? $message['content'] : '';
			if ( '' !== $content ) {
				$messages[] = array( 'role' => $role, 'content' => substr( $content, 0, 16000 ) );
			}
		}
		if ( 1 === count( $messages ) ) {
			$messages[] = array( 'role' => 'user', 'content' => 'Help me with my authorized Stockland ERP work.' );
		}
		$functions = array();
		foreach ( (array) $tools as $tool ) {
			if ( ! is_array( $tool ) || empty( $tool['name'] ) || empty( $tool['parameters'] ) ) { continue; }
			$functions[] = array(
				'type' => 'function',
				'function' => array(
					'name' => (string) $tool['name'],
					'description' => (string) ( $tool['description'] ?? '' ),
					'parameters' => $tool['parameters'],
				),
			);
		}
		$events = array();
		$total_calls = 0;
		for ( $round = 0; $round < self::MAX_ROUNDS; $round++ ) {
			$response = $this->request( $model, $messages, $functions, $endpoint, $key, $provider_id, $protocol, $auth_mode, $gateway_id );
			$anthropic = 'anthropic_messages' === $protocol;
			if ( $anthropic ) {
				$content_blocks = isset( $response['content'] ) && is_array( $response['content'] ) ? $response['content'] : array();
				$tool_calls = $this->anthropic_tool_calls( $content_blocks );
				if ( empty( $tool_calls ) ) {
					$text = $this->message_text( $content_blocks );
					return array( 'text' => '' !== $text ? $text : 'The selected model returned no readable answer.', 'tool_events' => $events );
				}
				$messages[] = array( 'role' => 'assistant', 'content' => $content_blocks );
				$tool_results = array();
			} else {
				$message = $response['choices'][0]['message'] ?? null;
				if ( ! is_array( $message ) ) {
					throw new RuntimeException( 'The configured compatible provider returned an invalid Chat Completions response.' );
				}
				$tool_calls = isset( $message['tool_calls'] ) && is_array( $message['tool_calls'] ) ? $message['tool_calls'] : array();
				if ( empty( $tool_calls ) ) {
					$text = $this->message_text( $message['content'] ?? '' );
					return array( 'text' => '' !== $text ? $text : 'The selected model returned no readable answer.', 'tool_events' => $events );
				}
				$messages[] = $message;
			}
			foreach ( $tool_calls as $call ) {
				$total_calls++;
				if ( $total_calls > self::MAX_TOOL_CALLS ) {
					return array(
						'text' => 'The specialist reached the Stockland ERP tool-call safety limit. Review the completed tool results and continue with a narrower request.',
						'tool_events' => $events,
					);
				}
				$function = is_array( $call ) && is_array( $call['function'] ?? null ) ? $call['function'] : array();
				$name = $anthropic ? (string) ( $call['name'] ?? '' ) : ( isset( $function['name'] ) ? (string) $function['name'] : '' );
				$arguments_raw = $anthropic ? ( $call['input'] ?? array() ) : ( isset( $function['arguments'] ) ? $function['arguments'] : '{}' );
				$args = is_array( $arguments_raw ) ? $arguments_raw : json_decode( (string) $arguments_raw, true );
				$call_id = sanitize_text_field( (string) ( $call['id'] ?? '' ) );
				if ( '' === $call_id || ! preg_match( '/^[a-zA-Z0-9_-]{1,128}$/', $call_id ) ) {
					$call_id = 'stockland-call-' . $total_calls;
				}
				if ( ! preg_match( '/^stockland_[a-z0-9_]{1,55}$/', $name ) || ! is_array( $args ) ) {
					$result = array( 'ok' => false, 'error' => 'invalid_or_unknown_capability' );
					$event_name = 'unknown_tool';
				} else {
					$result = $this->gateway->invoke_capability( $name, $args );
					if ( is_wp_error( $result ) ) {
						$result = array( 'ok' => false, 'error' => $result->get_error_code() );
					} elseif ( ! is_array( $result ) ) {
						$result = array( 'ok' => false, 'error' => 'invalid_gateway_result' );
					}
					$event_name = $name;
				}
				$events[] = array(
					'name' => $event_name,
					'status' => ! empty( $result['requires_confirmation'] ) ? 'awaiting_confirmation' : ( ! empty( $result['ok'] ) ? 'success' : 'rejected' ),
				);
				if ( $anthropic ) {
					$tool_results[] = array( 'type' => 'tool_result', 'tool_use_id' => $call_id, 'content' => wp_json_encode( $result ) );
				} else {
					$messages[] = array( 'role' => 'tool', 'tool_call_id' => $call_id, 'content' => wp_json_encode( $result ) );
				}
			}
			if ( $anthropic && ! empty( $tool_results ) ) {
				$messages[] = array( 'role' => 'user', 'content' => $tool_results );
			}
		}
		return array(
			'text' => 'The specialist reached the maximum model round-trip limit. Review the completed ERP tool results and continue with a narrower request.',
			'tool_events' => $events,
		);
	}

	private function request( $model, $messages, $tools, $endpoint, $key, $provider_id, $protocol = 'openai_chat_completions', $auth_mode = 'bearer', $gateway_id = '' ) {

		if ( 'anthropic_messages' === $protocol ) {
			$system = '';
			if ( isset( $messages[0]['role'] ) && 'system' === $messages[0]['role'] ) {
				$system = (string) ( $messages[0]['content'] ?? '' );
				$messages = array_slice( $messages, 1 );
			}
			$anthropic_tools = array();
			foreach ( (array) $tools as $tool ) {
				$fn = is_array( $tool['function'] ?? null ) ? $tool['function'] : array();
				if ( empty( $fn['name'] ) || ! is_array( $fn['parameters'] ?? null ) ) { continue; }
				$anthropic_tools[] = array( 'name' => (string) $fn['name'], 'description' => (string) ( $fn['description'] ?? '' ), 'input_schema' => $fn['parameters'] );
			}
			$payload = array( 'model' => $model, 'max_tokens' => 2048, 'system' => $system, 'messages' => $messages, 'temperature' => 0.1 );
			if ( $anthropic_tools ) { $payload['tools'] = $anthropic_tools; $payload['tool_choice'] = array( 'type' => 'auto' ); }
			$headers = array( 'x-api-key' => $key, 'anthropic-version' => '2023-06-01', 'Content-Type' => 'application/json', 'Accept' => 'application/json' );
		} else {
		$payload = array(
			'model' => $model,
			'messages' => $messages,
			'temperature' => 0.1,
			'max_tokens' => 2048,
			'parallel_tool_calls' => false,
		);
		// OpenRouter's routing extension is emitted only for the legacy OpenRouter route.
		if ( 'openrouter' === sanitize_key( (string) $provider_id ) ) {
			$payload['provider'] = array( 'allow_fallbacks' => false );
		}
		if ( ! empty( $tools ) ) {
			$payload['tools'] = $tools;
			$payload['tool_choice'] = 'auto';
		}
		if ( 'cloudflare_ai_gateway_rest' === $auth_mode ) {
			$headers = array(
				'Authorization' => 'Bearer ' . $key,
				'cf-aig-gateway-id' => '' !== $gateway_id ? $gateway_id : 'default',
				'Content-Type' => 'application/json',
				'Accept' => 'application/json',
			);
		} elseif ( 'cloudflare_ai_gateway' === $auth_mode ) {
			$headers = array(
				'cf-aig-authorization' => 'Bearer ' . $key,
				'Content-Type' => 'application/json',
				'Accept' => 'application/json',
			);
		} else {
			$headers = array( 'Authorization' => 'Bearer ' . $key, 'Content-Type' => 'application/json', 'Accept' => 'application/json', 'X-Title' => 'Stockland Ethiopia ERP Agent Workbench' );
		}
		}
		$response = Stockland_Agent_Provider_Config::remote_post( $endpoint, array(
			'timeout' => 45,
			'redirection' => 0,
			'reject_unsafe_urls' => true,
			'sslverify' => true,
			'headers' => $headers,
			'body' => wp_json_encode( $payload ),
		) );
		if ( is_wp_error( $response ) ) {
			throw new RuntimeException( 'The configured compatible provider could not be reached from the ERP server.' );
		}
		$status = (int) wp_remote_retrieve_response_code( $response );
		$data = json_decode( wp_remote_retrieve_body( $response ), true );
		if ( $status < 200 || $status >= 300 || ! is_array( $data ) ) {
			throw new RuntimeException( 'The configured compatible provider rejected the model request. Check the selected free model, account quota and provider response status (' . $status . ').' );
		}
		return $data;
	}

	private function anthropic_tool_calls( $blocks ) {
		$calls = array();
		foreach ( (array) $blocks as $block ) {
			if ( ! is_array( $block ) || 'tool_use' !== ( $block['type'] ?? '' ) ) { continue; }
			$calls[] = array( 'id' => (string) ( $block['id'] ?? '' ), 'name' => (string) ( $block['name'] ?? '' ), 'input' => is_array( $block['input'] ?? null ) ? $block['input'] : array() );
		}
		return $calls;
	}

	private function message_text( $content ) {
		if ( is_string( $content ) ) { return trim( $content ); }
		if ( ! is_array( $content ) ) { return ''; }
		$parts = array();
		foreach ( $content as $part ) {
			if ( is_array( $part ) && isset( $part['text'] ) && is_string( $part['text'] ) ) {
				$parts[] = $part['text'];
			}
		}
		return trim( implode( "\n", $parts ) );
	}

	public function create_realtime_session( $tools, $instructions, $offer_sdp = '' ) {
		return new WP_Error( 'stockland_openrouter_realtime_unsupported', 'The selected compatible chat model adapter currently supports text and ERP function calling, not live voice or camera streaming.', array( 'status' => 503 ) );
	}
}

/** Backward-compatible class name for the legacy shared OpenRouter adapter selection. */
class Stockland_Agent_OpenRouter_Provider extends Stockland_Agent_Compatible_Chat_Provider {}

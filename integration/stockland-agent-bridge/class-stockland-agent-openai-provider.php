<?php
/**
 * OpenAI Responses API adapter. ERP business rules remain outside this class.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/** Provider adapter for the OpenAI Responses API. */
class Stockland_Agent_OpenAI_Responses_Provider {
	const ENDPOINT = 'https://api.openai.com/v1/responses';
	const MAX_ROUNDS = 3;

	/** @var Stockland_Agent_Gateway */
	private $gateway;

	public function __construct( $gateway ) {
		$this->gateway = $gateway;
	}

	/** Run a bounded function-call loop against the selected provider. */
	public function run( $history, $tools, $instructions ) {
		$input  = array_values( $history );
		$events = array();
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
				if ( ! preg_match( '/^stockland(?:\.[a-z0-9_]+)+$/', $name ) ) {
					$result = array( 'ok' => false, 'error' => 'unknown_capability' );
					$event_name = 'unknown_tool';
				} else {
					$result = $this->gateway->invoke_capability( $name, is_array( $args ) ? $args : array() );
					$event_name = $name;
				}
				$call_id = isset( $call['call_id'] ) ? (string) $call['call_id'] : '';
				$events[] = array(
					'name'   => $event_name,
					'status' => ! empty( $result['ok'] ) ? 'success' : 'rejected',
				);
				$input[] = array(
					'type'    => 'function_call_output',
					'call_id' => $call_id,
					'output'  => wp_json_encode( $result ),
				);
			}
			$response = $this->request( $input, $tools, $instructions );
		}

		return array(
			'text'        => 'The request reached the tool-call limit. Narrow the request or continue in the relevant ERP screen.',
			'tool_events' => $events,
		);
	}

	/** Call the fixed provider endpoint using server-held credentials only. */
	private function request( $input, $tools, $instructions ) {
		$model = defined( 'STOCKLAND_AGENT_MODEL' ) ? trim( (string) STOCKLAND_AGENT_MODEL ) : '';
		$key   = defined( 'STOCKLAND_AGENT_API_KEY' ) ? trim( (string) STOCKLAND_AGENT_API_KEY ) : '';
		if ( '' === $model || '' === $key ) {
			throw new RuntimeException( 'Provider not configured.' );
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
		$response = wp_remote_post(
			self::ENDPOINT,
			array(
				'timeout'     => 25,
				'redirection' => 0,
				'headers'     => array(
					'Authorization' => 'Bearer ' . $key,
					'Content-Type'  => 'application/json',
				),
				'body'        => wp_json_encode(
					array(
						'model'               => $model,
						'instructions'        => $instructions,
						'input'               => $input,
						'tools'               => $functions,
						'parallel_tool_calls' => false,
						'store'               => false,
						'max_output_tokens'   => 900,
					)
				),
			)
		);
		if ( is_wp_error( $response ) ) {
			throw new RuntimeException( 'Provider network error.' );
		}
		$status = (int) wp_remote_retrieve_response_code( $response );
		$body   = json_decode( wp_remote_retrieve_body( $response ), true );
		if ( $status < 200 || $status >= 300 || ! is_array( $body ) ) {
			throw new RuntimeException( 'Provider request failed.' );
		}
		return $body;
	}

	/** Extract readable message/refusal text from the Responses output list. */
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

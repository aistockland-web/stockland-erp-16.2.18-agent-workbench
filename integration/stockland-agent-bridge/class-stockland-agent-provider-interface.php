<?php
/**
 * Provider-neutral runtime contract. Adapters implement transport only; Stockland
 * permissions, business services, tool schemas and audit remain in the gateway.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) { exit; }

interface Stockland_Agent_Provider_Interface {
	/**
	 * Return explicit capabilities for this adapter/model configuration.
	 * The gateway must hide unsupported modalities rather than infer support.
	 *
	 * @return array<string,bool>
	 */
	public function capabilities();

	/**
	 * Execute one bounded conversation turn.
	 *
	 * @param array $history Prior user/assistant messages.
	 * @param array $tools Current actor's server-filtered tools.
	 * @param string $instructions Server-generated context/instructions.
	 * @param array $attachments Validated request-scoped attachments.
	 * @return array
	 */
	public function run( $history, $tools, $instructions, $attachments = array() );

	/**
	 * Create a short-lived browser Realtime session through this adapter.
	 *
	 * Implementations that do not support live voice return a WP_Error and
	 * declare realtime_audio_input=false/speech_output=false in capabilities().
	 *
	 * @param array  $tools Authorized Stockland tools for the signed-in actor.
	 * @param string $instructions Server-owned agent instructions.
	 * @return array|WP_Error Normalized ephemeral_key/model/calls_endpoint/expires_at contract.
	 */
	public function create_realtime_session( $tools, $instructions, $offer_sdp = '' );
}

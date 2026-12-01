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
	 * Execute one bounded conversation turn.
	 *
	 * @param array $history Prior user/assistant messages.
	 * @param array $tools Current actor's server-filtered tools.
	 * @param string $instructions Server-generated context/instructions.
	 * @param array $attachments Validated request-scoped attachments.
	 * @return array
	 */
	public function run( $history, $tools, $instructions, $attachments = array() );
}

<?php
/**
 * Contract for replaceable Stockland model-provider adapters.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

interface Stockland_Agent_Provider_Contract {
	public function provider_id();
	public function is_ready();
	public function capabilities();
	public function run( $history, $tools, $instructions );
	public function transcribe_audio( $file );
	public function create_realtime_session( $tools, $instructions );
}

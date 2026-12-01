<?php
/**
 * Fixed allow-list provider factory. Configuration selects an adapter ID; it
 * never supplies a PHP class name or executable path.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

final class Stockland_Agent_Provider_Factory {
	/**
	 * Resolve server-side configuration without exposing secrets to the client.
	 *
	 * @param string $name Setting name.
	 * @param string $environment Environment variable name.
	 * @param mixed  $default Default value.
	 * @return mixed
	 */
	public static function setting( $name, $environment, $default = '' ) {
		if ( defined( $name ) ) {
			return constant( $name );
		}
		$value = getenv( $environment );
		return false !== $value ? $value : $default;
	}

	/**
	 * Create one adapter from the source-controlled allow-list.
	 *
	 * @param Stockland_Agent_Gateway $gateway Gateway facade.
	 * @return Stockland_Agent_Provider_Contract|WP_Error
	 */
	public static function create( $gateway ) {
		$id = sanitize_key( (string) self::setting( 'STOCKLAND_AGENT_PROVIDER_ID', 'STOCKLAND_AGENT_PROVIDER_ID', 'openai_responses' ) );
		$adapters = array(
			'openai_responses'      => 'Stockland_Agent_Responses_Provider',
			'compatible_responses'  => 'Stockland_Agent_Responses_Provider',
		);
		if ( ! isset( $adapters[ $id ] ) || ! class_exists( $adapters[ $id ] ) ) {
			return new WP_Error( 'stockland_agent_provider_unknown', 'The selected provider adapter is not installed in the Stockland allow-list.', array( 'status' => 503 ) );
		}
		return new $adapters[ $id ]( $gateway, $id );
	}
}

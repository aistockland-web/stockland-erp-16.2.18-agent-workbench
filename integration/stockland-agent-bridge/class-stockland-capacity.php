<?php
/**
 * Stockland ERP capacity profile.
 *
 * The ERP is a self-contained system. It does not depend on an external server, scheduler, app or AI service.
 * Capacity is therefore a product setting, not a hosting assumption. Profile "full" is the default and is sized for
 * a dedicated or self-managed host; the scheduler and durable job queue themselves are in the automation class (like a SaaS or Odoo deployment). "standard" and "compact" remain available for
 * small hosts and are chosen only by an administrator.
 *
 * @package Stockland_ERP
 */

if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

final class Stockland_Capacity {
	const OPTION  = 'stockland_capacity_profile';
	const DEFAULT = 'full';

	/** @return array<string,array<string,mixed>> */
	public static function profiles() {
		return array(
			'full'     => array(
				'jobs_per_tick'     => 50,
				'label'             => 'Full capacity (dedicated or self-managed host)',
				'daily_chunk'       => 1000,
				'product_chunk'     => 2000,
				'max_import_rows'   => 100000,
				'max_file_bytes'    => 64 * 1024 * 1024,
				'max_physical_rows' => 100050,
				'raise_memory'      => true,
				'tick_budget_ms'    => 15000,
			),
			'standard' => array(
				'jobs_per_tick'     => 25,
				'label'             => 'Standard (VPS)',
				'daily_chunk'       => 300,
				'product_chunk'     => 500,
				'max_import_rows'   => 20000,
				'max_file_bytes'    => 24 * 1024 * 1024,
				'max_physical_rows' => 20050,
				'raise_memory'      => true,
				'tick_budget_ms'    => 8000,
			),
			'compact'  => array(
				'jobs_per_tick'     => 10,
				'label'             => 'Compact (small shared host)',
				'daily_chunk'       => 50,
				'product_chunk'     => 100,
				'max_import_rows'   => 5000,
				'max_file_bytes'    => 8 * 1024 * 1024,
				'max_physical_rows' => 15050,
				'raise_memory'      => false,
				'tick_budget_ms'    => 4000,
			),
		);
	}

	/** Active profile key; unknown stored values fall back to the default. */
	public static function profile_key() {
		$key   = function_exists( 'get_option' ) ? sanitize_key( (string) get_option( self::OPTION, self::DEFAULT ) ) : self::DEFAULT;
		$known = self::profiles();
		return isset( $known[ $key ] ) ? $key : self::DEFAULT;
	}

	/** One value of the active profile. */
	public static function value( $name ) {
		$profiles = self::profiles();
		$profile  = $profiles[ self::profile_key() ];
		return $profile[ $name ] ?? null;
	}

	public static function boot() {
		add_filter( 'stockland_import_daily_chunk', array( __CLASS__, 'filter_daily_chunk' ) );
		add_filter( 'stockland_import_product_chunk', array( __CLASS__, 'filter_product_chunk' ) );
		add_filter( 'stockland_import_max_rows', array( __CLASS__, 'filter_max_rows' ) );
		add_filter( 'stockland_import_max_file_bytes', array( __CLASS__, 'filter_max_file_bytes' ) );
		add_filter( 'stockland_import_max_physical_rows', array( __CLASS__, 'filter_max_physical_rows' ) );
		add_filter( 'stockland_server_automation_budget_ms', array( __CLASS__, 'filter_budget_ms' ) );
		add_filter( 'stockland_server_automation_max_jobs_per_tick', array( __CLASS__, 'filter_jobs_per_tick' ) );
		add_action( 'init', array( __CLASS__, 'raise_memory' ), 1 );
	}

	public static function filter_daily_chunk( $default ) {
		return (int) self::value( 'daily_chunk' );
	}

	public static function filter_product_chunk( $default ) {
		return (int) self::value( 'product_chunk' );
	}

	public static function filter_max_rows( $default ) {
		return (int) self::value( 'max_import_rows' );
	}

	public static function filter_budget_ms( $default ) {
		return (int) self::value( 'tick_budget_ms' );
	}

	public static function filter_jobs_per_tick( $default ) {
		return (int) self::value( 'jobs_per_tick' );
	}

	public static function filter_max_file_bytes( $default ) {
		return (int) self::value( 'max_file_bytes' );
	}

	public static function filter_max_physical_rows( $default ) {
		return (int) self::value( 'max_physical_rows' );
	}

	/**
	 * Ask PHP for the host's own administrative memory allowance when the profile allows it.
	 * It never lowers a limit and does nothing if the host forbids the change.
	 */
	public static function raise_memory() {
		if ( ! self::value( 'raise_memory' ) || ! function_exists( 'wp_raise_memory_limit' ) ) {
			return;
		}
		wp_raise_memory_limit( 'admin' );
	}
}

Stockland_Capacity::boot();

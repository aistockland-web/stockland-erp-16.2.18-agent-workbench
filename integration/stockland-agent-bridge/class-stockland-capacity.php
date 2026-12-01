<?php
/**
 * Stockland ERP capacity profile.
 *
 * The ERP is a self-contained system. It does not depend on an external server, scheduler, app or AI service.
 * Capacity is therefore a product setting, not a hosting assumption. Profile "full" is the default and is sized for
 * a dedicated or self-managed host (like a SaaS or Odoo deployment). "standard" and "compact" remain available for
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
				'label'             => 'Full capacity (dedicated or self-managed host)',
				'tick_interval'     => 60,
				'memory_guard'      => 0.95,
				'daily_chunk'       => 5000,
				'product_chunk'     => 10000,
				'max_import_rows'   => 1000000,
				'max_file_bytes'    => 512 * 1024 * 1024,
				'max_physical_rows' => 1000050,
				'raise_memory'      => true,
				'use_wp_cron'       => true,
				'tick_budget_ms'    => 30000,
				'max_jobs_per_tick'  => 50,
			),
			'standard' => array(
				'label'             => 'Standard (VPS)',
				'tick_interval'     => 300,
				'memory_guard'      => 0.90,
				'daily_chunk'       => 300,
				'product_chunk'     => 500,
				'max_import_rows'   => 20000,
				'max_file_bytes'    => 24 * 1024 * 1024,
				'max_physical_rows' => 20050,
				'raise_memory'      => true,
				'use_wp_cron'       => true,
				'tick_budget_ms'    => 8000,
				'max_jobs_per_tick'  => 15,
			),
			'compact'  => array(
				'label'             => 'Compact (small shared host)',
				'tick_interval'     => 900,
				'memory_guard'      => 0.82,
				'daily_chunk'       => 50,
				'product_chunk'     => 100,
				'max_import_rows'   => 5000,
				'max_file_bytes'    => 8 * 1024 * 1024,
				'max_physical_rows' => 15050,
				'raise_memory'      => false,
				'use_wp_cron'       => false,
				'tick_budget_ms'    => 150,
				'max_jobs_per_tick'  => 3,
			),
		);
	}

	/** Active profile key; unknown stored values fall back to the default. */
	public static function profile_key() {
		$known = self::profiles();
		$environment_default = defined( 'STOCKLAND_CAPACITY_PROFILE' ) ? (string) STOCKLAND_CAPACITY_PROFILE : getenv( 'STOCKLAND_CAPACITY_PROFILE' );
		$environment_default = is_string( $environment_default ) ? sanitize_key( $environment_default ) : self::DEFAULT;
		if ( ! isset( $known[ $environment_default ] ) ) {
			$environment_default = self::DEFAULT;
		}
		$key = function_exists( 'get_option' )
			? sanitize_key( (string) get_option( self::OPTION, $environment_default ) )
			: $environment_default;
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
		if ( ! self::value( 'raise_memory' ) ) {
			return;
		}
		// The supervised CLI worker is not constrained by a shared-host PHP request budget.
		// The operating system and physical server capacity remain the actual resource boundary.
		if ( PHP_SAPI === 'cli' && function_exists( 'ini_set' ) ) {
			$worker_limit = getenv( 'STOCKLAND_WORKER_MEMORY_LIMIT' );
			$worker_limit = is_string( $worker_limit ) && '' !== trim( $worker_limit ) ? trim( $worker_limit ) : '-1';
			@ini_set( 'memory_limit', $worker_limit );
			if ( function_exists( 'set_time_limit' ) ) {
				@set_time_limit( 0 );
			}
			return;
		}
		if ( function_exists( 'wp_raise_memory_limit' ) ) {
			wp_raise_memory_limit( 'admin' );
		}
	}
}

Stockland_Capacity::boot();

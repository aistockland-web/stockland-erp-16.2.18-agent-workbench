<?php
/**
 * Request-driven, server-side automation for Stockland ERP 16.2.18.
 *
 * This is not a daemon and does not create background HTTP requests. A due
 * maintenance tick runs inside the current legitimate WordPress/ERP PHP
 * request. Business events are emitted by the existing ERP controllers after
 * their own transactions have committed.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

require_once __DIR__ . '/class-stockland-capacity.php';
if ( defined( 'STOCKLAND_SERVER_AUTOMATION_LOADED' ) ) {
	return;
}
define( 'STOCKLAND_SERVER_AUTOMATION_LOADED', true );

final class Stockland_Server_Automation {
	const STATE_OPTION = 'stockland_server_automation_state_v1';
	const LOCK_OPTION  = 'stockland_server_automation_lock_v1';
	const EVENTS_OPTION = 'stockland_server_automation_events_v1';
	const TICK_INTERVAL = 900; // Compact-profile default; the active capacity profile decides.
	const CRON_HOOK = 'stockland_server_automation_cron';
	const LOCK_TTL = 30;
	const MAX_EVENTS = 25;
	const MEMORY_SKIP_RATIO = 0.82; // Compact-profile guard; the active capacity profile decides.

	/** Register the scheduler and read-only status endpoint inside WordPress PHP. */
	/** Seconds between ticks for the active capacity profile. */
	private static function tick_interval() {
		return class_exists( 'Stockland_Capacity' ) ? max( 30, (int) Stockland_Capacity::value( 'tick_interval' ) ) : self::TICK_INTERVAL;
	}

	/** Memory share above which a tick is deferred to avoid a fatal out-of-memory error. */
	private static function memory_guard() {
		return class_exists( 'Stockland_Capacity' ) ? (float) Stockland_Capacity::value( 'memory_guard' ) : self::MEMORY_SKIP_RATIO;
	}

	public static function boot() {
		add_filter( 'cron_schedules', array( __CLASS__, 'cron_schedules' ) );
		add_action( self::CRON_HOOK, array( __CLASS__, 'request_tick' ) );
		add_action( 'init', array( __CLASS__, 'ensure_cron' ), 98 );
		add_action( 'init', array( __CLASS__, 'request_tick' ), 99 );
		add_action( 'rest_api_init', array( __CLASS__, 'register_routes' ), 40 );
	}

	/** One-minute schedule used by the ERP's own WordPress cron when the profile enables it. */
	public static function cron_schedules( $schedules ) {
		$schedules['stockland_minute'] = array( 'interval' => 60, 'display' => 'Stockland ERP automation (every minute)' );
		return $schedules;
	}

	/** Schedule or remove the ERP's own cron event according to the capacity profile. No external service is involved. */
	public static function ensure_cron() {
		if ( ! function_exists( 'wp_next_scheduled' ) ) {
			return;
		}
		$wanted = class_exists( 'Stockland_Capacity' ) && Stockland_Capacity::value( 'use_wp_cron' );
		$next   = wp_next_scheduled( self::CRON_HOOK );
		if ( $wanted && ! $next ) {
			wp_schedule_event( time() + 60, 'stockland_minute', self::CRON_HOOK );
		} elseif ( ! $wanted && $next ) {
			wp_clear_scheduled_hook( self::CRON_HOOK );
		}
	}

	/**
	 * Evaluate due work on the current, legitimate server-side request.
	 *
	 * No self-HTTP request, WP-Cron loopback, external scheduler, browser timer,
	 * WP-CLI process or resident worker is created here.
	 *
	 * @return void
	 */
	public static function request_tick() {
		if ( defined( 'WP_CLI' ) && WP_CLI ) {
			return;
		}
		$now = time();
		$state = get_option( self::STATE_OPTION, array() );
		$last_tick = is_array( $state ) ? absint( $state['last_tick_epoch'] ?? 0 ) : 0;
		if ( $last_tick > 0 && ( $now - $last_tick ) < self::tick_interval() ) {
			return;
		}

		$token = wp_generate_uuid4();
		if ( ! self::acquire_lock( $token, $now ) ) {
			return;
		}

		$started = microtime( true );
		$memory = self::memory_snapshot();
		$limit_bytes = (int) ( $memory['limit_bytes'] ?? 0 );
		$peak_bytes = (int) ( $memory['peak_bytes'] ?? 0 );
		$over_memory_budget = $limit_bytes > 0 && $peak_bytes >= (int) floor( $limit_bytes * self::memory_guard() );
		$status = $over_memory_budget ? 'SKIPPED_MEMORY_BUDGET' : 'COMPLETED';
		$error_code = '';

		try {
			if ( ! $over_memory_budget ) {
				// These are intentionally lightweight metadata-only tasks. Additional
				// listeners must be code-reviewed, bounded and must never post ERP data.
				self::compact_event_history();
				$context = array(
					'trigger' => 'REQUEST_DUE_TICK',
					'current_time_gmt' => gmdate( 'c', $now ),
					'memory' => $memory,
					'budget_ms' => class_exists( 'Stockland_Capacity' ) ? (int) Stockland_Capacity::value( 'tick_budget_ms' ) : 150,
					'capacity_profile' => class_exists( 'Stockland_Capacity' ) ? Stockland_Capacity::profile_key() : 'compact',
				);
				do_action( 'stockland_server_automation_tick', $context );
			}

			$elapsed_ms = (int) round( ( microtime( true ) - $started ) * 1000 );
			$state = array(
				'last_tick_epoch' => $now,
				'last_tick_gmt' => gmdate( 'c', $now ),
				'next_due_after_epoch' => $now + self::tick_interval(),
				'status' => $status,
				'elapsed_ms' => $elapsed_ms,
				'memory' => $memory,
				'execution_mode' => 'SERVER_SIDE_CURRENT_REQUEST',
				'autonomous_without_request' => false,
				'external_scheduler_required' => false,
				'error_code' => $error_code,
			);
			update_option( self::STATE_OPTION, $state, false );
		} catch ( Throwable $error ) {
			$status = 'FAILED';
			$error_code = sanitize_key( get_class( $error ) );
			$elapsed_ms = (int) round( ( microtime( true ) - $started ) * 1000 );
			$state = array(
				'last_tick_epoch' => $now,
				'last_tick_gmt' => gmdate( 'c', $now ),
				'next_due_after_epoch' => $now + self::tick_interval(),
				'status' => $status,
				'elapsed_ms' => $elapsed_ms,
				'memory' => $memory,
				'execution_mode' => 'SERVER_SIDE_CURRENT_REQUEST',
				'autonomous_without_request' => false,
				'external_scheduler_required' => false,
				'error_code' => $error_code,
			);
			update_option( self::STATE_OPTION, $state, false );
			if ( class_exists( 'Stockland_Runtime_Diagnostics' ) ) {
				Stockland_Runtime_Diagnostics::log_error( 'Server automation tick failed: ' . $error_code );
			}
		} finally {
			self::release_lock( $token );
		}
	}

	/** Acquire a short-lived atomic WordPress option lock. */
	/** The exact option value created by this request, used for token-matched release. */
	private static $active_lock_value = '';

	/**
	 * Acquire/reclaim a lock with one conditional MySQL upsert.
	 * An unexpired row is never overwritten or deleted by another request.
	 */
	private static function acquire_lock( $token, $now ) {
		global $wpdb;
		$lock_value = (string) $token . '|' . (string) ( $now + self::LOCK_TTL );
		$sql = $wpdb->prepare(
			"INSERT INTO %i (option_name, option_value, autoload) VALUES (%s, %s, 'no')
			ON DUPLICATE KEY UPDATE option_value=IF(CAST(SUBSTRING_INDEX(option_value,'|',-1) AS UNSIGNED)<=%d,VALUES(option_value),option_value)",
			$wpdb->options,
			self::LOCK_OPTION,
			$lock_value,
			$now
		);
		$affected = $wpdb->query( $sql );
		if ( 1 !== (int) $affected && 2 !== (int) $affected ) {
			return false;
		}
		self::$active_lock_value = $lock_value;
		wp_cache_delete( self::LOCK_OPTION, 'options' );
		return true;
	}

	/** Release only this request's exact lock value; leave a replacement lock untouched. */
	private static function release_lock( $token ) {
		global $wpdb;
		if ( '' === self::$active_lock_value || 0 !== strpos( self::$active_lock_value, (string) $token . '|' ) ) {
			return;
		}
		$wpdb->query(
			$wpdb->prepare(
				'DELETE FROM %i WHERE option_name=%s AND option_value=%s',
				$wpdb->options,
				self::LOCK_OPTION,
				self::$active_lock_value
			)
		);
		wp_cache_delete( self::LOCK_OPTION, 'options' );
		self::$active_lock_value = '';
	}

	/** Keep the internal event metadata ring small and free of source payloads. */
	private static function compact_event_history() {
		$events = get_option( self::EVENTS_OPTION, array() );
		if ( ! is_array( $events ) ) {
			$events = array();
		}
		if ( count( $events ) > self::MAX_EVENTS ) {
			$events = array_slice( $events, 0, self::MAX_EVENTS );
			update_option( self::EVENTS_OPTION, $events, false );
		}
	}

	/**
	 * Record a successful server-side business workflow event.
	 *
	 * Only bounded IDs/status metadata are retained. The event hook does not
	 * itself release, approve, post, move stock, or execute a business command.
	 *
	 * @param string $event Allowlisted ERP event key.
	 * @param array  $context Minimal job/location/status metadata.
	 * @return bool Whether the event was stored.
	 */
	public static function record_event( $event, $context = array() ) {
		$allowed = array(
			'daily_pos_staged',
			'daily_pos_released',
			'product_master_staged',
			'product_master_imported',
		);
		$event = sanitize_key( (string) $event );
		if ( ! in_array( $event, $allowed, true ) || ! is_array( $context ) ) {
			return false;
		}

		$entry = array(
			'event_id' => wp_generate_uuid4(),
			'event' => $event,
			'time_gmt' => gmdate( 'c' ),
			'job_id' => absint( $context['job_id'] ?? 0 ),
			'location_id' => absint( $context['location_id'] ?? 0 ),
			'import_type' => sanitize_key( (string) ( $context['import_type'] ?? '' ) ),
			'status' => sanitize_key( (string) ( $context['status'] ?? '' ) ),
		);
		$events = get_option( self::EVENTS_OPTION, array() );
		if ( ! is_array( $events ) ) {
			$events = array();
		}
		array_unshift( $events, $entry );
		$events = array_slice( $events, 0, self::MAX_EVENTS );
		try {
			update_option( self::EVENTS_OPTION, $events, false );
		} catch ( Throwable $error ) {
			// This is observability metadata after a committed business transaction;
			// its failure must never turn a successful ERP commit into an error.
			return false;
		}

		// Code-only internal PHP listeners. Listener failure cannot reverse or
		// misreport the business transaction that has already committed.
		try {
			do_action( 'stockland_server_automation_event', $entry );
			do_action( 'stockland_server_automation_event_' . $event, $entry );
		} catch ( Throwable $error ) {
			if ( class_exists( 'Stockland_Runtime_Diagnostics' ) ) {
				Stockland_Runtime_Diagnostics::log_error( 'Server automation event listener failed: ' . sanitize_key( get_class( $error ) ) );
			}
		}
		return true;
	}

	/** Current PHP memory measurements; no increase or override of host limits. */
	private static function memory_snapshot() {
		$limit = function_exists( 'ini_get' ) ? trim( (string) ini_get( 'memory_limit' ) ) : '';
		$limit_bytes = self::memory_limit_bytes( $limit );
		$used = function_exists( 'memory_get_usage' ) ? memory_get_usage( true ) : 0;
		$peak = function_exists( 'memory_get_peak_usage' ) ? memory_get_peak_usage( true ) : $used;
		return array(
			'memory_limit' => $limit,
			'limit_bytes' => $limit_bytes,
			'used_bytes' => (int) $used,
			'peak_bytes' => (int) $peak,
			'peak_ratio' => $limit_bytes > 0 ? round( $peak / $limit_bytes, 4 ) : null,
			'max_execution_time_seconds' => function_exists( 'ini_get' ) ? absint( ini_get( 'max_execution_time' ) ) : 0,
		);
	}

	/** Convert PHP K/M/G shorthand to bytes without changing php.ini. */
	private static function memory_limit_bytes( $value ) {
		if ( '' === $value || '-1' === $value ) {
			return 0;
		}
		if ( ! preg_match( '/^([0-9]+)\s*([KMG]?)$/i', $value, $matches ) ) {
			return 0;
		}
		$amount = (int) $matches[1];
		$unit = strtoupper( $matches[2] ?? '' );
		$factor = 'G' === $unit ? 1024 * 1024 * 1024 : ( 'M' === $unit ? 1024 * 1024 : ( 'K' === $unit ? 1024 : 1 ) );
		return $amount * $factor;
	}

	/** Register a read-only settings-capability endpoint for current scheduler state. */
	public static function register_routes() {
		register_rest_route(
			'stockland/v16',
			'/system/server-automation',
			array(
				'methods' => WP_REST_Server::READABLE,
				'callback' => array( __CLASS__, 'read_status' ),
				'permission_callback' => array( __CLASS__, 'can_read_status' ),
			)
		);
	}

	/** Owner/Management platform settings permission only. */
	public static function can_read_status() {
		return current_user_can( 'manage_options' ) || current_user_can( 'stockland_manage_settings' );
	}

	/** Return bounded server-side scheduler and trigger status. */
	public static function read_status() {
		$state = get_option( self::STATE_OPTION, array() );
		$events = get_option( self::EVENTS_OPTION, array() );
		return rest_ensure_response(
			array(
				'status' => is_array( $state ) ? $state : array(),
				'events' => is_array( $events ) ? array_slice( $events, 0, 10 ) : array(),
				'scheduler' => array(
					'mode' => 'SERVER_SIDE_REQUEST_DRIVEN',
					'capacity_profile' => class_exists( 'Stockland_Capacity' ) ? Stockland_Capacity::profile_key() : 'compact',
					'tick_interval_seconds' => self::tick_interval(),
					'runs_only_inside_real_requests' => ! ( class_exists( 'Stockland_Capacity' ) && Stockland_Capacity::value( 'use_wp_cron' ) ),
					'autonomous_without_request' => (bool) ( class_exists( 'Stockland_Capacity' ) && Stockland_Capacity::value( 'use_wp_cron' ) ),
					'external_cron_or_worker_required' => false,
					'browser_timer_used' => false,
					'wp_cron_loopback_used' => false,
				),
			)
		);
	}
}

Stockland_Server_Automation::boot();

<?php
/**
 * Atomic per-user, per-capability fixed-window rate limiter.
 *
 * Counters live in this ERP installation's MySQL database. A failed counter
 * write fails closed so model/voice tools cannot run without their guard.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

final class Stockland_Agent_Capability_Rate_Limiter {
	const SCHEMA_VERSION = '1.0.0';
	const SCHEMA_OPTION = 'stockland_agent_capability_rate_schema';
	const WINDOW_MIN_SECONDS = 60;
	const WINDOW_MAX_SECONDS = 3600;
	const LIMIT_MIN = 1;
	const LIMIT_MAX = 1000;
	const RETENTION_DAYS = 2;
	private static $schema_ready = false;

	private static function table_name() {
		global $wpdb;
		return $wpdb->prefix . 'stockland_agent_rate_limits';
	}

	private static function table_exists() {
		global $wpdb;
		$table = self::table_name();
		$found = $wpdb->get_var( $wpdb->prepare( 'SHOW TABLES LIKE %s', $table ) );
		return $table === $found;
	}

	/** Create or migrate the small counter table. */
	public static function ensure_schema() {
		global $wpdb;
		if ( self::$schema_ready && self::table_exists() ) {
			return true;
		}
		if ( self::SCHEMA_VERSION === (string) get_option( self::SCHEMA_OPTION, '' ) && self::table_exists() ) {
			self::$schema_ready = true;
			return true;
		}
		if ( ! function_exists( 'dbDelta' ) ) {
			$upgrade_file = ABSPATH . 'wp-admin/includes/upgrade.php';
			if ( ! is_file( $upgrade_file ) ) {
				return new WP_Error( 'stockland_agent_rate_schema_unavailable', 'The WordPress schema helper is unavailable.', array( 'status' => 503 ) );
			}
			require_once $upgrade_file;
		}
		if ( ! function_exists( 'dbDelta' ) ) {
			return new WP_Error( 'stockland_agent_rate_schema_unavailable', 'The WordPress schema helper is unavailable.', array( 'status' => 503 ) );
		}
		$table = self::table_name();
		$charset = $wpdb->get_charset_collate();
		dbDelta( "CREATE TABLE {$table} (
			user_id bigint(20) unsigned NOT NULL,
			capability varchar(64) NOT NULL,
			window_start bigint(20) unsigned NOT NULL,
			hit_count int(10) unsigned NOT NULL DEFAULT 0,
			expires_at_gmt datetime NOT NULL,
			created_at_gmt datetime NOT NULL,
			updated_at_gmt datetime NOT NULL,
			PRIMARY KEY  (user_id,capability,window_start),
			KEY expires_at_gmt (expires_at_gmt)
		) {$charset};" );
		if ( ! self::table_exists() ) {
			return new WP_Error( 'stockland_agent_rate_schema_failed', 'The Agent capability rate-limit table could not be created.', array( 'status' => 503 ) );
		}
		update_option( self::SCHEMA_OPTION, self::SCHEMA_VERSION, false );
		self::$schema_ready = true;
		return true;
	}

	/**
	 * Atomically consume one capability allowance for the authenticated user.
	 *
	 * @return true|WP_Error
	 */
	public static function consume( $user_id, $capability, $limit, $window_seconds ) {
		global $wpdb;
		$user_id = absint( $user_id );
		$capability = sanitize_key( (string) $capability );
		$limit = (int) $limit;
		$window_seconds = (int) $window_seconds;
		if ( 0 === $user_id || ! preg_match( '/^stockland_[a-z0-9_]{1,55}$/', $capability )
			|| $limit < self::LIMIT_MIN || $limit > self::LIMIT_MAX
			|| $window_seconds < self::WINDOW_MIN_SECONDS || $window_seconds > self::WINDOW_MAX_SECONDS ) {
			return new WP_Error( 'stockland_agent_rate_policy_invalid', 'The Agent capability rate-limit policy is invalid.', array( 'status' => 503 ) );
		}

		$schema = self::ensure_schema();
		if ( is_wp_error( $schema ) ) {
			return $schema;
		}

		$now = time();
		$window_start = (int) ( floor( $now / $window_seconds ) * $window_seconds );
		$expires_at = gmdate( 'Y-m-d H:i:s', $window_start + $window_seconds );
		$now_gmt = gmdate( 'Y-m-d H:i:s', $now );
		$table = self::table_name();

		// INSERT IGNORE elects exactly one first caller for an empty bucket.
		// Every concurrent duplicate then uses a conditional UPDATE whose WHERE
		// clause enforces the threshold under the InnoDB row lock. This avoids
		// read/increment races and does not over-count calls after the limit.
		$insert = $wpdb->prepare(
			"INSERT IGNORE INTO {$table} (user_id,capability,window_start,hit_count,expires_at_gmt,created_at_gmt,updated_at_gmt)
			VALUES (%d,%s,%d,1,%s,%s,%s)",
			$user_id,
			$capability,
			$window_start,
			$expires_at,
			$now_gmt,
			$now_gmt
		);
		$inserted = $wpdb->query( $insert );
		if ( false === $inserted ) {
			return new WP_Error( 'stockland_agent_rate_limit_unavailable', 'The Agent capability rate limit could not be recorded. The tool was not executed.', array( 'status' => 503 ) );
		}

		if ( 0 === (int) $inserted ) {
			$increment = $wpdb->prepare(
				"UPDATE {$table}
				SET hit_count=hit_count+1,updated_at_gmt=%s
				WHERE user_id=%d AND capability=%s AND window_start=%d AND hit_count < %d",
				$now_gmt,
				$user_id,
				$capability,
				$window_start,
				$limit
			);
			$updated = $wpdb->query( $increment );
			if ( false === $updated ) {
				return new WP_Error( 'stockland_agent_rate_limit_unavailable', 'The Agent capability rate limit could not be verified. The tool was not executed.', array( 'status' => 503 ) );
			}
			if ( 0 === (int) $updated ) {
				return new WP_Error(
					'stockland_agent_capability_rate_limited',
					'This Stockland Agent capability has reached its per-user request limit. Please wait for the current window to reset.',
					array(
						'status' => 429,
						'limit' => $limit,
						'window_seconds' => $window_seconds,
						'retry_after_seconds' => max( 1, ( $window_start + $window_seconds ) - $now ),
					)
				);
			}
		} elseif ( 1 !== (int) $inserted ) {
			return new WP_Error( 'stockland_agent_rate_limit_unavailable', 'The Agent capability rate limit returned an unexpected database result. The tool was not executed.', array( 'status' => 503 ) );
		}

		// Best-effort bounded cleanup; it never affects the current bucket.
		if ( ! get_transient( 'stockland_agent_rate_limits_prune' ) ) {
			$cutoff = gmdate( 'Y-m-d H:i:s', $now - ( self::RETENTION_DAYS * DAY_IN_SECONDS ) );
			$wpdb->query( $wpdb->prepare( "DELETE FROM {$table} WHERE expires_at_gmt < %s", $cutoff ) );
			set_transient( 'stockland_agent_rate_limits_prune', 1, HOUR_IN_SECONDS );
		}

		if ( (int) $count > $limit ) {
			return new WP_Error(
				'stockland_agent_capability_rate_limited',
				'This Stockland Agent capability has reached its per-user request limit. Please wait for the current window to reset.',
				array(
					'status' => 429,
					'limit' => $limit,
					'window_seconds' => $window_seconds,
					'retry_after_seconds' => max( 1, ( $window_start + $window_seconds ) - $now ),
				)
			);
		}
		return true;
	}
}

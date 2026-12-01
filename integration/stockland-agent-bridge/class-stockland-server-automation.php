<?php
/**
 * Native Stockland server automation and durable job runner.
 *
 * WordPress/MySQL remains the scheduler and durable queue. Work is executed
 * inside a legitimate WordPress PHP request, WP-Cron event, WP-CLI command or
 * signed external trigger. No second ERP, database or provider is required.
 *
 * No PHP process can run while the host starts no PHP requests. For unattended
 * wall-clock execution, a host cron or external scheduler may call the signed
 * trigger; this is an optional trigger, not a new system of record.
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
	const STATE_OPTION = 'stockland_server_automation_state_v2';
	const LOCK_OPTION = 'stockland_server_automation_lock_v2';
	const EVENTS_OPTION = 'stockland_server_automation_events_v2';
	const QUEUE_SCHEMA_OPTION = 'stockland_server_automation_queue_schema_v1';
	const CRON_HOOK = 'stockland_server_automation_scheduled_tick';
	const TICK_INTERVAL = 60;
	const LOCK_TTL = 40;
	const MAX_EVENTS = 100;
	const DEFAULT_JOB_ATTEMPTS = 5;
	const DEFAULT_JOB_BATCH = 10;
	const DEFAULT_BUDGET_MS = 4000;
	const MEMORY_RESERVE_BYTES = 16 * 1024 * 1024;
	private static $active_lock_value = '';

	/** Current profile interval; the supervised worker can poll more frequently without changing WP-Cron cadence. */
	private static function tick_interval() {
		return class_exists( 'Stockland_Capacity' ) ? max( 30, (int) Stockland_Capacity::value( 'tick_interval' ) ) : self::TICK_INTERVAL;
	}

	/** Register request, native WP-Cron, CLI and authenticated trigger paths. */
	public static function boot() {
		add_filter( 'cron_schedules', array( __CLASS__, 'add_cron_schedule' ) );
		add_action( 'init', array( __CLASS__, 'ensure_scheduled' ), 20 );
		add_action( 'init', array( __CLASS__, 'request_tick' ), 99 );
		add_action( self::CRON_HOOK, array( __CLASS__, 'scheduled_tick' ) );
		add_action( 'rest_api_init', array( __CLASS__, 'register_routes' ), 40 );
		if ( defined( 'WP_CLI' ) && WP_CLI && class_exists( 'WP_CLI' ) && method_exists( 'WP_CLI', 'add_command' ) ) {
			WP_CLI::add_command( 'stockland-automation-run', array( __CLASS__, 'cli_run' ) );
		}
	}

	/** Add a one-minute native WordPress schedule. */
	public static function add_cron_schedule( $schedules ) {
		$schedules['stockland_minutely'] = array(
			'interval' => self::tick_interval(),
			'display' => 'Stockland every minute',
		);
		return $schedules;
	}

	/** Ensure the recurring WP-Cron event exists; no loopback request is made. */
	public static function ensure_scheduled() {
		if ( ! function_exists( 'wp_next_scheduled' ) || ! function_exists( 'wp_schedule_event' ) ) {
			return false;
		}
		$enabled = ! class_exists( 'Stockland_Capacity' ) || (bool) Stockland_Capacity::value( 'use_wp_cron' );
		$next = wp_next_scheduled( self::CRON_HOOK );
		if ( ! $enabled ) {
			if ( $next && function_exists( 'wp_clear_scheduled_hook' ) ) {
				wp_clear_scheduled_hook( self::CRON_HOOK );
			}
			return true;
		}
		if ( $next && function_exists( 'wp_get_scheduled_event' ) ) {
			$event = wp_get_scheduled_event( self::CRON_HOOK );
			if ( is_object( $event ) && isset( $event->interval ) && (int) $event->interval !== self::tick_interval() ) {
				if ( function_exists( 'wp_clear_scheduled_hook' ) ) {
					wp_clear_scheduled_hook( self::CRON_HOOK );
				}
				$next = false;
			}
		}
		if ( ! $next ) {
			wp_schedule_event( time() + 60, 'stockland_minutely', self::CRON_HOOK );
		}
		return true;
	}

	/** Ordinary request fallback; WP-Cron and CLI use their dedicated callbacks. */
	public static function request_tick() {
		if ( ( defined( 'DOING_CRON' ) && DOING_CRON ) || ( defined( 'WP_CLI' ) && WP_CLI ) || ( defined( 'STOCKLAND_SUPERVISED_WORKER' ) && STOCKLAND_SUPERVISED_WORKER ) ) {
			return;
		}
		self::run_tick( 'REQUEST_FALLBACK', false );
	}

	/** Scheduled WP-Cron callback. Unlike the request fallback, this is allowed during DOING_CRON. */
	public static function scheduled_tick() {
		return self::run_tick( 'WORDPRESS_CRON', true );
	}

	/** Optional WP-CLI operation: wp stockland-automation-run */
	public static function cli_run() {
		$result = self::run_tick( 'WP_CLI', true );
		if ( class_exists( 'WP_CLI' ) ) {
			WP_CLI::log( wp_json_encode( $result ) );
		}
		return $result;
	}

	/** Execute one bounded batch from the persistent queue. */
	public static function run_tick( $trigger = 'INTERNAL', $force = false ) {
		$now = time();
		$state = get_option( self::STATE_OPTION, array() );
		$last_tick = is_array( $state ) ? absint( $state['last_tick_epoch'] ?? 0 ) : 0;
		if ( ! $force && $last_tick > 0 && ( $now - $last_tick ) < self::tick_interval() ) {
			return array( 'status' => 'NOT_DUE', 'next_due_after_epoch' => $last_tick + self::TICK_INTERVAL );
		}

		$token = wp_generate_uuid4();
		if ( ! self::acquire_lock( $token, $now ) ) {
			return array( 'status' => 'LOCKED' );
		}

		$started = microtime( true );
		$memory = self::memory_snapshot();
		$budget_ms = self::execution_budget_ms( $memory );
		$memory_headroom = self::memory_headroom_bytes( $memory );
		$queue = array( 'processed' => 0, 'completed' => 0, 'retried' => 0, 'dead' => 0, 'yield_reason' => '' );
		$error_code = '';
		$status = 'COMPLETED';

		try {
			$schema = self::ensure_queue_schema();
			if ( is_wp_error( $schema ) ) {
				throw new RuntimeException( 'queue_schema_unavailable' );
			}
			self::compact_event_history();
			$context = array(
				'trigger' => sanitize_key( (string) $trigger ),
				'current_time_gmt' => gmdate( 'c', $now ),
				'memory' => $memory,
				'memory_headroom_bytes' => $memory_headroom,
				'budget_ms' => $budget_ms,
				'deadline_monotonic' => microtime( true ) + ( $budget_ms / 1000 ),
			);
			do_action( 'stockland_server_automation_tick', $context );
			// Idempotent daily maintenance tasks run through the same durable queue.
			// Their database changes are limited to expired nonce cleanup and bounded
			// event-observability history; ERP business records are untouched.
			$maintenance_day = gmdate( 'Ymd', $now );
			self::enqueue_task( 'maintenance_prune_trigger_nonces', array( 'day' => $maintenance_day ), 'maintenance-prune-nonces-' . $maintenance_day, 3, 0 );
			self::enqueue_task( 'maintenance_compact_event_history', array( 'day' => $maintenance_day ), 'maintenance-compact-events-' . $maintenance_day, 3, 0 );
			$queue = self::process_queue( $context );
			if ( ! empty( $queue['yield_reason'] ) ) {
				$status = 'YIELDED';
			}
		} catch ( Throwable $error ) {
			$status = 'FAILED';
			$error_code = sanitize_key( get_class( $error ) );
			if ( class_exists( 'Stockland_Runtime_Diagnostics' ) ) {
				Stockland_Runtime_Diagnostics::log_error( 'Server automation tick failed: ' . $error_code );
			}
		}

		$elapsed_ms = (int) round( ( microtime( true ) - $started ) * 1000 );
		$state = array(
			'last_tick_epoch' => $now,
			'last_tick_gmt' => gmdate( 'c', $now ),
			'next_due_after_epoch' => $now + self::tick_interval(),
			'status' => $status,
			'elapsed_ms' => $elapsed_ms,
			'budget_ms' => $budget_ms,
			'memory' => $memory,
			'memory_headroom_bytes' => $memory_headroom,
			'execution_mode' => 'WORDPRESS_MYSQL_DURABLE_QUEUE',
			'trigger' => sanitize_key( (string) $trigger ),
			'autonomous_without_request' => in_array( (string) $trigger, array( 'SUPERVISED_PHP_CLI_WORKER', 'WP_CLI' ), true ),
			'external_scheduler_required_for_quiet_site' => ! in_array( (string) $trigger, array( 'SUPERVISED_PHP_CLI_WORKER', 'WP_CLI' ), true ),
			'error_code' => $error_code,
			'queue' => $queue,
		);
		update_option( self::STATE_OPTION, $state, false );
		self::release_lock( $token );
		return $state;
	}

	/** Convert PHP K/M/G shorthand to bytes. */
	private static function parse_ini_bytes( $value ) {
		$value = trim( (string) $value );
		if ( '' === $value || '-1' === $value || '0' === $value ) {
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

	/** Current PHP memory and execution limits. */
	private static function memory_snapshot() {
		$limit = function_exists( 'ini_get' ) ? trim( (string) ini_get( 'memory_limit' ) ) : '';
		$limit_bytes = self::parse_ini_bytes( $limit );
		$used = function_exists( 'memory_get_usage' ) ? memory_get_usage( true ) : 0;
		$peak = function_exists( 'memory_get_peak_usage' ) ? memory_get_peak_usage( true ) : $used;
		$max_execution = function_exists( 'ini_get' ) ? absint( ini_get( 'max_execution_time' ) ) : 0;
		return array(
			'memory_limit' => $limit,
			'limit_bytes' => $limit_bytes,
			'used_bytes' => (int) $used,
			'peak_bytes' => (int) $peak,
			'peak_ratio' => $limit_bytes > 0 ? round( $peak / $limit_bytes, 4 ) : null,
			'max_execution_time_seconds' => $max_execution,
		);
	}

	/** Available memory after a configurable reserve for WordPress and the current request. */
	private static function memory_headroom_bytes( $memory ) {
		$limit = (int) ( $memory['limit_bytes'] ?? 0 );
		if ( $limit <= 0 ) {
			return PHP_INT_MAX;
		}
		$reserve = max( 8 * 1024 * 1024, (int) apply_filters( 'stockland_server_automation_memory_reserve_bytes', self::MEMORY_RESERVE_BYTES, $memory ) );
		return max( 0, $limit - (int) ( $memory['used_bytes'] ?? 0 ) - $reserve );
	}

	/** Derive a batch time budget from the host's configured PHP execution window. */
	private static function execution_budget_ms( $memory ) {
		$profile_budget = class_exists( 'Stockland_Capacity' ) ? (int) Stockland_Capacity::value( 'tick_budget_ms' ) : self::DEFAULT_BUDGET_MS;
		$requested = (int) apply_filters( 'stockland_server_automation_budget_ms', $profile_budget, $memory );
		$requested = max( 500, min( 60000, $requested ) );
		$max_execution = (int) ( $memory['max_execution_time_seconds'] ?? 0 );
		if ( $max_execution > 0 ) {
			$host_budget = max( 500, ( $max_execution - 2 ) * 1000 );
			$requested = min( $requested, $host_budget );
		}
		return $requested;
	}

	/** Atomic lock via the WordPress options table. */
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

	/** Release only the exact lock created by this invocation. */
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

	private static function queue_table() {
		global $wpdb;
		return $wpdb->prefix . 'stockland_agent_jobs';
	}

	private static function nonce_table() {
		global $wpdb;
		return $wpdb->prefix . 'stockland_agent_trigger_nonces';
	}

	/** Install or upgrade additive MySQL tables. */
	public static function ensure_queue_schema() {
		global $wpdb;
		if ( '1.0.0' === (string) get_option( self::QUEUE_SCHEMA_OPTION, '' ) ) {
			return true;
		}
		if ( ! function_exists( 'dbDelta' ) ) {
			$upgrade_file = ABSPATH . 'wp-admin/includes/upgrade.php';
			if ( ! is_file( $upgrade_file ) ) {
				return new WP_Error( 'stockland_automation_schema_unavailable', 'WordPress dbDelta is unavailable.', array( 'status' => 503 ) );
			}
			require_once $upgrade_file;
		}
		if ( ! function_exists( 'dbDelta' ) ) {
			return new WP_Error( 'stockland_automation_schema_unavailable', 'WordPress dbDelta is unavailable.', array( 'status' => 503 ) );
		}
		$charset = $wpdb->get_charset_collate();
		$jobs = self::queue_table();
		$nonces = self::nonce_table();
		dbDelta( "CREATE TABLE {$jobs} (
			id bigint(20) unsigned NOT NULL AUTO_INCREMENT,
			job_id char(36) NOT NULL,
			task_type varchar(96) NOT NULL,
			payload_json longtext NOT NULL,
			idempotency_key char(64) NOT NULL,
			status varchar(16) NOT NULL DEFAULT 'QUEUED',
			attempts smallint(5) unsigned NOT NULL DEFAULT 0,
			max_attempts smallint(5) unsigned NOT NULL DEFAULT 5,
			run_after_gmt datetime NOT NULL,
			lease_token char(36) NOT NULL DEFAULT '',
			lease_expires_gmt datetime NULL,
			result_json longtext NULL,
			last_error text NULL,
			created_at_gmt datetime NOT NULL,
			updated_at_gmt datetime NOT NULL,
			completed_at_gmt datetime NULL,
			PRIMARY KEY  (id),
			UNIQUE KEY job_id (job_id),
			UNIQUE KEY idempotency_key (idempotency_key),
			KEY queue_due (status,run_after_gmt,id),
			KEY queue_lease (status,lease_expires_gmt)
		) {$charset};" );
		dbDelta( "CREATE TABLE {$nonces} (
			nonce_hash char(64) NOT NULL,
			created_at_gmt datetime NOT NULL,
			expires_at_gmt datetime NOT NULL,
			PRIMARY KEY  (nonce_hash),
			KEY nonce_expiry (expires_at_gmt)
		) {$charset};" );
		$jobs_exists = $wpdb->get_var( $wpdb->prepare( 'SHOW TABLES LIKE %s', $jobs ) );
		$nonces_exists = $wpdb->get_var( $wpdb->prepare( 'SHOW TABLES LIKE %s', $nonces ) );
		if ( $jobs !== $jobs_exists || $nonces !== $nonces_exists ) {
			return new WP_Error( 'stockland_automation_schema_failed', 'Stockland automation tables could not be created.', array( 'status' => 500 ) );
		}
		update_option( self::QUEUE_SCHEMA_OPTION, '1.0.0', false );
		return true;
	}

	/**
	 * Return the built-in queue handlers plus trusted, source-registered extensions.
	 * JSON profiles and model output can never create executable callbacks.
	 */
	private static function task_handlers() {
		$event_names = array(
			'daily_pos_staged',
			'daily_pos_released',
			'product_master_staged',
			'product_master_imported',
		);
		$event_dispatcher = static function ( $payload, $context ) use ( $event_names ) {
			$event = sanitize_key( (string) ( $payload['event'] ?? '' ) );
			if ( ! in_array( $event, $event_names, true ) ) {
				return new WP_Error( 'stockland_automation_event_invalid', 'The queued ERP event is not allow-listed.' );
			}
			// These are explicitly post-commit extension points. A handler may
			// perform additional work only through its own registered ERP service.
			do_action( 'stockland_server_automation_async_event', $payload, $context );
			do_action( 'stockland_server_automation_async_event_' . $event, $payload, $context );
			return array(
				'dispatched' => true,
				'event' => $event,
				'job_id' => (string) ( $context['job_id'] ?? '' ),
			);
		};
		$handlers = array();
		foreach ( $event_names as $event ) {
			$handlers[ 'event_' . $event ] = $event_dispatcher;
		}
		$handlers['maintenance_prune_trigger_nonces'] = static function ( $payload, $context ) {
			global $wpdb;
			$table = self::nonce_table();
			$now = gmdate( 'Y-m-d H:i:s' );
			$deleted = $wpdb->query( $wpdb->prepare( "DELETE FROM {$table} WHERE expires_at_gmt<=%s", $now ) );
			return array( 'maintenance' => 'prune_trigger_nonces', 'deleted' => max( 0, (int) $deleted ) );
		};
		$handlers['maintenance_compact_event_history'] = static function ( $payload, $context ) {
			self::compact_event_history();
			return array( 'maintenance' => 'compact_event_history', 'retained' => self::MAX_EVENTS );
		};

		$extensions = apply_filters( 'stockland_server_automation_task_handlers', $handlers );
		if ( ! is_array( $extensions ) ) {
			return $handlers;
		}
		$valid = array();
		foreach ( $extensions as $name => $callback ) {
			$name = sanitize_key( str_replace( '.', '_', (string) $name ) );
			if ( preg_match( '/^[a-z][a-z0-9_-]{1,95}$/', $name ) && is_callable( $callback ) ) {
				$valid[ $name ] = $callback;
			}
		}
		return $valid;
	}

	/**
	 * Enqueue a registered code-owned task with deterministic idempotency.
	 *
	 * @param string $task_type Registered task handler key.
	 * @param array  $payload Small, validated metadata payload.
	 * @param string $idempotency_key Optional source-operation idempotency key.
	 * @param int    $max_attempts Retry ceiling.
	 * @param int    $delay_seconds Initial delay.
	 * @return array|WP_Error
	 */
	public static function enqueue_task( $task_type, $payload, $idempotency_key = '', $max_attempts = 5, $delay_seconds = 0 ) {
		global $wpdb;
		$schema = self::ensure_queue_schema();
		if ( is_wp_error( $schema ) ) {
			return $schema;
		}
		$task_type = sanitize_key( str_replace( '.', '_', (string) $task_type ) );
		$handlers = self::task_handlers();
		if ( ! isset( $handlers[ $task_type ] ) ) {
			return new WP_Error( 'stockland_automation_handler_unregistered', 'The requested automation task has no installed, code-registered handler.', array( 'status' => 400 ) );
		}
		if ( ! is_array( $payload ) ) {
			return new WP_Error( 'stockland_automation_payload_invalid', 'Automation task payload must be a bounded object.', array( 'status' => 400 ) );
		}
		$payload_json = wp_json_encode( $payload );
		if ( ! is_string( $payload_json ) || strlen( $payload_json ) > 65536 ) {
			return new WP_Error( 'stockland_automation_payload_too_large', 'Automation task payload exceeds 64 KB.', array( 'status' => 413 ) );
		}
		$idempotency_key = '' !== (string) $idempotency_key
			? hash( 'sha256', (string) $idempotency_key )
			: hash( 'sha256', $task_type . "\n" . $payload_json );
		$now = time();
		$job_id = wp_generate_uuid4();
		$table = self::queue_table();
		$insert_sql = $wpdb->prepare(
			"INSERT IGNORE INTO %i (
				job_id,task_type,payload_json,idempotency_key,status,attempts,max_attempts,
				run_after_gmt,created_at_gmt,updated_at_gmt
			) VALUES (%s,%s,%s,%s,%s,%d,%d,%s,%s,%s)",
			$table,
			$job_id,
			$task_type,
			$payload_json,
			$idempotency_key,
			'QUEUED',
			0,
			max( 1, min( 10, absint( $max_attempts ) ) ),
			gmdate( 'Y-m-d H:i:s', $now + max( 0, absint( $delay_seconds ) ) ),
			gmdate( 'Y-m-d H:i:s', $now ),
			gmdate( 'Y-m-d H:i:s', $now )
		);
		$inserted = $wpdb->query( $insert_sql );
		if ( false === $inserted ) {
			return new WP_Error( 'stockland_automation_enqueue_failed', 'The automation job could not be persisted.', array( 'status' => 500 ) );
		}
		if ( 1 === (int) $inserted ) {
			return array( 'job_id' => $job_id, 'status' => 'QUEUED', 'duplicate' => false );
		}

		// INSERT IGNORE makes the expected unique-key race quiet. Re-read the
		// idempotency row and reject reuse of one key for a different task/payload.
		$existing = $wpdb->get_row(
			$wpdb->prepare( "SELECT job_id,task_type,payload_json,status,attempts,created_at_gmt FROM {$table} WHERE idempotency_key=%s LIMIT 1", $idempotency_key ),
			ARRAY_A
		);
		if ( is_array( $existing ) ) {
			if ( (string) ( $existing['task_type'] ?? '' ) !== $task_type || (string) ( $existing['payload_json'] ?? '' ) !== $payload_json ) {
				return new WP_Error( 'stockland_automation_idempotency_conflict', 'The idempotency key is already bound to a different automation task or payload.', array( 'status' => 409 ) );
			}
			return array( 'job_id' => $existing['job_id'], 'status' => $existing['status'], 'duplicate' => true );
		}
		return new WP_Error( 'stockland_automation_enqueue_failed', 'The automation job could not be persisted.', array( 'status' => 500 ) );
	}

	/** Atomically claim one due job or reclaim a worker lease that expired. */
	private static function claim_job() {
		global $wpdb;
		$table = self::queue_table();
		$now = gmdate( 'Y-m-d H:i:s' );
		$rows = $wpdb->get_results(
			$wpdb->prepare(
				"SELECT id,job_id,task_type,payload_json,attempts,max_attempts FROM {$table}
				WHERE ((status IN ('QUEUED','RETRY') AND run_after_gmt<=%s) OR (status='RUNNING' AND lease_expires_gmt<=%s))
				ORDER BY id ASC LIMIT 5",
				$now,
				$now
			),
			ARRAY_A
		);
		if ( ! is_array( $rows ) || empty( $rows ) ) {
			return false;
		}
		foreach ( $rows as $row ) {
			$token = wp_generate_uuid4();
			$lease_seconds = max( 10, min( 90, (int) apply_filters( 'stockland_server_automation_job_lease_seconds', 45, $row ) ) );
			$expires = gmdate( 'Y-m-d H:i:s', time() + $lease_seconds );
			$due_query = $wpdb->prepare(
				"UPDATE {$table} SET status='RUNNING',attempts=attempts+1,lease_token=%s,lease_expires_gmt=%s,updated_at_gmt=%s
				WHERE id=%d AND (((status IN ('QUEUED','RETRY')) AND run_after_gmt<=%s) OR (status='RUNNING' AND lease_expires_gmt<=%s))",
				$token,
				$expires,
				$now,
				absint( $row['id'] ),
				$now,
				$now
			);
			if ( 1 !== (int) $wpdb->query( $due_query ) ) {
				continue;
			}
			$row['lease_token'] = $token;
			$row['attempts'] = absint( $row['attempts'] ) + 1;
			return $row;
		}
		return false;
	}

	/** Execute registered task handlers in bounded chunks. */
	private static function process_queue( $context ) {
		$handlers = self::task_handlers();
		$profile_batch = class_exists( 'Stockland_Capacity' ) ? (int) Stockland_Capacity::value( 'max_jobs_per_tick' ) : self::DEFAULT_JOB_BATCH;
		$max_jobs = max( 1, min( 500, (int) apply_filters( 'stockland_server_automation_max_jobs_per_tick', $profile_batch, $context ) ) );
		$deadline = (float) ( $context['deadline_monotonic'] ?? ( microtime( true ) + 4 ) );
		$processed = 0;
		$completed = 0;
		$retried = 0;
		$dead = 0;
		$yield_reason = '';
		while ( $processed < $max_jobs && microtime( true ) < $deadline ) {
			$memory = self::memory_snapshot();
			if ( self::memory_headroom_bytes( $memory ) < 4 * 1024 * 1024 ) {
				$yield_reason = 'MEMORY_HEADROOM';
				break;
			}
			$job = self::claim_job();
			if ( ! is_array( $job ) ) {
				break;
			}
			++$processed;
			$handler = $handlers[ $job['task_type'] ] ?? null;
			if ( ! is_callable( $handler ) ) {
				self::finish_job( $job, false, null, 'TASK_HANDLER_NOT_REGISTERED' );
				++$dead;
				continue;
			}
			$payload = json_decode( (string) $job['payload_json'], true );
			if ( ! is_array( $payload ) ) {
				self::finish_job( $job, false, null, 'TASK_PAYLOAD_INVALID' );
				++$dead;
				continue;
			}
			try {
				$result = call_user_func( $handler, $payload, array(
					'job_id' => (string) $job['job_id'],
					'attempt' => (int) $job['attempts'],
					'trigger' => (string) ( $context['trigger'] ?? 'INTERNAL' ),
				) );
				if ( is_wp_error( $result ) ) {
					$failed = self::finish_job( $job, false, null, $result->get_error_code() );
					if ( 'DEAD' === $failed ) { ++$dead; } else { ++$retried; }
				} else {
					self::finish_job( $job, true, $result, '' );
					++$completed;
				}
			} catch ( Throwable $error ) {
				$failed = self::finish_job( $job, false, null, get_class( $error ) );
				if ( 'DEAD' === $failed ) { ++$dead; } else { ++$retried; }
				if ( class_exists( 'Stockland_Runtime_Diagnostics' ) ) {
					Stockland_Runtime_Diagnostics::log_error( 'Automation task failed: ' . sanitize_key( get_class( $error ) ) );
				}
			}
		}
		if ( $processed >= $max_jobs && microtime( true ) < $deadline ) {
			$yield_reason = 'JOB_BATCH_LIMIT';
		} elseif ( microtime( true ) >= $deadline ) {
			$yield_reason = 'TIME_BUDGET';
		}
		return array(
			'processed' => $processed,
			'completed' => $completed,
			'retried' => $retried,
			'dead' => $dead,
			'yield_reason' => $yield_reason,
		);
	}

	/** Finish a claimed job, retrying failures with exponential backoff. */
	private static function finish_job( $job, $success, $result = null, $error = '' ) {
		global $wpdb;
		$table = self::queue_table();
		$now = time();
		$attempt = absint( $job['attempts'] ?? 1 );
		$max_attempts = absint( $job['max_attempts'] ?? self::DEFAULT_JOB_ATTEMPTS );
		$status = $success ? 'COMPLETE' : ( $attempt >= $max_attempts ? 'DEAD' : 'RETRY' );
		$retry_delay = min( 3600, 15 * ( 2 ** min( 8, max( 0, $attempt - 1 ) ) ) );
		$result_json = null;
		if ( $success ) {
			$result_json = wp_json_encode( $result );
			if ( ! is_string( $result_json ) || strlen( $result_json ) > 16384 ) {
				$result_json = wp_json_encode( array( 'stored' => false, 'notice' => 'Task result was larger than the 16 KB audit summary limit.' ) );
			}
		}
		$update = array(
			'status' => $status,
			'lease_token' => '',
			'lease_expires_gmt' => null,
			'result_json' => $result_json,
			'last_error' => $success ? null : sanitize_text_field( substr( (string) $error, 0, 500 ) ),
			'run_after_gmt' => gmdate( 'Y-m-d H:i:s', $now + ( 'RETRY' === $status ? $retry_delay : 0 ) ),
			'updated_at_gmt' => gmdate( 'Y-m-d H:i:s', $now ),
			'completed_at_gmt' => 'COMPLETE' === $status || 'DEAD' === $status ? gmdate( 'Y-m-d H:i:s', $now ) : null,
		);
		$wpdb->update( $table, $update, array( 'job_id' => $job['job_id'], 'lease_token' => $job['lease_token'], 'status' => 'RUNNING' ) );
		return $status;
	}

	/** Record bounded, post-commit event metadata and trigger registered handlers. */
	public static function record_event( $event, $context = array() ) {
		$allowed = array( 'daily_pos_staged', 'daily_pos_released', 'product_master_staged', 'product_master_imported' );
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
		if ( ! is_array( $events ) ) { $events = array(); }
		array_unshift( $events, $entry );
		$events = array_slice( $events, 0, self::MAX_EVENTS );
		try {
			update_option( self::EVENTS_OPTION, $events, false );
		} catch ( Throwable $error ) {
			return false;
		}

		$task_type = 'event_' . $event;
		$queued = self::enqueue_task( $task_type, $entry, $entry['event_id'] );
		if ( is_wp_error( $queued ) && class_exists( 'Stockland_Runtime_Diagnostics' ) ) {
			Stockland_Runtime_Diagnostics::log_error( 'Post-commit automation event could not be queued: ' . $queued->get_error_code() );
		}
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

	/** Keep bounded event observability metadata only; durable work is in the jobs table. */
	private static function compact_event_history() {
		$events = get_option( self::EVENTS_OPTION, array() );
		if ( ! is_array( $events ) ) { $events = array(); }
		if ( count( $events ) > self::MAX_EVENTS ) {
			$events = array_slice( $events, 0, self::MAX_EVENTS );
			update_option( self::EVENTS_OPTION, $events, false );
		}
	}

	/** Route registration includes read-only status and a signed server trigger. */
	public static function register_routes() {
		register_rest_route( 'stockland/v16', '/system/server-automation', array(
			'methods' => WP_REST_Server::READABLE,
			'callback' => array( __CLASS__, 'read_status' ),
			'permission_callback' => array( __CLASS__, 'can_read_status' ),
		) );
		register_rest_route( 'stockland/v16', '/system/server-automation/trigger', array(
			'methods' => WP_REST_Server::CREATABLE,
			'callback' => array( __CLASS__, 'signed_trigger' ),
			'permission_callback' => array( __CLASS__, 'verify_signed_trigger' ),
		) );
	}

	public static function can_read_status() {
		return current_user_can( 'manage_options' ) || current_user_can( 'stockland_manage_settings' );
	}

	private static function trigger_secret() {
		$value = defined( 'STOCKLAND_AUTOMATION_TRIGGER_SECRET' ) ? (string) STOCKLAND_AUTOMATION_TRIGGER_SECRET : getenv( 'STOCKLAND_AUTOMATION_TRIGGER_SECRET' );
		return is_string( $value ) ? trim( $value ) : '';
	}

	/** Verify HMAC timestamp/nonce/body; nonce is persisted to prevent replay. */
	public static function verify_signed_trigger( $request ) {
		global $wpdb;
		$secret = self::trigger_secret();
		if ( strlen( $secret ) < 32 ) {
			return new WP_Error( 'stockland_automation_trigger_unconfigured', 'The Owner has not configured the signed automation trigger secret.', array( 'status' => 503 ) );
		}
		$timestamp = (string) $request->get_header( 'x-stockland-timestamp' );
		$nonce = sanitize_text_field( (string) $request->get_header( 'x-stockland-nonce' ) );
		$signature = strtolower( (string) $request->get_header( 'x-stockland-signature' ) );
		if ( ! ctype_digit( $timestamp ) || abs( time() - (int) $timestamp ) > 300 || ! preg_match( '/^[A-Za-z0-9_-]{16,96}$/', $nonce ) ) {
			return new WP_Error( 'stockland_automation_trigger_timestamp', 'The signed automation trigger timestamp or nonce is invalid.', array( 'status' => 401 ) );
		}
		$body = (string) $request->get_body();
		$expected = hash_hmac( 'sha256', $timestamp . "\n" . $nonce . "\n" . $body, $secret );
		if ( ! hash_equals( $expected, $signature ) ) {
			return new WP_Error( 'stockland_automation_trigger_signature', 'The signed automation trigger signature is invalid.', array( 'status' => 401 ) );
		}
		$schema = self::ensure_queue_schema();
		if ( is_wp_error( $schema ) ) { return $schema; }
		$table = self::nonce_table();
		$now = gmdate( 'Y-m-d H:i:s' );
		$expiry = gmdate( 'Y-m-d H:i:s', time() + 600 );
		$nonce_hash = hash( 'sha256', $nonce );
		$inserted = $wpdb->insert( $table, array( 'nonce_hash' => $nonce_hash, 'created_at_gmt' => $now, 'expires_at_gmt' => $expiry ), array( '%s', '%s', '%s' ) );
		if ( false === $inserted ) {
			return new WP_Error( 'stockland_automation_trigger_replayed', 'This signed trigger nonce has already been used.', array( 'status' => 409 ) );
		}
		$wpdb->query( $wpdb->prepare( "DELETE FROM {$table} WHERE expires_at_gmt<%s", $now ) );
		return true;
	}

	public static function signed_trigger() {
		return rest_ensure_response( self::run_tick( 'SIGNED_EXTERNAL_TRIGGER', true ) );
	}

	/** Current user settings endpoint is independent from the provider and worker endpoints. */
	public static function read_status() {
		global $wpdb;
		$state = get_option( self::STATE_OPTION, array() );
		$events = get_option( self::EVENTS_OPTION, array() );
		$queue = array();
		$schema = self::ensure_queue_schema();
		if ( ! is_wp_error( $schema ) ) {
			$rows = $wpdb->get_results( 'SELECT status,COUNT(*) AS total FROM ' . self::queue_table() . ' GROUP BY status', ARRAY_A );
			if ( is_array( $rows ) ) {
				foreach ( $rows as $row ) { $queue[ sanitize_key( $row['status'] ) ] = (int) $row['total']; }
			}
		}
		return rest_ensure_response( array(
			'status' => is_array( $state ) ? $state : array(),
			'events' => is_array( $events ) ? array_slice( $events, 0, 10 ) : array(),
			'queue' => $queue,
			'scheduler' => array(
				'mode' => 'SUPERVISED_SAME_HOST_PHP_CLI_WORKER_WITH_WP_CRON_AND_REQUEST_FALLBACK',
				'tick_interval_seconds' => self::tick_interval(),
				'capacity_profile' => class_exists( 'Stockland_Capacity' ) ? Stockland_Capacity::profile_key() : 'full',
				'supervised_cli_worker_supported' => true,
				'worker_command' => 'php wp-content/plugins/stockland-erp-app/includes/cli/stockland-worker.php --daemon',
				'worker_last_seen_epoch' => absint( $state['last_tick_epoch'] ?? 0 ),
				'supervised_worker_active' => ( 'supervised_php_cli_worker' === ( $state['trigger'] ?? '' ) ) && ( time() - absint( $state['last_tick_epoch'] ?? 0 ) <= 90 ),
				'runs_in_real_wordpress_request' => true,
				'wp_cron_configured' => function_exists( 'wp_next_scheduled' ) ? (bool) wp_next_scheduled( self::CRON_HOOK ) : false,
				'autonomous_without_any_request_or_trigger' => ( 'SUPERVISED_PHP_CLI_WORKER' === ( $state['trigger'] ?? '' ) ) && ( time() - absint( $state['last_tick_epoch'] ?? 0 ) <= 90 ),
				'external_scheduler_required_for_quiet_site' => ! ( ( 'SUPERVISED_PHP_CLI_WORKER' === ( $state['trigger'] ?? '' ) ) && ( time() - absint( $state['last_tick_epoch'] ?? 0 ) <= 90 ) ),
				'signed_external_trigger_available' => true,
				'wp_cli_command' => 'wp stockland-automation-run',
				'browser_timer_used' => false,
				'same_host_database_required' => true,
				'separate_database_or_server_required' => false,
			),
		) );
	}
}

Stockland_Server_Automation::boot();

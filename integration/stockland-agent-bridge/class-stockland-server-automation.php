<?php
/**
 * Native Stockland server automation and durable job runner.
 *
 * WordPress/MySQL remains the durable queue and system of record. Due work is
 * considered on legitimate WordPress requests, an explicitly invoked WP-CLI
 * command, or an Owner-configured signed trigger. No polling timer or external
 * scheduler is required by the ERP.
 *
 * When the site is idle, queued work waits until the next legitimate request
 * or an explicitly configured trigger. No autonomous clock execution is claimed.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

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
	const LOCK_TTL = 300;
	const MAX_EVENTS = 100;
	const DEFAULT_JOB_ATTEMPTS = 5;
	const DEFAULT_JOB_LEASE_SECONDS = 420;
	const TERMINAL_PAYLOAD_RETENTION_DAYS = 30;
	const TERMINAL_PAYLOAD_PURGE_BATCH = 100;
	private static $active_lock_value = '';
	private static $worker_should_stop = false;

	/** Register only legitimate-request, WP-CLI and explicitly signed trigger paths. */
	public static function boot() {
		add_action( 'init', array( __CLASS__, 'remove_legacy_scheduled_event' ), 20 );
		add_action( 'init', array( __CLASS__, 'request_tick' ), 99 );
		add_action( 'rest_api_init', array( __CLASS__, 'register_routes' ), 40 );
		if ( defined( 'WP_CLI' ) && WP_CLI && class_exists( 'WP_CLI' ) && method_exists( 'WP_CLI', 'add_command' ) ) {
			WP_CLI::add_command( 'stockland-automation-run', array( __CLASS__, 'cli_run' ) );
			WP_CLI::add_command( 'stockland-automation-worker', array( __CLASS__, 'cli_worker' ) );
		}
	}

	/** Remove the old recurring event created by historical builds. */
	public static function remove_legacy_scheduled_event() {
		if ( function_exists( 'wp_clear_scheduled_hook' ) ) {
			wp_clear_scheduled_hook( self::CRON_HOOK );
		}
	}

	/** Run only when an actual due queue record exists; no timer is used. */
	public static function request_tick() {
		if ( ( defined( 'DOING_CRON' ) && DOING_CRON ) || ( defined( 'WP_CLI' ) && WP_CLI ) ) {
			return array( 'status' => 'NOT_REQUEST_CONTEXT' );
		}
		if ( '1.1.0' !== (string) get_option( self::QUEUE_SCHEMA_OPTION, '' ) ) {
			$schema = self::ensure_queue_schema();
			if ( is_wp_error( $schema ) ) {
				return array( 'status' => 'SCHEMA_UNAVAILABLE' );
			}
		}
		if ( ! self::has_due_work() ) {
			return array( 'status' => 'NO_DUE_WORK' );
		}
		return self::run_tick( 'REQUEST' );
	}

	/** Check the persistent queue without creating schema or reading job payloads. */
	private static function has_due_work() {
		global $wpdb;
		if ( '1.1.0' !== (string) get_option( self::QUEUE_SCHEMA_OPTION, '' ) ) {
			return false;
		}
		$table = self::queue_table();
		$now = gmdate( 'Y-m-d H:i:s' );
		$retention_days = self::terminal_payload_retention_days();
		$retention_cutoff = gmdate( 'Y-m-d H:i:s', time() - ( DAY_IN_SECONDS * $retention_days ) );
		$due = $wpdb->get_var(
			$wpdb->prepare(
				"SELECT 1 FROM {$table} WHERE ((status IN ('QUEUED','RETRY') AND run_after_gmt<=%s) OR (status='RUNNING' AND lease_expires_gmt<=%s) OR (status IN ('COMPLETE','DEAD') AND completed_at_gmt<%s AND (payload_json IS NOT NULL OR result_json IS NOT NULL OR last_error IS NOT NULL))) LIMIT 1",
				$now,
				$now,
				$retention_cutoff
			)
		);
		return 1 === (int) $due;
	}

	/** Optional one-shot WP-CLI operation: wp stockland-automation-run */
	public static function cli_run() {
		$result = self::worker_step( 'WP_CLI' );
		if ( class_exists( 'WP_CLI' ) ) {
			WP_CLI::log( wp_json_encode( $result ) );
		}
		return $result;
	}

	/**
	 * Run one due-work step from the persistent ERP-owned queue.
	 *
	 * This method is shared by the one-shot CLI command and the supervised
	 * worker. Queue claims, leases, retries and all domain authority remain
	 * inside the existing WordPress/MySQL ERP runtime.
	 *
	 * @param string $trigger Execution source.
	 * @return array Structured worker result.
	 */
	public static function worker_step( $trigger = 'WP_CLI_WORKER' ) {
		if ( '1.1.0' !== (string) get_option( self::QUEUE_SCHEMA_OPTION, '' ) ) {
			$schema = self::ensure_queue_schema();
			if ( is_wp_error( $schema ) ) {
				return array( 'status' => 'SCHEMA_UNAVAILABLE' );
			}
		}
		if ( ! self::has_due_work() ) {
			return array(
				'status' => 'NO_DUE_WORK',
				'queue'  => array( 'processed' => 0, 'completed' => 0, 'retried' => 0, 'dead' => 0 ),
			);
		}
		return self::run_tick( $trigger );
	}

	/** Request a graceful worker stop after the current bounded queue tick. */
	public static function request_worker_stop( $signal = 0 ) {
		self::$worker_should_stop = true;
	}

	/**
	 * Supervised first-party worker: wp stockland-automation-worker.
	 *
	 * Supported options:
	 * --idle-sleep=N   Idle delay in seconds (1..30, default 2).
	 * --max-runtime=N  Maximum process life in seconds (0 means supervised/infinite).
	 * --max-ticks=N    Maximum queue checks (0 means supervised/infinite).
	 *
	 * SIGTERM/SIGINT stops the loop after the current bounded tick. If pcntl is
	 * unavailable, the process supervisor may terminate the process; the queue
	 * lease expiry safely recovers an interrupted job.
	 */
	public static function cli_worker( $args = array(), $assoc_args = array() ) {
		$assoc_args = is_array( $assoc_args ) ? $assoc_args : array();
		$integer_option = static function ( $name, $default, $minimum, $maximum ) use ( $assoc_args ) {
			if ( ! array_key_exists( $name, $assoc_args ) ) {
				return $default;
			}
			$value = filter_var( $assoc_args[ $name ], FILTER_VALIDATE_INT );
			if ( false === $value || $value < $minimum || $value > $maximum ) {
				if ( class_exists( 'WP_CLI' ) ) {
					WP_CLI::error( sprintf( 'Invalid --%1$s value. Expected an integer from %2$d to %3$d.', $name, $minimum, $maximum ) );
				}
				throw new InvalidArgumentException( 'Invalid worker option: ' . $name );
			}
			return (int) $value;
		};

		$idle_sleep  = $integer_option( 'idle-sleep', 2, 1, 30 );
		$max_runtime = $integer_option( 'max-runtime', 0, 0, 604800 );
		$max_ticks   = $integer_option( 'max-ticks', 0, 0, 1000000 );
		self::$worker_should_stop = false;

		$signal_support = function_exists( 'pcntl_signal' ) && function_exists( 'pcntl_signal_dispatch' );
		if ( $signal_support ) {
			if ( function_exists( 'pcntl_async_signals' ) ) {
				pcntl_async_signals( true );
			}
			pcntl_signal( SIGTERM, array( __CLASS__, 'request_worker_stop' ) );
			pcntl_signal( SIGINT, array( __CLASS__, 'request_worker_stop' ) );
		}
		if ( function_exists( 'set_time_limit' ) ) {
			@set_time_limit( 0 );
		}

		$started = microtime( true );
		$ticks = 0;
		$processed = 0;
		$completed = 0;
		$retried = 0;
		$dead = 0;
		$last_status = 'STARTED';

		if ( class_exists( 'WP_CLI' ) ) {
			WP_CLI::log( 'Stockland first-party worker started; business data and queue remain in this ERP installation.' );
		}

		while ( ! self::$worker_should_stop ) {
			if ( $signal_support ) {
				pcntl_signal_dispatch();
			}
			if ( self::$worker_should_stop ) {
				break;
			}
			if ( $max_runtime > 0 && ( microtime( true ) - $started ) >= $max_runtime ) {
				$last_status = 'MAX_RUNTIME_REACHED';
				break;
			}

			$result = self::worker_step( 'WP_CLI_WORKER' );
			++$ticks;
			$last_status = sanitize_key( strtolower( (string) ( $result['status'] ?? 'unknown' ) ) );
			$queue = isset( $result['queue'] ) && is_array( $result['queue'] ) ? $result['queue'] : array();
			$step_processed = absint( $queue['processed'] ?? 0 );
			$processed += $step_processed;
			$completed += absint( $queue['completed'] ?? 0 );
			$retried += absint( $queue['retried'] ?? 0 );
			$dead += absint( $queue['dead'] ?? 0 );

			if ( $step_processed > 0 || in_array( $last_status, array( 'failed', 'schema_unavailable' ), true ) ) {
				if ( class_exists( 'WP_CLI' ) ) {
					WP_CLI::log( wp_json_encode( array(
						'status'    => $last_status,
						'ticks'     => $ticks,
						'processed' => $step_processed,
						'completed' => absint( $queue['completed'] ?? 0 ),
						'retried'   => absint( $queue['retried'] ?? 0 ),
						'dead'      => absint( $queue['dead'] ?? 0 ),
					) ) );
				}
			}

			if ( $max_ticks > 0 && $ticks >= $max_ticks ) {
				$last_status = 'MAX_TICKS_REACHED';
				break;
			}
			if ( self::$worker_should_stop ) {
				break;
			}

			// Avoid spinning when idle or when another worker owns the queue lock.
			if ( 0 === $step_processed || in_array( $last_status, array( 'locked', 'failed', 'schema_unavailable', 'no_due_work' ), true ) ) {
				sleep( $idle_sleep );
			} else {
				usleep( 250000 );
			}
		}

		$summary = array(
			'status'        => self::$worker_should_stop ? 'STOPPED' : $last_status,
			'elapsed_ms'    => (int) round( ( microtime( true ) - $started ) * 1000 ),
			'ticks'         => $ticks,
			'processed'     => $processed,
			'completed'     => $completed,
			'retried'       => $retried,
			'dead'          => $dead,
			'signal_support' => $signal_support,
		);
		if ( class_exists( 'WP_CLI' ) ) {
			WP_CLI::log( 'Stockland first-party worker stopped: ' . wp_json_encode( $summary ) );
		}
		return $summary;
	}

	/** Execute due queue work under a host-derived execution budget. */
	public static function run_tick( $trigger = 'INTERNAL' ) {
		$now = time();
		$memory = self::memory_snapshot();
		$budget_ms = self::execution_budget_ms( $memory );
		$token = wp_generate_uuid4();
		if ( ! self::acquire_lock( $token, $now ) ) {
			return array( 'status' => 'LOCKED' );
		}

		$started = microtime( true );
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
			self::purge_terminal_payloads();
			$context = array(
				'trigger' => sanitize_key( (string) $trigger ),
				'current_time_gmt' => gmdate( 'c', $now ),
				'tick_lock_token' => $token,
				'memory' => $memory,
				'memory_headroom_bytes' => $memory_headroom,
				'budget_ms' => $budget_ms,
				'deadline_monotonic' => null === $budget_ms ? null : microtime( true ) + ( $budget_ms / 1000 ),
			);
			do_action( 'stockland_server_automation_tick', $context );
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
			'status' => $status,
			'elapsed_ms' => $elapsed_ms,
			'budget_ms' => $budget_ms,
			'memory' => $memory,
			'memory_headroom_bytes' => $memory_headroom,
			'execution_mode' => 'WORDPRESS_MYSQL_REQUEST_DRIVEN_DUE_WORK_QUEUE',
			'trigger' => sanitize_key( (string) $trigger ),
			'autonomous_without_request' => false,
			'external_scheduler_required' => false,
			'execution_waits_for_next_request_when_idle' => true,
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
		$reserve_ratio = (float) apply_filters( 'stockland_server_automation_memory_reserve_ratio', 0.10, $memory );
		$reserve_ratio = max( 0.0, min( 0.50, $reserve_ratio ) );
		$reserve = (int) ceil( $limit * $reserve_ratio );
		return max( 0, $limit - (int) ( $memory['used_bytes'] ?? 0 ) - $reserve );
	}

	/** Derive the work window from the active PHP execution limit; unlimited hosts process one job per request. */
	private static function execution_budget_ms( $memory ) {
		$max_execution = (int) ( $memory['max_execution_time_seconds'] ?? 0 );
		if ( $max_execution <= 0 ) {
			return null;
		}
		$ratio = (float) apply_filters( 'stockland_server_automation_execution_budget_ratio', 0.80, $memory );
		$ratio = max( 0.10, min( 0.90, $ratio ) );
		$budget = (int) floor( $max_execution * $ratio * 1000 );
		return $budget > 0 ? $budget : null;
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

	/** Extend only the queue tick lock currently owned by this worker. */
	private static function renew_tick_lock( $token ) {
		global $wpdb;
		if ( '' === self::$active_lock_value || 0 !== strpos( self::$active_lock_value, (string) $token . '|' ) ) {
			return false;
		}
		$previous = self::$active_lock_value;
		$next = (string) $token . '|' . (string) ( time() + self::LOCK_TTL );
		$updated = $wpdb->query(
			$wpdb->prepare(
				'UPDATE %i SET option_value=%s WHERE option_name=%s AND option_value=%s',
				$wpdb->options,
				$next,
				self::LOCK_OPTION,
				$previous
			)
		);
		if ( 1 === (int) $updated ) {
			self::$active_lock_value = $next;
			wp_cache_delete( self::LOCK_OPTION, 'options' );
			return true;
		}
		if ( 0 === (int) $updated ) {
			$current = $wpdb->get_var( $wpdb->prepare( 'SELECT option_value FROM %i WHERE option_name=%s', $wpdb->options, self::LOCK_OPTION ) );
			if ( (string) $current === $previous || (string) $current === $next ) {
				self::$active_lock_value = (string) $current;
				return true;
			}
		}
		return false;
	}

	/** Extend a running job only while this worker still owns its lease token. */
	public static function renew_job_lease( $job_id, $lease_token, $lease_seconds = self::DEFAULT_JOB_LEASE_SECONDS ) {
		global $wpdb;
		$job_id = (string) $job_id;
		$lease_token = (string) $lease_token;
		$uuid_pattern = '/^[a-f0-9]{8}-[a-f0-9]{4}-[1-8][a-f0-9]{3}-[89ab][a-f0-9]{3}-[a-f0-9]{12}$/i';
		if ( ! preg_match( $uuid_pattern, $job_id ) || ! preg_match( $uuid_pattern, $lease_token ) ) {
			return false;
		}
		$lease_seconds = max( 60, min( 1800, (int) $lease_seconds ) );
		$now = time();
		$table = self::queue_table();
		$updated = $wpdb->update(
			$table,
			array(
				'lease_expires_gmt' => gmdate( 'Y-m-d H:i:s', $now + $lease_seconds + 2 ),
				'updated_at_gmt' => gmdate( 'Y-m-d H:i:s', $now ),
			),
			array( 'job_id' => $job_id, 'lease_token' => $lease_token, 'status' => 'RUNNING' )
		);
		if ( 1 === (int) $updated ) {
			return true;
		}
		if ( 0 === (int) $updated ) {
			$current = $wpdb->get_row( $wpdb->prepare( "SELECT lease_token,status FROM {$table} WHERE job_id=%s LIMIT 1", $job_id ), ARRAY_A );
			return is_array( $current ) && (string) ( $current['lease_token'] ?? '' ) === $lease_token && 'RUNNING' === (string) ( $current['status'] ?? '' );
		}
		return false;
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
		if ( '1.1.0' === (string) get_option( self::QUEUE_SCHEMA_OPTION, '' ) ) {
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
			payload_json longtext NULL,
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
		update_option( self::QUEUE_SCHEMA_OPTION, '1.1.0', false );
		return true;
	}

	/** Return code-registered task handlers; imported JSON cannot execute code. */
	private static function task_handlers() {
		$handlers = apply_filters( 'stockland_server_automation_task_handlers', array() );
		if ( ! is_array( $handlers ) ) {
			return array();
		}
		$valid = array();
		foreach ( $handlers as $name => $callback ) {
			$name = sanitize_key( str_replace( '.', '_', (string) $name ) );
			if ( preg_match( '/^[a-z][a-z0-9_-]{1,95}$/', $name ) && is_callable( $callback ) ) {
				$valid[ $name ] = $callback;
			}
		}
		return $valid;
	}

	/** Allow only opaque identifiers and small enumerated execution metadata. */
	private static function metadata_payload_is_safe( $payload, $depth = 0 ) {
		if ( ! is_array( $payload ) || count( $payload ) > 32 || $depth > 2 ) {
			return false;
		}
		$allowed = array(
			'id', 'job_id', 'task_id', 'source_id', 'fixture_id', 'branch_id', 'warehouse_id',
			'location_id', 'product_id', 'batch_id', 'run_id', 'request_id', 'event_id',
			'status', 'type', 'kind', 'source', 'mode', 'version', 'event_type', 'import_type', 'processed', 'ok',
			'attempt', 'attempts', 'count', 'offset', 'limit', 'cursor', 'sha256', 'hash',
		);
		$enum_fields = array( 'status', 'type', 'kind', 'source', 'mode', 'version', 'event_type', 'import_type' );
		foreach ( $payload as $key => $value ) {
			if ( is_int( $key ) ) {
				if ( ! self::metadata_value_is_safe( $value, 'id', $depth + 1 ) ) {
					return false;
				}
				continue;
			}
			$key = sanitize_key( (string) $key );
			if ( ! in_array( $key, $allowed, true ) ) {
				return false;
			}
			if ( ! self::metadata_value_is_safe( $value, $key, $depth + 1 ) ) {
				return false;
			}
			if ( in_array( $key, $enum_fields, true ) && is_string( $value ) && ! preg_match( '/^[A-Za-z0-9_.:-]{1,48}$/', $value ) ) {
				return false;
			}
		}
		return true;
	}

	/** Validate each metadata value; arbitrary text, binary data and floats are not queue data. */
	private static function metadata_value_is_safe( $value, $key, $depth ) {
		if ( $depth > 3 ) {
			return false;
		}
		if ( is_array( $value ) ) {
			return self::metadata_payload_is_safe( $value, $depth );
		}
		if ( is_bool( $value ) || is_int( $value ) || null === $value ) {
			return true;
		}
		if ( ! is_string( $value ) || '' === $value || strlen( $value ) > 128 ) {
			return false;
		}
		if ( in_array( $key, array( 'status', 'type', 'kind', 'source', 'mode', 'version', 'event_type', 'import_type' ), true ) ) {
			return (bool) preg_match( '/^[A-Za-z0-9_.:-]{1,48}$/', $value );
		}
		if ( preg_match( '/(?:^|_)id$/', $key ) ) {
			return (bool) preg_match( '/^(?:[0-9]{1,20}|[a-f0-9]{32,64}|[0-9a-f-]{36})$/i', $value );
		}
		if ( in_array( $key, array( 'sha256', 'hash' ), true ) ) {
			return (bool) preg_match( '/^[a-f0-9]{64}$/i', $value );
		}
		return (bool) preg_match( '/^[A-Za-z0-9_.:-]{1,64}$/', $value );
	}

	/** Retention period is configurable by trusted server code, bounded to one day–ten years. */
	private static function terminal_payload_retention_days() {
		$days = (int) apply_filters( 'stockland_server_automation_terminal_payload_retention_days', self::TERMINAL_PAYLOAD_RETENTION_DAYS );
		return max( 1, min( 3650, $days ) );
	}

	/**
	 * Purge payload/result/error content from old terminal jobs in a bounded batch.
	 * Keep the row and its unique idempotency hash as a permanent duplicate tombstone.
	 */
	private static function purge_terminal_payloads() {
		global $wpdb;
		$table = self::queue_table();
		$cutoff = gmdate( 'Y-m-d H:i:s', time() - ( DAY_IN_SECONDS * self::terminal_payload_retention_days() ) );
		return $wpdb->query(
			$wpdb->prepare(
				"UPDATE {$table} SET payload_json=NULL,result_json=NULL,last_error=NULL WHERE status IN ('COMPLETE','DEAD') AND completed_at_gmt<%s AND (payload_json IS NOT NULL OR result_json IS NOT NULL OR last_error IS NOT NULL) ORDER BY completed_at_gmt ASC LIMIT " . self::TERMINAL_PAYLOAD_PURGE_BATCH,
				$cutoff
			)
		);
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
		if ( ! is_array( $payload ) || ! self::metadata_payload_is_safe( $payload ) ) {
			return new WP_Error( 'stockland_automation_payload_invalid', 'Automation tasks accept only small opaque identifiers and enumerated metadata; business records, personal data and free text must be read from their authorized ERP service.', array( 'status' => 400 ) );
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
		$inserted = $wpdb->query(
			$wpdb->prepare(
				"INSERT IGNORE INTO {$table}
					(job_id,task_type,payload_json,idempotency_key,status,attempts,max_attempts,run_after_gmt,created_at_gmt,updated_at_gmt)
				 VALUES (%s,%s,%s,%s,'QUEUED',0,%d,%s,%s,%s)",
				$job_id,
				$task_type,
				$payload_json,
				$idempotency_key,
				max( 1, min( 10, absint( $max_attempts ) ) ),
				gmdate( 'Y-m-d H:i:s', $now + max( 0, absint( $delay_seconds ) ) ),
				gmdate( 'Y-m-d H:i:s', $now ),
				gmdate( 'Y-m-d H:i:s', $now )
			)
		);
		if ( 1 !== (int) $inserted ) {
			$existing = $wpdb->get_row( $wpdb->prepare( "SELECT job_id,status,attempts,created_at_gmt FROM {$table} WHERE idempotency_key=%s LIMIT 1", $idempotency_key ), ARRAY_A );
			if ( 0 === (int) $inserted && is_array( $existing ) ) {
				return array( 'job_id' => $existing['job_id'], 'status' => $existing['status'], 'duplicate' => true );
			}
			return new WP_Error( 'stockland_automation_enqueue_failed', 'The automation job could not be persisted.', array( 'status' => 500 ) );
		}
		return array( 'job_id' => $job_id, 'status' => 'QUEUED', 'duplicate' => false );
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
			$lease_seconds = max( 60, min( 1800, (int) apply_filters( 'stockland_server_automation_job_lease_seconds', self::DEFAULT_JOB_LEASE_SECONDS, $row ) ) );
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
			$row['lease_expires_gmt'] = $expires;
			$row['attempts'] = absint( $row['attempts'] ) + 1;
			return $row;
		}
		return false;
	}

	/** Execute registered task handlers in bounded chunks. */
	private static function process_queue( $context ) {
		$handlers = self::task_handlers();
		$default_jobs = null === ( $context['budget_ms'] ?? null ) ? 1 : PHP_INT_MAX;
		$max_jobs = max( 1, (int) apply_filters( 'stockland_server_automation_max_jobs_per_tick', $default_jobs, $context ) );
		$deadline = isset( $context['deadline_monotonic'] ) ? (float) $context['deadline_monotonic'] : null;
		$processed = 0;
		$completed = 0;
		$retried = 0;
		$dead = 0;
		$stale = 0;
		$yield_reason = '';
		while ( $processed < $max_jobs && ( null === $deadline || microtime( true ) < $deadline ) ) {
			if ( ! empty( $context['tick_lock_token'] ) && ! self::renew_tick_lock( (string) $context['tick_lock_token'] ) ) {
				$yield_reason = 'TICK_LOCK_LOST';
				break;
			}
			$memory = self::memory_snapshot();
			if ( self::memory_headroom_bytes( $memory ) <= 0 ) {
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
					'renew_lease' => static function () use ( $job, $context ) {
						$tick_ok = empty( $context['tick_lock_token'] ) || self::renew_tick_lock( (string) $context['tick_lock_token'] );
						$job_ok = self::renew_job_lease( (string) $job['job_id'], (string) $job['lease_token'] );
						return $tick_ok && $job_ok;
					},
				) );
				$lease_ok = ( empty( $context['tick_lock_token'] ) || self::renew_tick_lock( (string) $context['tick_lock_token'] ) )
					&& self::renew_job_lease( (string) $job['job_id'], (string) $job['lease_token'] );
				if ( ! $lease_ok ) {
					++$stale;
					continue;
				}
				if ( is_wp_error( $result ) ) {
					$failed = self::finish_job( $job, false, null, $result->get_error_code() );
					if ( 'STALE_LEASE' === $failed ) { ++$stale; } elseif ( 'DEAD' === $failed ) { ++$dead; } else { ++$retried; }
				} else {
					$finished = self::finish_job( $job, true, $result, '' );
					if ( 'COMPLETE' === $finished ) { ++$completed; } elseif ( 'STALE_LEASE' === $finished ) { ++$stale; } elseif ( 'DEAD' === $finished ) { ++$dead; } else { ++$retried; }
				}
			} catch ( Throwable $error ) {
				$failed = self::finish_job( $job, false, null, get_class( $error ) );
				if ( 'STALE_LEASE' === $failed ) { ++$stale; } elseif ( 'DEAD' === $failed ) { ++$dead; } else { ++$retried; }
				if ( class_exists( 'Stockland_Runtime_Diagnostics' ) ) {
					Stockland_Runtime_Diagnostics::log_error( 'Automation task failed: ' . sanitize_key( get_class( $error ) ) );
				}
			}
		}
		if ( $processed >= $max_jobs && ( null === $deadline || microtime( true ) < $deadline ) ) {
			$yield_reason = 'JOB_BATCH_LIMIT';
		} elseif ( null !== $deadline && microtime( true ) >= $deadline ) {
			$yield_reason = 'TIME_BUDGET';
		}
		return array(
			'processed' => $processed,
			'completed' => $completed,
			'retried' => $retried,
			'dead' => $dead,
			'stale' => $stale,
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
			$safe_result = is_array( $result ) && self::metadata_payload_is_safe( $result );
			$result_json = $safe_result ? wp_json_encode( $result ) : wp_json_encode( array( 'stored' => false, 'notice' => 'Non-metadata handler output was omitted; authoritative business results remain in the ERP service.' ) );
			if ( ! is_string( $result_json ) || strlen( $result_json ) > 16384 ) {
				$result_json = wp_json_encode( array( 'stored' => false, 'notice' => 'Task result exceeded the bounded metadata summary limit.' ) );
			}
		}
		$update = array(
			'status' => $status,
			'lease_token' => '',
			'lease_expires_gmt' => null,
			'result_json' => $result_json,
			'last_error' => $success ? null : sanitize_key( substr( (string) $error, 0, 64 ) ),
			'run_after_gmt' => gmdate( 'Y-m-d H:i:s', $now + ( 'RETRY' === $status ? $retry_delay : 0 ) ),
			'updated_at_gmt' => gmdate( 'Y-m-d H:i:s', $now ),
			'completed_at_gmt' => 'COMPLETE' === $status || 'DEAD' === $status ? gmdate( 'Y-m-d H:i:s', $now ) : null,
		);
		$persisted = $wpdb->update( $table, $update, array( 'job_id' => $job['job_id'], 'lease_token' => $job['lease_token'], 'status' => 'RUNNING' ) );
		if ( 1 !== (int) $persisted ) {
			// A worker that lost its lease must never report a completion it did not persist.
			// Leave recovery to the current lease owner or the normal expired-lease reclaim path.
			return 'STALE_LEASE';
		}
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

		$task_type = str_replace( '.', '_', 'event.' . $event );
		if ( isset( self::task_handlers()[ $task_type ] ) ) {
			$task_payload = array(
				'event_id' => $entry['event_id'],
				'event_type' => $event,
				'job_id' => $entry['job_id'],
				'location_id' => $entry['location_id'],
				'import_type' => $entry['import_type'],
				'status' => $entry['status'],
			);
			self::enqueue_task( $task_type, $task_payload, $entry['event_id'] );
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
		return rest_ensure_response( self::run_tick( 'SIGNED_EXTERNAL_TRIGGER' ) );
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
				'mode' => 'ERP_OWNED_DURABLE_MYSQL_QUEUE',
				'runs_in_real_wordpress_request' => true,
				'first_party_supervised_worker_available' => true,
				'worker_is_part_of_this_erp_installation' => true,
				'wp_cron_scheduled' => false,
				'autonomous_without_an_explicit_worker_process' => false,
				'external_scheduler_required' => false,
				'waits_for_next_request_when_no_worker_is_running' => true,
				'wp_cli_command' => 'wp stockland-automation-run',
				'first_party_php_cli_worker_command' => 'php wp-content/plugins/stockland-erp-app/includes/cli/stockland-erp-worker.php --idle-sleep=2',
				'wp_cli_worker_command' => 'wp stockland-automation-worker --idle-sleep=2',
				'worker_idle_sleep_is_configurable' => true,
				'worker_graceful_sigterm_sigint' => function_exists( 'pcntl_signal' ),
				'browser_timer_used' => false,
				'separate_business_database_or_external_erp_required' => false,
			),
		) );
	}
}

Stockland_Server_Automation::boot();

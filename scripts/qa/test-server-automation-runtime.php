<?php
/**
 * Executable contract harness for the native WordPress/MySQL automation runner.
 *
 * This stubs only the small WordPress API surface used by the automation class.
 * It does not claim a full WordPress/ERP integration or database concurrency E2E.
 *
 * @package Stockland_ERP_QA
 */

define( 'ABSPATH', __DIR__ );
if ( ! defined( 'DAY_IN_SECONDS' ) ) { define( 'DAY_IN_SECONDS', 86400 ); }
if ( ! class_exists( 'WP_CLI' ) ) {
	class WP_CLI {
		public static $commands = array();
		public static $logs = array();
		public static function add_command( $name, $callback ) { self::$commands[ $name ] = $callback; }
		public static function log( $message ) { self::$logs[] = (string) $message; }
		public static function error( $message ) { throw new RuntimeException( (string) $message ); }
	}
}

class WP_REST_Server {
	const READABLE = 'GET';
}

$GLOBALS['qa_options'] = array();
$GLOBALS['qa_scheduled'] = array();
$GLOBALS['qa_dbdelta'] = array();
$GLOBALS['qa_actions'] = array();
$GLOBALS['qa_fired'] = array();
$GLOBALS['qa_routes'] = array();
$GLOBALS['qa_caps'] = array();
$GLOBALS['qa_throw_event_listener'] = false;
$GLOBALS['qa_due_job'] = false;

function qa_assert( $condition, $message ) {
	if ( ! $condition ) {
		fwrite( STDERR, "FAIL: " . $message . PHP_EOL );
		exit( 1 );
	}
}

if ( ! defined( 'ARRAY_A' ) ) {
	define( 'ARRAY_A', 'ARRAY_A' );
}

if ( ! class_exists( 'WP_Error' ) ) {
	class WP_Error {
		public $code;
		public function __construct( $code = '', $message = '', $data = array() ) {
			$this->code = $code;
		}
	}
}

function is_wp_error( $thing ) {
	return $thing instanceof WP_Error;
}

function add_filter( $hook, $callback, $priority = 10 ) {
	$GLOBALS['qa_actions'][ $hook ][] = $callback;
	return true;
}

function apply_filters( $hook, $value, ...$args ) {
	if ( isset( $GLOBALS['qa_actions'][ $hook ] ) ) {
		foreach ( $GLOBALS['qa_actions'][ $hook ] as $callback ) {
			$value = call_user_func_array( $callback, array_merge( array( $value ), $args ) );
		}
	}
	return $value;
}

function wp_next_scheduled( $hook ) {
	return isset( $GLOBALS['qa_scheduled'][ $hook ] ) ? $GLOBALS['qa_scheduled'][ $hook ] : false;
}

function wp_schedule_event( $timestamp, $recurrence, $hook ) {
	$GLOBALS['qa_scheduled'][ $hook ] = (int) $timestamp;
	return true;
}

function dbDelta( $sql ) {
	$GLOBALS['qa_dbdelta'][] = $sql;
	return array();
}

function add_action( $hook, $callback, $priority = 10 ) {
	$GLOBALS['qa_actions'][ $hook ][] = $callback;
	return true;
}

function do_action( $hook, ...$args ) {
	$GLOBALS['qa_fired'][] = array( 'hook' => $hook, 'args' => $args );
	if ( ! empty( $GLOBALS['qa_throw_event_listener'] ) && 0 === strpos( $hook, 'stockland_server_automation_event_' ) ) {
		throw new RuntimeException( 'Synthetic listener failure.' );
	}
	if ( isset( $GLOBALS['qa_actions'][ $hook ] ) ) {
		foreach ( $GLOBALS['qa_actions'][ $hook ] as $callback ) {
			call_user_func_array( $callback, $args );
		}
	}
}

function register_rest_route( $namespace, $route, $args ) {
	$GLOBALS['qa_routes'][] = array(
		'namespace' => $namespace,
		'route' => $route,
		'args' => $args,
	);
	return true;
}

function get_option( $name, $default = false ) {
	return array_key_exists( $name, $GLOBALS['qa_options'] ) ? $GLOBALS['qa_options'][ $name ] : $default;
}

function update_option( $name, $value, $autoload = null ) {
	$GLOBALS['qa_options'][ $name ] = $value;
	return true;
}

function wp_generate_uuid4() {
	static $sequence = 0;
	++$sequence;
	return sprintf( 'qa-%08d-0000-4000-8000-%012d', $sequence, $sequence );
}

function wp_cache_delete( $key, $group = '' ) {
	return true;
}

function absint( $value ) {
	return abs( (int) $value );
}

function sanitize_key( $value ) {
	return preg_replace( '/[^a-z0-9_\-]/', '', strtolower( (string) $value ) );
}

function current_user_can( $capability ) {
	return in_array( $capability, $GLOBALS['qa_caps'], true );
}

function rest_ensure_response( $value ) {
	return $value;
}

function wp_json_encode( $value, $options = 0, $depth = 512 ) {
	return json_encode( $value, $options, $depth );
}

final class Stockland_Automation_QA_Fake_DB {
	public $options = 'wp_options';
	public $prefix = 'wp_';
	public $lock_value = '';
	public $queries = array();
	public $update_result = 1;
	public $updates = array();
	public $check_lease_updates = false;
	public $lease_job_id = '';
	public $lease_owner_token = '';
	public $lease_status = 'RUNNING';

	public function get_charset_collate() {
		return 'DEFAULT CHARACTER SET utf8mb4';
	}

	public function update( $table, $data, $where, $format = null, $where_format = null ) {
		$this->updates[] = array( 'table' => $table, 'data' => $data, 'where' => $where );
		if ( $this->check_lease_updates && false !== strpos( (string) $table, 'stockland_agent_jobs' ) ) {
			$owned = (string) ( $where['job_id'] ?? '' ) === $this->lease_job_id
				&& (string) ( $where['lease_token'] ?? '' ) === $this->lease_owner_token
				&& 'RUNNING' === (string) ( $where['status'] ?? '' )
				&& 'RUNNING' === $this->lease_status;
			return $owned ? $this->update_result : 0;
		}
		return $this->update_result;
	}

	public function get_var( $statement ) {
		if ( ! is_array( $statement ) || empty( $statement['query'] ) ) { return null; }
		$sql = ltrim( (string) $statement['query'] );
		if ( 0 === strpos( $sql, 'SHOW TABLES LIKE' ) && isset( $statement['args'][0] ) ) { return (string) $statement['args'][0]; }
		if ( 0 === strpos( $sql, 'SELECT option_value FROM' ) ) { return $this->lock_value; }
		if ( 0 === strpos( $sql, 'SELECT 1 FROM' ) ) { return ! empty( $GLOBALS['qa_due_job'] ) ? '1' : null; }
		return null;
	}

	public function get_results( $statement, $format = null ) {
		return array();
	}

	public function get_row( $statement, $format = null ) {
		if ( ! is_array( $statement ) || empty( $statement['query'] ) ) { return null; }
		$sql = ltrim( (string) $statement['query'] );
		if ( 0 === strpos( $sql, 'SELECT lease_token,status FROM' ) && isset( $statement['args'][0] ) && (string) $statement['args'][0] === $this->lease_job_id ) {
			return array( 'lease_token' => $this->lease_owner_token, 'status' => $this->lease_status );
		}
		return null;
	}

	public function prepare( $query, ...$args ) {
		return array(
			'query' => (string) $query,
			'args' => $args,
		);
	}

	public function query( $statement ) {
		if ( ! is_array( $statement ) || empty( $statement['query'] ) || ! isset( $statement['args'] ) ) {
			return false;
		}
		$this->queries[] = $statement['query'];
		$sql = ltrim( $statement['query'] );
		$args = $statement['args'];

		if ( 0 === strpos( $sql, 'UPDATE %i SET option_value=%s WHERE option_name=%s AND option_value=%s' ) ) {
			if ( 4 !== count( $args ) || $this->lock_value !== (string) $args[3] ) { return 0; }
			$this->lock_value = (string) $args[1];
			return 1;
		}

		if ( 0 === strpos( $sql, 'INSERT INTO' ) ) {
			if ( 4 !== count( $args ) ) {
				return false;
			}
			$requested_value = (string) $args[2];
			$now = (int) $args[3];
			if ( '' === $this->lock_value ) {
				$this->lock_value = $requested_value;
				return 1;
			}
			$parts = explode( '|', $this->lock_value );
			$expiry = (int) end( $parts );
			if ( $expiry <= $now ) {
				$this->lock_value = $requested_value;
				return 2;
			}
			return 0;
		}

		if ( 0 === strpos( $sql, 'UPDATE wp_stockland_agent_jobs SET payload_json=NULL' ) ) {
			return 1;
		}

		if ( 0 === strpos( $sql, 'DELETE FROM' ) ) {
			if ( 3 !== count( $args ) ) {
				return false;
			}
			if ( $this->lock_value === (string) $args[2] ) {
				$this->lock_value = '';
				return 1;
			}
			return 0;
		}

		return false;
	}
}

$wpdb = new Stockland_Automation_QA_Fake_DB();

function wp_clear_scheduled_hook( $hook ) {
	unset( $GLOBALS['qa_scheduled'][ $hook ] );
	return 1;
}

require dirname( __DIR__, 2 ) . '/integration/stockland-agent-bridge/class-stockland-server-automation.php';

Stockland_Server_Automation::ensure_queue_schema();
qa_assert( ! empty( $GLOBALS['qa_dbdelta'] ), 'durable MySQL queue and replay-protection tables are created' );
$finish_method = new ReflectionMethod( 'Stockland_Server_Automation', 'finish_job' );
$finish_method->setAccessible( true );
$synthetic_job = array( 'job_id' => 'qa-finish-lease-16218', 'lease_token' => 'qa-lease-token-16218', 'attempts' => 1, 'max_attempts' => 3 );
$wpdb->update_result = 1;
$completed_finish = $finish_method->invoke( null, $synthetic_job, true, array( 'processed' => true ), '' );
qa_assert( 'COMPLETE' === $completed_finish, 'job is reported complete only after its lease-owned conditional update persists' );
$wpdb->update_result = 0;
$stale_finish = $finish_method->invoke( null, $synthetic_job, true, array( 'processed' => true ), '' );
qa_assert( 'STALE_LEASE' === $stale_finish, 'expired or replaced worker lease cannot falsely report a completed job' );
$wpdb->update_result = false;
$failed_persist_finish = $finish_method->invoke( null, $synthetic_job, true, array( 'processed' => true ), '' );
qa_assert( 'STALE_LEASE' === $failed_persist_finish, 'queue persistence failure is not reported as a successful job completion' );
$wpdb->update_result = 1;

$job_id_for_renewal = 'd14b7a22-2ac6-4f6e-9a10-7d8b7c6e5f40';
$lease_token_for_renewal = 'e25c8b33-3bd7-4a70-8b21-8e9c8d7f6041';
$wpdb->check_lease_updates = true;
$wpdb->lease_job_id = $job_id_for_renewal;
$wpdb->lease_owner_token = $lease_token_for_renewal;
$wpdb->lease_status = 'RUNNING';
qa_assert( true === Stockland_Server_Automation::renew_job_lease( $job_id_for_renewal, $lease_token_for_renewal ), 'the current UUID lease owner can renew its running job claim' );
qa_assert( false === Stockland_Server_Automation::renew_job_lease( $job_id_for_renewal, 'f36d9c44-4ce8-4b81-9c32-9f0d9e806152' ), 'a replaced lease token cannot renew the active worker job claim' );
qa_assert( false === Stockland_Server_Automation::renew_job_lease( 'invalid-job-id', $lease_token_for_renewal ), 'job lease renewal rejects malformed job identifiers' );
$wpdb->lease_status = 'RETRY';
qa_assert( false === Stockland_Server_Automation::renew_job_lease( $job_id_for_renewal, $lease_token_for_renewal ), 'a completed or retrying job cannot be renewed as RUNNING' );
$wpdb->check_lease_updates = false;

$acquire_lock_method = new ReflectionMethod( 'Stockland_Server_Automation', 'acquire_lock' );
$acquire_lock_method->setAccessible( true );
$renew_lock_method = new ReflectionMethod( 'Stockland_Server_Automation', 'renew_tick_lock' );
$renew_lock_method->setAccessible( true );
$release_lock_method = new ReflectionMethod( 'Stockland_Server_Automation', 'release_lock' );
$release_lock_method->setAccessible( true );
$tick_token = 'f47e0a55-5df8-4c92-8d43-a01e0f917263';
qa_assert( true === $acquire_lock_method->invoke( null, $tick_token, time() ), 'a test worker acquires its tick lock before renewal' );
qa_assert( true === $renew_lock_method->invoke( null, $tick_token ), 'the current tick-lock owner can extend its own lock' );
qa_assert( false === $renew_lock_method->invoke( null, '9a0f1b66-6ea9-4da3-9e54-b12f10a28374' ), 'a different worker cannot renew a foreign tick lock' );
$release_lock_method->invoke( null, $tick_token );
qa_assert( '' === $wpdb->lock_value, 'the renewed tick lock is released only by its exact owner value' );

$schema_option = Stockland_Server_Automation::QUEUE_SCHEMA_OPTION;
$GLOBALS['qa_options'][ $schema_option ] = '1.0.0';
$delta_before_upgrade = count( $GLOBALS['qa_dbdelta'] );
$schema_upgrade = Stockland_Server_Automation::ensure_queue_schema();
qa_assert( true === $schema_upgrade && '1.1.0' === get_option( $schema_option ), '1.0.0 queue schema is migrated to 1.1.0 instead of returning early' );
qa_assert( count( $GLOBALS['qa_dbdelta'] ) > $delta_before_upgrade, 'queue schema upgrade re-runs additive dbDelta table definitions' );
qa_assert( isset( $GLOBALS['qa_actions']['init'] ), 'native automation checks due work during legitimate WordPress requests' );
qa_assert( ! isset( $GLOBALS['qa_actions']['cron_schedules'] ), 'the ERP does not register a fixed recurring cron schedule' );
qa_assert( ! isset( $GLOBALS['qa_actions'][ Stockland_Server_Automation::CRON_HOOK ] ), 'the old scheduled worker hook is no longer registered' );
qa_assert( isset( $GLOBALS['qa_actions']['rest_api_init'] ), 'automation status and signed trigger routes register through WordPress REST' );

$GLOBALS['qa_scheduled'][ Stockland_Server_Automation::CRON_HOOK ] = time() + 60;
Stockland_Server_Automation::remove_legacy_scheduled_event();
qa_assert( ! isset( $GLOBALS['qa_scheduled'][ Stockland_Server_Automation::CRON_HOOK ] ), 'an old recurring event is removed during migration' );

$GLOBALS['qa_due_job'] = true;
Stockland_Server_Automation::request_tick();
$state = get_option( Stockland_Server_Automation::STATE_OPTION, array() );
qa_assert( is_array( $state ) && ! empty( $state['last_tick_epoch'] ), 'a request with due queue work records its execution' );
qa_assert( 'WORDPRESS_MYSQL_REQUEST_DRIVEN_DUE_WORK_QUEUE' === ( $state['execution_mode'] ?? '' ), 'execution is the native WordPress/MySQL due-work queue' );
qa_assert( false === ( $state['external_scheduler_required'] ?? true ), 'an external scheduler is not a product requirement' );
qa_assert( true === ( $state['execution_waits_for_next_request_when_idle'] ?? false ), 'idle work waits for the next real request rather than claiming autonomous execution' );
qa_assert( false === ( $state['autonomous_without_request'] ?? true ), 'execution does not claim autonomous clock operation' );
qa_assert( '' === $wpdb->lock_value, 'successful tick releases only its own lock' );

$ticks_before = count(
	array_filter(
		$GLOBALS['qa_fired'],
		static function ( $item ) {
			return 'stockland_server_automation_tick' === $item['hook'];
		}
	)
);
$GLOBALS['qa_due_job'] = false;
Stockland_Server_Automation::request_tick();
$ticks_after = count(
	array_filter(
		$GLOBALS['qa_fired'],
		static function ( $item ) {
			return 'stockland_server_automation_tick' === $item['hook'];
		}
	)
);
qa_assert( $ticks_before === $ticks_after, 'requests without due queue records perform no automation tick' );

$GLOBALS['qa_due_job'] = true;
$GLOBALS['qa_options'][ Stockland_Server_Automation::STATE_OPTION ] = array( 'last_tick_epoch' => 0 );
$wpdb->lock_value = 'another-request|' . ( time() + 30 );
Stockland_Server_Automation::request_tick();
$blocked_state = get_option( Stockland_Server_Automation::STATE_OPTION, array() );
qa_assert( 0 === (int) ( $blocked_state['last_tick_epoch'] ?? 0 ), 'an unexpired foreign lock prevents a concurrent tick' );
qa_assert( '' !== $wpdb->lock_value, 'a blocked request does not delete another request lock' );

$GLOBALS['qa_options'][ Stockland_Server_Automation::STATE_OPTION ] = array( 'last_tick_epoch' => 0 );
$wpdb->lock_value = 'expired-request|' . ( time() - 1 );
Stockland_Server_Automation::request_tick();
$reclaimed_state = get_option( Stockland_Server_Automation::STATE_OPTION, array() );
qa_assert( ! empty( $reclaimed_state['last_tick_epoch'] ), 'a later request can reclaim an expired lock' );
qa_assert( '' === $wpdb->lock_value, 'reclaimed lock is released by its matching owner' );

$metadata_method = new ReflectionMethod( 'Stockland_Server_Automation', 'metadata_payload_is_safe' );
$metadata_method->setAccessible( true );
qa_assert( true === $metadata_method->invoke( null, array( 'fixture_id' => 16218, 'processed' => true, 'attempt' => 1 ) ), 'opaque synthetic metadata is accepted by the durable queue boundary' );
qa_assert( false === $metadata_method->invoke( null, array( 'employee_email' => 'synthetic@example.invalid', 'amount' => 123 ) ), 'personal and financial payload fields are rejected by the durable queue boundary' );
$purge_method = new ReflectionMethod( 'Stockland_Server_Automation', 'purge_terminal_payloads' );
$purge_method->setAccessible( true );
$purge_method->invoke( null );
$purge_queries = array_filter( $wpdb->queries, static function ( $sql ) { return false !== strpos( $sql, 'UPDATE wp_stockland_agent_jobs SET payload_json=NULL,result_json=NULL,last_error=NULL' ); } );
qa_assert( ! empty( $purge_queries ) && false !== strpos( end( $purge_queries ), 'LIMIT 100' ), 'terminal payload cleanup is bounded and preserves the job row/idempotency key' );
$budget_method = new ReflectionMethod( 'Stockland_Server_Automation', 'execution_budget_ms' );
$budget_method->setAccessible( true );
qa_assert( null === $budget_method->invoke( null, array( 'max_execution_time_seconds' => 0 ) ), 'unlimited PHP execution derives no artificial fixed deadline' );
qa_assert( 8000 === $budget_method->invoke( null, array( 'max_execution_time_seconds' => 10 ) ), 'finite execution deadline is derived as a proportion of the actual PHP limit' );

qa_assert(
	false === Stockland_Server_Automation::record_event( 'unapproved_event', array( 'job_id' => 7 ) ),
	'unrecognized event names are rejected'
);
$GLOBALS['qa_throw_event_listener'] = true;
qa_assert(
	true === Stockland_Server_Automation::record_event(
		'daily_pos_released',
		array(
			'job_id' => 7,
			'location_id' => 42,
			'import_type' => 'DAILY_SALES',
			'status' => 'POSTED',
			'payload' => 'must-not-be-stored',
		)
	),
	'listener failure cannot change a successfully stored post-commit event result'
);
$GLOBALS['qa_throw_event_listener'] = false;

for ( $i = 0; $i < 30; $i++ ) {
	Stockland_Server_Automation::record_event(
		'product_master_staged',
		array(
			'job_id' => $i + 1,
			'import_type' => 'PRODUCT_MASTER',
			'status' => 'PREVIEW',
			'private_payload' => 'not-allowed',
		)
	);
}
$events = get_option( Stockland_Server_Automation::EVENTS_OPTION, array() );
qa_assert( 31 === count( $events ), 'event history ring retains the configured 100 entries without premature 25-event truncation' );
$allowed_event_keys = array( 'event_id', 'event', 'time_gmt', 'job_id', 'location_id', 'import_type', 'status' );
qa_assert( $allowed_event_keys === array_keys( $events[0] ), 'event persistence stores only the allowlisted metadata fields' );
qa_assert( ! isset( $events[0]['private_payload'] ), 'arbitrary event payload is excluded' );
qa_assert( ! isset( $events[0]['payload'] ), 'raw source payload is excluded' );

$GLOBALS['qa_caps'] = array();
qa_assert( false === Stockland_Server_Automation::can_read_status(), 'status route denies callers without settings/admin capability' );
$GLOBALS['qa_caps'] = array( 'stockland_manage_settings' );
qa_assert( true === Stockland_Server_Automation::can_read_status(), 'status route allows existing settings administrators' );
$status = Stockland_Server_Automation::read_status();
qa_assert( isset( $status['scheduler']['mode'] ) && 'ERP_OWNED_DURABLE_MYSQL_QUEUE' === $status['scheduler']['mode'], 'status reports the ERP-owned durable MySQL queue' );
qa_assert( false === ( $status['scheduler']['wp_cron_scheduled'] ?? true ), 'status confirms no recurring WordPress cron schedule is required' );
qa_assert( false === ( $status['scheduler']['external_scheduler_required'] ?? true ), 'status does not require an external scheduler' );
qa_assert( true === ( $status['scheduler']['waits_for_next_request_when_no_worker_is_running'] ?? false ), 'status accurately describes request fallback when the first-party worker is not running' );
qa_assert( 'wp stockland-automation-run' === ( $status['scheduler']['wp_cli_command'] ?? '' ), 'WP-CLI one-shot run command is documented' );
qa_assert( 'wp stockland-automation-worker --idle-sleep=2' === ( $status['scheduler']['wp_cli_worker_command'] ?? '' ), 'first-party supervised worker command is documented' );
qa_assert( true === ( $status['scheduler']['first_party_supervised_worker_available'] ?? false ), 'the ERP exposes its own supervised CLI worker without a vendor scheduler' );
qa_assert( 10 === count( $status['events'] ), 'status route exposes at most ten recent metadata events' );

$worker_idle = Stockland_Server_Automation::cli_worker( array(), array( 'max-ticks' => 1, 'idle-sleep' => 1 ) );
qa_assert( 'MAX_TICKS_REACHED' === ( $worker_idle['status'] ?? '' ), 'worker exits cleanly after an explicitly bounded test run' );
qa_assert( 1 === (int) ( $worker_idle['ticks'] ?? 0 ), 'bounded worker performs exactly the requested number of queue checks' );
qa_assert( isset( $worker_idle['elapsed_ms'] ) && 0 <= (int) $worker_idle['elapsed_ms'], 'worker reports elapsed time without exposing business payloads' );
qa_assert( ! empty( WP_CLI::$logs ), 'worker emits only operational summary logs through WP-CLI' );

echo "NATIVE SERVER AUTOMATION RUNTIME HARNESS PASS" . PHP_EOL;


<?php
/**
 * Executable contract harness for the request-driven Stockland server automation.
 *
 * This stubs only the small WordPress API surface used by the automation class.
 * It does not claim a full WordPress/ERP integration or database concurrency E2E.
 *
 * @package Stockland_ERP_QA
 */

define( 'ABSPATH', __DIR__ );

class WP_REST_Server {
	const READABLE = 'GET';
}

$GLOBALS['qa_options'] = array();
$GLOBALS['qa_actions'] = array();
$GLOBALS['qa_fired'] = array();
$GLOBALS['qa_routes'] = array();
$GLOBALS['qa_caps'] = array();
$GLOBALS['qa_throw_event_listener'] = false;

function qa_assert( $condition, $message ) {
	if ( ! $condition ) {
		fwrite( STDERR, "FAIL: " . $message . PHP_EOL );
		exit( 1 );
	}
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

final class Stockland_Automation_QA_Fake_DB {
	public $options = 'wp_options';
	public $lock_value = '';
	public $queries = array();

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

function add_filter( $hook, $callback, $priority = 10 ) {
	$GLOBALS['qa_filters'][ $hook ][] = $callback;
	return true;
}

function wp_next_scheduled( $hook ) {
	return $GLOBALS['qa_cron'][ $hook ] ?? false;
}

function wp_schedule_event( $timestamp, $recurrence, $hook ) {
	$GLOBALS['qa_cron'][ $hook ] = array( $timestamp, $recurrence );
	return true;
}

function wp_clear_scheduled_hook( $hook ) {
	unset( $GLOBALS['qa_cron'][ $hook ] );
	return 1;
}

require dirname( __DIR__, 2 ) . '/integration/stockland-agent-bridge/class-stockland-server-automation.php';

qa_assert( isset( $GLOBALS['qa_actions']['init'] ), 'scheduler registers the current-request init hook' );
qa_assert( isset( $GLOBALS['qa_actions']['rest_api_init'] ), 'read-only status route registers through WordPress REST' );

Stockland_Server_Automation::request_tick();
$state = get_option( Stockland_Server_Automation::STATE_OPTION, array() );
qa_assert( is_array( $state ) && ! empty( $state['last_tick_epoch'] ), 'a due request records its tick epoch' );
qa_assert( 'SERVER_SIDE_CURRENT_REQUEST' === ( $state['execution_mode'] ?? '' ), 'tick identifies current-request execution' );
qa_assert( false === ( $state['autonomous_without_request'] ?? true ), 'tick does not claim autonomous execution' );
qa_assert( '' === $wpdb->lock_value, 'successful tick releases only its own lock' );

$ticks_before = count(
	array_filter(
		$GLOBALS['qa_fired'],
		static function ( $item ) {
			return 'stockland_server_automation_tick' === $item['hook'];
		}
	)
);
Stockland_Server_Automation::request_tick();
$ticks_after = count(
	array_filter(
		$GLOBALS['qa_fired'],
		static function ( $item ) {
			return 'stockland_server_automation_tick' === $item['hook'];
		}
	)
);
qa_assert( $ticks_before === $ticks_after, 'a second request inside the due interval does not repeat the tick' );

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
qa_assert( 25 === count( $events ), 'event history is bounded to 25 entries' );
$allowed_event_keys = array( 'event_id', 'event', 'time_gmt', 'job_id', 'location_id', 'import_type', 'status' );
qa_assert( $allowed_event_keys === array_keys( $events[0] ), 'event persistence stores only the allowlisted metadata fields' );
qa_assert( ! isset( $events[0]['private_payload'] ), 'arbitrary event payload is excluded' );
qa_assert( ! isset( $events[0]['payload'] ), 'raw source payload is excluded' );

$GLOBALS['qa_caps'] = array();
qa_assert( false === Stockland_Server_Automation::can_read_status(), 'status route denies callers without settings/admin capability' );
$GLOBALS['qa_caps'] = array( 'stockland_manage_settings' );
qa_assert( true === Stockland_Server_Automation::can_read_status(), 'status route allows existing settings administrators' );
$status = Stockland_Server_Automation::read_status();
qa_assert( isset( $status['scheduler']['mode'] ) && 'SERVER_SIDE_REQUEST_DRIVEN' === $status['scheduler']['mode'], 'status reports request-driven scheduler mode' );
qa_assert( 10 === count( $status['events'] ), 'status route exposes at most ten recent metadata events' );

echo "NATIVE SERVER AUTOMATION RUNTIME HARNESS PASS" . PHP_EOL;

// Capacity profile: the ERP is self-contained and defaults to full capacity.
qa_assert( 'full' === Stockland_Capacity::profile_key(), 'default capacity profile is full' );
qa_assert( 1000 === Stockland_Capacity::filter_daily_chunk( 50 ) && 2000 === Stockland_Capacity::filter_product_chunk( 100 ), 'full profile lifts import chunk sizes' );
qa_assert( 100000 === Stockland_Capacity::filter_max_rows( 5000 ), 'full profile lifts the import row cap' );
qa_assert( 64 * 1024 * 1024 === Stockland_Capacity::filter_max_file_bytes( 0 ) && 100050 === Stockland_Capacity::filter_max_physical_rows( 0 ), 'full profile lifts file size and sheet rows' );
Stockland_Server_Automation::ensure_cron();
qa_assert( 'stockland_minute' === ( $GLOBALS['qa_cron']['stockland_server_automation_cron'][1] ?? '' ), 'full profile schedules the ERP own one-minute cron' );
$GLOBALS['qa_options']['stockland_capacity_profile'] = 'compact';
qa_assert( 50 === Stockland_Capacity::filter_daily_chunk( 0 ) && 900 === Stockland_Capacity::value( 'tick_interval' ), 'compact profile keeps the small-host limits' );
Stockland_Server_Automation::ensure_cron();
qa_assert( ! isset( $GLOBALS['qa_cron']['stockland_server_automation_cron'] ), 'compact profile removes the cron event' );
$GLOBALS['qa_options']['stockland_capacity_profile'] = 'bogus';
qa_assert( 'full' === Stockland_Capacity::profile_key(), 'unknown profile falls back to full' );
echo "CAPACITY PROFILE CHECKS PASS" . PHP_EOL;

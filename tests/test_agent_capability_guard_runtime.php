<?php
/**
 * Executable runtime tests for Agent capability throttling and tool-call audit.
 *
 * Uses a deterministic in-memory wpdb adapter. Database concurrency itself is
 * provided by the tested MySQL ON DUPLICATE KEY UPDATE statement and is also
 * exercised by the disposable MariaDB/MySQL installer workflow.
 *
 * @package Stockland_ERP_QA
 */
define( 'ABSPATH', dirname( __DIR__ ) . '/' );
define( 'DAY_IN_SECONDS', 86400 );
define( 'HOUR_IN_SECONDS', 3600 );

class WP_Error {
	public $code;
	public $message;
	public $data;
	public function __construct( $code = '', $message = '', $data = array() ) {
		$this->code = $code;
		$this->message = $message;
		$this->data = $data;
	}
	public function get_error_code() { return $this->code; }
}
function is_wp_error( $value ) { return $value instanceof WP_Error; }
function absint( $value ) { return abs( (int) $value ); }
function sanitize_text_field( $value ) { return trim( strip_tags( (string) $value ) ); }
function sanitize_key( $value ) { return preg_replace( '/[^a-z0-9_\-]/', '', strtolower( (string) $value ) ); }
function current_time( $type, $gmt = false ) { return '2026-12-04 12:00:00'; }
function wp_generate_uuid4() { return '123e4567-e89b-12d3-a456-426614174000'; }

$GLOBALS['qa_agent_options'] = array();
$GLOBALS['qa_agent_transients'] = array();
function get_option( $name, $default = false ) {
	return array_key_exists( $name, $GLOBALS['qa_agent_options'] ) ? $GLOBALS['qa_agent_options'][ $name ] : $default;
}
function update_option( $name, $value, $autoload = null ) {
	$GLOBALS['qa_agent_options'][ $name ] = $value;
	return true;
}
function get_transient( $name ) {
	return $GLOBALS['qa_agent_transients'][ $name ] ?? false;
}
function set_transient( $name, $value, $expiration = 0 ) {
	$GLOBALS['qa_agent_transients'][ $name ] = $value;
	return true;
}
function dbDelta( $sql ) {
	global $wpdb;
	if ( preg_match( '/CREATE TABLE\s+([^\s(]+)/i', $sql, $matches ) ) {
		$wpdb->tables[ $matches[1] ] = true;
	}
	return array();
}
function qa_rate_assert( $condition, $message ) {
	if ( ! $condition ) {
		fwrite( STDERR, 'FAIL: ' . $message . PHP_EOL );
		exit( 1 );
	}
}

final class Stockland_Agent_Rate_QA_Fake_DB {
	public $prefix = 'wp_';
	public $tables = array();
	public $rows = array();
	public $insert_id = 0;
	public $fail_next_query = false;
	public $fail_next_increment = false;
	public $fail_next_insert = false;
	public $fail_next_update = false;
	public $event_prune_queries = 0;

	public function get_charset_collate() { return 'DEFAULT CHARACTER SET utf8mb4'; }
	public function prepare( $query, ...$args ) { return array( 'query' => (string) $query, 'args' => $args ); }
	public function get_var( $statement ) {
		if ( ! is_array( $statement ) || empty( $statement['query'] ) ) { return null; }
		$sql = ltrim( (string) $statement['query'] );
		$args = $statement['args'] ?? array();
		if ( 0 === strpos( $sql, 'SHOW TABLES LIKE' ) ) {
			return isset( $this->tables[ (string) ( $args[0] ?? '' ) ] ) ? (string) $args[0] : null;
		}
		if ( false !== strpos( $sql, 'SELECT hit_count FROM wp_stockland_agent_rate_limits' ) ) {
			$key = implode( '|', array( (string) $args[0], (string) $args[1], (string) $args[2] ) );
			return isset( $this->rows['wp_stockland_agent_rate_limits'][ $key ] )
				? (string) $this->rows['wp_stockland_agent_rate_limits'][ $key ]['hit_count']
				: null;
		}
		return null;
	}
	public function query( $statement ) {
		if ( $this->fail_next_query ) {
			$this->fail_next_query = false;
			return false;
		}
		if ( ! is_array( $statement ) || empty( $statement['query'] ) ) { return false; }
		$sql = ltrim( (string) $statement['query'] );
		$args = $statement['args'] ?? array();
		if ( 0 === strpos( $sql, 'INSERT IGNORE INTO wp_stockland_agent_rate_limits' ) ) {
			$key = implode( '|', array( (string) $args[0], (string) $args[1], (string) $args[2] ) );
			if ( isset( $this->rows['wp_stockland_agent_rate_limits'][ $key ] ) ) {
				return 0;
			}
			$this->rows['wp_stockland_agent_rate_limits'][ $key ] = array(
				'user_id' => (int) $args[0],
				'capability' => (string) $args[1],
				'window_start' => (int) $args[2],
				'hit_count' => 1,
				'expires_at_gmt' => (string) $args[3],
				'created_at_gmt' => (string) $args[4],
				'updated_at_gmt' => (string) $args[5],
			);
			return 1;
		}
		if ( 0 === strpos( $sql, 'UPDATE wp_stockland_agent_rate_limits' ) ) {
			if ( $this->fail_next_increment ) {
				$this->fail_next_increment = false;
				return false;
			}
			$key = implode( '|', array( (string) $args[1], (string) $args[2], (string) $args[3] ) );
			if ( ! isset( $this->rows['wp_stockland_agent_rate_limits'][ $key ] ) ) { return 0; }
			if ( (int) $this->rows['wp_stockland_agent_rate_limits'][ $key ]['hit_count'] >= (int) $args[4] ) { return 0; }
			++$this->rows['wp_stockland_agent_rate_limits'][ $key ]['hit_count'];
			$this->rows['wp_stockland_agent_rate_limits'][ $key ]['updated_at_gmt'] = (string) $args[0];
			return 1;
		}
		if ( 0 === strpos( $sql, 'DELETE FROM wp_stockland_agent_rate_limits' ) ) { return 1; }
		if ( 0 === strpos( $sql, 'DELETE FROM wp_stockland_agent_events' ) ) {
			++$this->event_prune_queries;
			return 1;
		}
		return false;
	}
	public function insert( $table, $data, $format = null ) {
		if ( $this->fail_next_insert ) {
			$this->fail_next_insert = false;
			return false;
		}
		if ( empty( $this->tables[ $table ] ) ) { return false; }
		$this->insert_id++;
		$this->rows[ $table ][ $this->insert_id ] = array_merge( array( 'id' => $this->insert_id ), $data );
		return 1;
	}
	public function update( $table, $data, $where, $format = null, $where_format = null ) {
		if ( $this->fail_next_update ) {
			$this->fail_next_update = false;
			return false;
		}
		foreach ( (array) ( $this->rows[ $table ] ?? array() ) as $id => $row ) {
			$matches = true;
			foreach ( $where as $field => $value ) {
				if ( ! array_key_exists( $field, $row ) || (string) $row[ $field ] !== (string) $value ) {
					$matches = false;
					break;
				}
			}
			if ( $matches ) {
				$this->rows[ $table ][ $id ] = array_merge( $row, $data );
				return 1;
			}
		}
		return 0;
	}
}

$wpdb = new Stockland_Agent_Rate_QA_Fake_DB();
require dirname( __DIR__ ) . '/integration/stockland-agent-bridge/class-stockland-agent-capability-rate-limiter.php';
require dirname( __DIR__ ) . '/integration/stockland-agent-bridge/class-stockland-agent-observability.php';

$first = Stockland_Agent_Capability_Rate_Limiter::consume( 7, 'stockland_product_search', 2, 300 );
$second = Stockland_Agent_Capability_Rate_Limiter::consume( 7, 'stockland_product_search', 2, 300 );
$third = Stockland_Agent_Capability_Rate_Limiter::consume( 7, 'stockland_product_search', 2, 300 );
qa_rate_assert( true === $first && true === $second, 'valid calls within the configured per-capability allowance succeed' );
qa_rate_assert( is_wp_error( $third ) && 'stockland_agent_capability_rate_limited' === $third->get_error_code(), 'the next call is rejected at the per-user capability threshold' );
$product_bucket = reset( $wpdb->rows['wp_stockland_agent_rate_limits'] );
qa_rate_assert( 2 === (int) $product_bucket['hit_count'], 'a rejected call never increments the counter beyond the configured ceiling' );
qa_rate_assert( true === Stockland_Agent_Capability_Rate_Limiter::consume( 8, 'stockland_product_search', 2, 300 ), 'one user cannot consume another user\'s allowance' );
qa_rate_assert( true === Stockland_Agent_Capability_Rate_Limiter::consume( 7, 'stockland_inventory_get_stock', 2, 300 ), 'one capability cannot consume a different capability\'s allowance' );
$invalid = Stockland_Agent_Capability_Rate_Limiter::consume( 0, 'stockland_product_search', 2, 300 );
qa_rate_assert( is_wp_error( $invalid ) && 'stockland_agent_rate_policy_invalid' === $invalid->get_error_code(), 'unauthenticated and invalid policies are rejected' );
$wpdb->fail_next_query = true;
$database_failure = Stockland_Agent_Capability_Rate_Limiter::consume( 12, 'stockland_product_search', 2, 300 );
qa_rate_assert( is_wp_error( $database_failure ) && 'stockland_agent_rate_limit_unavailable' === $database_failure->get_error_code(), 'a failed atomic counter initialization fails closed' );
$increment_bucket = Stockland_Agent_Capability_Rate_Limiter::consume( 13, 'stockland_product_search', 2, 300 );
qa_rate_assert( true === $increment_bucket, 'a new user bucket initializes successfully' );
$wpdb->fail_next_increment = true;
$increment_failure = Stockland_Agent_Capability_Rate_Limiter::consume( 13, 'stockland_product_search', 2, 300 );
qa_rate_assert( is_wp_error( $increment_failure ) && 'stockland_agent_rate_limit_unavailable' === $increment_failure->get_error_code(), 'a failed conditional counter update fails closed' );
$single_allowed = Stockland_Agent_Capability_Rate_Limiter::consume( 14, 'stockland_product_search', 1, 300 );
$single_denied = Stockland_Agent_Capability_Rate_Limiter::consume( 14, 'stockland_product_search', 1, 300 );
qa_rate_assert( true === $single_allowed && is_wp_error( $single_denied ) && 'stockland_agent_capability_rate_limited' === $single_denied->get_error_code(), 'a one-call policy allows exactly one request per window' );

$request_id = '123e4567-e89b-12d3-a456-426614174000';
$event_id = Stockland_Agent_Observability::begin_tool_call( $request_id, 7, 'warehouse-inventory', 'stockland_inventory_get_stock' );
qa_rate_assert( $event_id > 0, 'the privacy-minimized tool-call start event is durably inserted before execution' );
qa_rate_assert( 1 === $wpdb->event_prune_queries, 'tool-call start path runs the bounded 90-day audit retention prune' );
$event_table = 'wp_stockland_agent_events';
$started = $wpdb->rows[ $event_table ][ $event_id ];
qa_rate_assert( 'started' === $started['status'], 'the pre-execution audit event records a started state' );
$finished = Stockland_Agent_Observability::finish_tool_call( $event_id, $request_id, 'completed', 17, '' );
qa_rate_assert( true === $finished, 'the same tool-call event is finalized with its outcome and duration' );
$stored = $wpdb->rows[ $event_table ][ $event_id ];
qa_rate_assert( 'completed' === $stored['status'] && 17 === (int) $stored['duration_ms'], 'the persisted audit row contains the final state and execution duration' );
$wpdb->fail_next_insert = true;
$failed_start = Stockland_Agent_Observability::begin_tool_call( $request_id, 7, 'warehouse-inventory', 'stockland_inventory_get_stock' );
qa_rate_assert( false === $failed_start, 'an unavailable audit insert prevents the capability from being executed' );
$wpdb->fail_next_update = true;
$event_two = Stockland_Agent_Observability::begin_tool_call( $request_id, 7, 'warehouse-inventory', 'stockland_inventory_get_stock' );
qa_rate_assert( $event_two > 0, 'a second start event can be recorded independently' );
qa_rate_assert( false === Stockland_Agent_Observability::finish_tool_call( $event_two, $request_id, 'failed', 19, 'synthetic_failure' ), 'a failed outcome update leaves the original started event visible for reconciliation' );

echo "Agent capability rate-limit and durable audit runtime contracts PASS\n";

<?php
/**
 * Privacy-minimized, owner-visible Stockland Agent runtime observability.
 *
 * Only operational metadata is stored. Prompts, replies, attachments, tokens
 * and provider request/response bodies are deliberately excluded.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

final class Stockland_Agent_Observability {
	const SCHEMA_VERSION = '1.1.0';
	const SCHEMA_OPTION  = 'stockland_agent_observability_schema_version';
	const RETENTION_DAYS = 90;
	const MAX_ROWS       = 100;

	private static function table_name() {
		global $wpdb;
		return $wpdb->prefix . 'stockland_agent_events';
	}

	private static function table_exists() {
		global $wpdb;
		$found = $wpdb->get_var( $wpdb->prepare( 'SHOW TABLES LIKE %s', self::table_name() ) );
		return self::table_name() === $found;
	}

	/** Prune expired metadata events at most once per hour on active writes. */
	private static function prune_old_events() {
		global $wpdb;
		if ( get_transient( 'stockland_agent_observability_prune' ) ) {
			return true;
		}
		$cutoff = gmdate( 'Y-m-d H:i:s', time() - ( self::RETENTION_DAYS * DAY_IN_SECONDS ) );
		$result = $wpdb->query( $wpdb->prepare( 'DELETE FROM ' . self::table_name() . ' WHERE created_at_gmt < %s', $cutoff ) );
		if ( false === $result ) {
			return false;
		}
		set_transient( 'stockland_agent_observability_prune', 1, HOUR_IN_SECONDS );
		return true;
	}

	public static function ensure_schema() {
		global $wpdb;
		if ( self::SCHEMA_VERSION === (string) get_option( self::SCHEMA_OPTION, '' ) && self::table_exists() ) {
			return true;
		}
		if ( ! function_exists( 'dbDelta' ) ) {
			$upgrade_file = ABSPATH . 'wp-admin/includes/upgrade.php';
			if ( ! is_file( $upgrade_file ) ) {
				return new WP_Error( 'stockland_agent_observability_schema_unavailable', 'The WordPress schema helper is unavailable.', array( 'status' => 503 ) );
			}
			require_once $upgrade_file;
		}
		if ( ! function_exists( 'dbDelta' ) ) {
			return new WP_Error( 'stockland_agent_observability_schema_unavailable', 'The WordPress schema helper is unavailable.', array( 'status' => 503 ) );
		}
		$charset = $wpdb->get_charset_collate();
		$table = self::table_name();
		dbDelta( "CREATE TABLE {$table} (
			id bigint(20) unsigned NOT NULL AUTO_INCREMENT,
			request_id char(36) NOT NULL,
			user_id bigint(20) unsigned NOT NULL DEFAULT 0,
			agent_id varchar(48) NOT NULL DEFAULT '',
			event_type varchar(40) NOT NULL,
			capability varchar(64) NOT NULL DEFAULT '',
			status varchar(20) NOT NULL,
			duration_ms int(10) unsigned NOT NULL DEFAULT 0,
			error_code varchar(64) NOT NULL DEFAULT '',
			created_at_gmt datetime NOT NULL,
			PRIMARY KEY  (id),
			KEY request_id (request_id),
			KEY event_time (event_type,created_at_gmt),
			KEY user_time (user_id,created_at_gmt),
			KEY capability_time (capability,created_at_gmt),
			KEY created_at_gmt (created_at_gmt)
		) {$charset};" );
		if ( ! self::table_exists() ) {
			return new WP_Error( 'stockland_agent_observability_schema_failed', 'The Agent event table could not be created.', array( 'status' => 500 ) );
		}
		update_option( self::SCHEMA_OPTION, self::SCHEMA_VERSION, false );
		return true;
	}

	/**
	 * Persist a metadata-only tool-call start record before capability dispatch.
	 *
	 * @return int|false Inserted event ID, or false when auditing is unavailable.
	 */
	public static function begin_tool_call( $request_id, $user_id, $agent_id, $capability ) {
		global $wpdb;
		$ready = self::ensure_schema();
		if ( is_wp_error( $ready ) ) {
			return false;
		}
		$request_id = sanitize_text_field( (string) $request_id );
		if ( ! preg_match( '/^[a-f0-9-]{16,64}$/i', $request_id ) ) {
			$request_id = wp_generate_uuid4();
		}
		$inserted = $wpdb->insert(
			self::table_name(),
			array(
				'request_id' => $request_id,
				'user_id' => absint( $user_id ),
				'agent_id' => substr( sanitize_key( (string) $agent_id ), 0, 48 ),
				'event_type' => 'tool_call',
				'capability' => substr( sanitize_key( (string) $capability ), 0, 64 ),
				'status' => 'started',
				'duration_ms' => 0,
				'error_code' => '',
				'created_at_gmt' => current_time( 'mysql', true ),
			),
			array( '%s', '%d', '%s', '%s', '%s', '%s', '%d', '%s', '%s' )
		);
		if ( 1 !== (int) $inserted || empty( $wpdb->insert_id ) ) {
			return false;
		}
		self::prune_old_events();
		return absint( $wpdb->insert_id );
	}

	/**
	 * Finalize the same start row. A failed update leaves a durable STARTED
	 * event, which is distinguishable from a completed or denied tool call.
	 */
	public static function finish_tool_call( $event_id, $request_id, $status, $duration_ms = 0, $error_code = '' ) {
		global $wpdb;
		$event_id = absint( $event_id );
		if ( 0 === $event_id ) {
			return false;
		}
		$request_id = sanitize_text_field( (string) $request_id );
		$updated = $wpdb->update(
			self::table_name(),
			array(
				'status' => substr( sanitize_key( (string) $status ), 0, 20 ),
				'duration_ms' => min( 2147483647, max( 0, absint( $duration_ms ) ) ),
				'error_code' => substr( sanitize_key( (string) $error_code ), 0, 64 ),
			),
			array(
				'id' => $event_id,
				'request_id' => $request_id,
				'event_type' => 'tool_call',
				'status' => 'started',
			),
			array( '%s', '%d', '%s' ),
			array( '%d', '%s', '%s', '%s' )
		);
		return 1 === (int) $updated;
	}

	public static function record( $request_id, $event_type, $user_id, $agent_id, $capability, $status, $duration_ms = 0, $error_code = '' ) {
		global $wpdb;
		$ready = self::ensure_schema();
		if ( is_wp_error( $ready ) ) {
			return false;
		}
		$request_id = sanitize_text_field( (string) $request_id );
		if ( ! preg_match( '/^[a-f0-9-]{16,64}$/i', $request_id ) ) {
			$request_id = wp_generate_uuid4();
		}
		$result = $wpdb->insert(
			self::table_name(),
			array(
				'request_id' => $request_id,
				'user_id' => absint( $user_id ),
				'agent_id' => substr( sanitize_key( (string) $agent_id ), 0, 48 ),
				'event_type' => substr( sanitize_key( (string) $event_type ), 0, 40 ),
				'capability' => substr( sanitize_key( (string) $capability ), 0, 64 ),
				'status' => substr( sanitize_key( (string) $status ), 0, 20 ),
				'duration_ms' => min( 2147483647, max( 0, absint( $duration_ms ) ) ),
				'error_code' => substr( sanitize_key( (string) $error_code ), 0, 64 ),
				'created_at_gmt' => current_time( 'mysql', true ),
			),
			array( '%s', '%d', '%s', '%s', '%s', '%s', '%d', '%s', '%s' )
		);
		if ( false !== $result ) {
			self::prune_old_events();
		}
		return false !== $result;
	}

	public static function recent( $limit = 50, $before_id = 0 ) {
		global $wpdb;
		$ready = self::ensure_schema();
		if ( is_wp_error( $ready ) ) {
			return $ready;
		}
		$limit = min( self::MAX_ROWS, max( 1, absint( $limit ) ) );
		$before_id = absint( $before_id );
		$table = self::table_name();
		if ( $before_id ) {
			$sql = $wpdb->prepare( "SELECT id,request_id,user_id,agent_id,event_type,capability,status,duration_ms,error_code,created_at_gmt FROM {$table} WHERE id < %d ORDER BY id DESC LIMIT %d", $before_id, $limit );
		} else {
			$sql = $wpdb->prepare( "SELECT id,request_id,user_id,agent_id,event_type,capability,status,duration_ms,error_code,created_at_gmt FROM {$table} ORDER BY id DESC LIMIT %d", $limit );
		}
		return (array) $wpdb->get_results( $sql, ARRAY_A );
	}

	public static function summary() {
		global $wpdb;
		$ready = self::ensure_schema();
		if ( is_wp_error( $ready ) ) {
			return $ready;
		}
		$table = self::table_name();
		$since = gmdate( 'Y-m-d H:i:s', time() - DAY_IN_SECONDS );
		$rows = $wpdb->get_results(
			$wpdb->prepare(
				"SELECT event_type,status,COUNT(*) AS event_count,AVG(duration_ms) AS avg_duration_ms,MAX(duration_ms) AS max_duration_ms FROM {$table} WHERE created_at_gmt >= %s GROUP BY event_type,status ORDER BY event_type,status",
				$since
			),
			ARRAY_A
		);
		return array(
			'window_hours' => 24,
			'retention_days' => self::RETENTION_DAYS,
			'groups' => array_map(
				static function ( $row ) {
					return array(
						'event_type' => (string) $row['event_type'],
						'status' => (string) $row['status'],
						'count' => (int) $row['event_count'],
						'avg_duration_ms' => (int) round( (float) $row['avg_duration_ms'] ),
						'max_duration_ms' => (int) $row['max_duration_ms'],
					);
				},
				(array) $rows
			),
			'stored_payloads' => false,
		);
	}
}

<?php
/**
 * Persistent, owner-scoped Stockland Agent conversation archive.
 *
 * Message storage has no arbitrary message-count or 24-hour expiry limit.
 * Only the context sent to a model is bounded by the configured provider
 * context budget; older messages remain available through paginated history.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

final class Stockland_Agent_Conversation_Store {
	const SCHEMA_VERSION = '1.0.0';
	const SCHEMA_OPTION  = 'stockland_agent_conversation_schema_version';

	/** Ensure the additive conversation tables exist. */
	public static function ensure_schema() {
		global $wpdb;
		if ( self::SCHEMA_VERSION === (string) get_option( self::SCHEMA_OPTION, '' ) ) {
			return true;
		}
		if ( ! function_exists( 'dbDelta' ) ) {
			$upgrade_file = ABSPATH . 'wp-admin/includes/upgrade.php';
			if ( ! is_file( $upgrade_file ) ) {
				return new WP_Error( 'stockland_agent_conversation_schema_unavailable', 'The WordPress database upgrade helper is unavailable.', array( 'status' => 503 ) );
			}
			require_once $upgrade_file;
		}
		if ( ! function_exists( 'dbDelta' ) ) {
			return new WP_Error( 'stockland_agent_conversation_schema_unavailable', 'The WordPress database schema helper is unavailable.', array( 'status' => 503 ) );
		}

		$charset = $wpdb->get_charset_collate();
		$conversations = self::conversation_table();
		$messages = self::message_table();
		$sql_conversations = "CREATE TABLE {$conversations} (
			id bigint(20) unsigned NOT NULL AUTO_INCREMENT,
			conversation_id char(36) NOT NULL,
			user_id bigint(20) unsigned NOT NULL,
			agent_id varchar(48) NOT NULL,
			title varchar(191) NOT NULL DEFAULT '',
			message_count bigint(20) unsigned NOT NULL DEFAULT 0,
			created_at_gmt datetime NOT NULL,
			updated_at_gmt datetime NOT NULL,
			PRIMARY KEY  (id),
			UNIQUE KEY conversation_id (conversation_id),
			KEY user_updated (user_id,updated_at_gmt),
			KEY user_agent (user_id,agent_id)
		) {$charset};";
		$sql_messages = "CREATE TABLE {$messages} (
			id bigint(20) unsigned NOT NULL AUTO_INCREMENT,
			conversation_id char(36) NOT NULL,
			user_id bigint(20) unsigned NOT NULL,
			role varchar(16) NOT NULL,
			content longtext NOT NULL,
			created_at_gmt datetime NOT NULL,
			PRIMARY KEY  (id),
			KEY conversation_user_id (conversation_id,user_id,id),
			KEY user_created (user_id,created_at_gmt)
		) {$charset};";

		dbDelta( $sql_conversations );
		dbDelta( $sql_messages );
		if ( ! self::tables_exist() ) {
			return new WP_Error( 'stockland_agent_conversation_schema_failed', 'Stockland conversation tables could not be created. Check the ERP database permissions and error log.', array( 'status' => 500 ) );
		}
		update_option( self::SCHEMA_OPTION, self::SCHEMA_VERSION, false );
		return true;
	}

	private static function conversation_table() {
		global $wpdb;
		return $wpdb->prefix . 'stockland_agent_conversations';
	}

	private static function message_table() {
		global $wpdb;
		return $wpdb->prefix . 'stockland_agent_messages';
	}

	private static function tables_exist() {
		global $wpdb;
		$conversation = $wpdb->get_var( $wpdb->prepare( 'SHOW TABLES LIKE %s', self::conversation_table() ) );
		$message = $wpdb->get_var( $wpdb->prepare( 'SHOW TABLES LIKE %s', self::message_table() ) );
		return self::conversation_table() === $conversation && self::message_table() === $message;
	}

	/** Bound conversation titles to the schema's 191-character column without splitting UTF-8 text. */
	private static function storage_title( $title ) {
		$title = sanitize_text_field( (string) $title );
		if ( function_exists( 'mb_substr' ) ) {
			return mb_substr( $title, 0, 191, 'UTF-8' );
		}
		if ( preg_match_all( '/./us', $title, $characters ) ) {
			return implode( '', array_slice( $characters[0], 0, 191 ) );
		}
		return substr( $title, 0, 191 );
	}

	/** Create a new conversation or verify that the existing ID belongs to its user. */
	public static function create_or_get( $conversation_id, $user_id, $agent_id, $title = '' ) {
		global $wpdb;
		$ready = self::ensure_schema();
		if ( is_wp_error( $ready ) ) {
			return $ready;
		}
		$conversation_id = sanitize_text_field( (string) $conversation_id );
		$user_id = absint( $user_id );
		$agent_id = sanitize_key( (string) $agent_id );
		if ( ! $user_id || ! wp_is_uuid( $conversation_id ) || '' === $agent_id ) {
			return new WP_Error( 'stockland_agent_conversation_invalid', 'The conversation identity is invalid.', array( 'status' => 400 ) );
		}
		$table = self::conversation_table();
		$existing = $wpdb->get_row(
			$wpdb->prepare(
				"SELECT conversation_id,user_id,agent_id,title,message_count,created_at_gmt,updated_at_gmt FROM {$table} WHERE conversation_id=%s LIMIT 1",
				$conversation_id
			),
			ARRAY_A
		);
		if ( is_array( $existing ) ) {
			if ( (int) $existing['user_id'] !== $user_id ) {
				return new WP_Error( 'stockland_agent_conversation_forbidden', 'This conversation belongs to another Stockland user.', array( 'status' => 404 ) );
			}
			if ( (string) $existing['agent_id'] !== $agent_id ) {
				return new WP_Error( 'stockland_agent_conversation_agent_mismatch', 'Start a new conversation when switching Stockland specialists.', array( 'status' => 409 ) );
			}
			return $existing;
		}

		$now = current_time( 'mysql', true );
		$inserted = $wpdb->insert(
			$table,
			array(
				'conversation_id' => $conversation_id,
				'user_id' => $user_id,
				'agent_id' => $agent_id,
				'title' => self::storage_title( $title ),
				'message_count' => 0,
				'created_at_gmt' => $now,
				'updated_at_gmt' => $now,
			),
			array( '%s', '%d', '%s', '%s', '%d', '%s', '%s' )
		);
		if ( false === $inserted ) {
			// A concurrent request may have created this ID; verify ownership before using it.
			$existing = $wpdb->get_row(
				$wpdb->prepare( "SELECT conversation_id,user_id,agent_id,title,message_count,created_at_gmt,updated_at_gmt FROM {$table} WHERE conversation_id=%s LIMIT 1", $conversation_id ),
				ARRAY_A
			);
			if ( is_array( $existing ) && (int) $existing['user_id'] === $user_id ) {
				return $existing;
			}
			return new WP_Error( 'stockland_agent_conversation_create_failed', 'The conversation could not be stored.', array( 'status' => 500 ) );
		}
		return array(
			'conversation_id' => $conversation_id,
			'user_id' => $user_id,
			'agent_id' => $agent_id,
			'title' => self::storage_title( $title ),
			'message_count' => 0,
			'created_at_gmt' => $now,
			'updated_at_gmt' => $now,
		);
	}

	/** Append one user/assistant turn. All messages remain stored until explicitly deleted. */
	public static function append_message( $conversation_id, $user_id, $role, $content ) {
		global $wpdb;
		$role = sanitize_key( (string) $role );
		if ( ! in_array( $role, array( 'user', 'assistant', 'system' ), true ) ) {
			return new WP_Error( 'stockland_agent_message_role_invalid', 'The conversation message role is invalid.', array( 'status' => 400 ) );
		}
		if ( ! is_string( $content ) ) {
			return new WP_Error( 'stockland_agent_message_invalid', 'Conversation message content must be text.', array( 'status' => 400 ) );
		}
		$conversation = self::owned_conversation( $conversation_id, $user_id );
		if ( is_wp_error( $conversation ) ) {
			return $conversation;
		}
		$message_table = self::message_table();
		$inserted = $wpdb->insert(
			$message_table,
			array(
				'conversation_id' => $conversation_id,
				'user_id' => absint( $user_id ),
				'role' => $role,
				'content' => $content,
				'created_at_gmt' => current_time( 'mysql', true ),
			),
			array( '%s', '%d', '%s', '%s', '%s' )
		);
		if ( false === $inserted ) {
			return new WP_Error( 'stockland_agent_message_store_failed', 'The conversation message could not be saved.', array( 'status' => 500 ) );
		}
		$preview = wp_strip_all_tags( $content );
		$preview = function_exists( 'mb_substr' ) ? mb_substr( $preview, 0, 180 ) : substr( $preview, 0, 180 );
		$conversation_table = self::conversation_table();
		$wpdb->query(
			$wpdb->prepare(
				"UPDATE {$conversation_table} SET message_count=message_count+1,updated_at_gmt=%s,title=IF(title='',%s,title) WHERE conversation_id=%s AND user_id=%d",
				current_time( 'mysql', true ),
				$user_id && 'user' === $role ? $preview : '',
				$conversation_id,
				absint( $user_id )
			)
		);
		return (int) $wpdb->insert_id;
	}

	/** Build the provider context from recent messages without deleting or limiting the stored archive. */
	public static function context_messages( $conversation_id, $user_id, $agent_id = '' ) {
		global $wpdb;
		$ready = self::ensure_schema();
		if ( is_wp_error( $ready ) ) {
			return $ready;
		}
		$budget = (int) apply_filters( 'stockland_agent_context_budget_bytes', 262144, absint( $user_id ), sanitize_key( (string) $agent_id ) );
		$budget = max( 32768, min( 1048576, $budget ) );
		$table = self::message_table();
		$messages = array();
		$used = 0;
		$before_id = PHP_INT_MAX;
		$omitted = false;
		while ( true ) {
			$rows = $wpdb->get_results(
				$wpdb->prepare(
					"SELECT id,role,content FROM {$table} WHERE conversation_id=%s AND user_id=%d AND id < %d ORDER BY id DESC LIMIT 100",
					$conversation_id,
					absint( $user_id ),
					$before_id
				),
				ARRAY_A
			);
			if ( ! is_array( $rows ) || empty( $rows ) ) {
				break;
			}
			foreach ( $rows as $row ) {
				$before_id = (int) $row['id'];
				$content = (string) $row['content'];
				$bytes = strlen( $content );
				if ( $messages && ( $used + $bytes > $budget ) ) {
					$omitted = true;
					break 2;
				}
				$messages[] = array(
					'role' => (string) $row['role'],
					'content' => $content,
				);
				$used += $bytes;
			}
			if ( count( $rows ) < 100 ) {
				break;
			}
		}
		$messages = array_reverse( $messages );
		if ( $omitted && $messages ) {
			array_unshift(
				$messages,
				array(
					'role' => 'system',
					'content' => 'This is a persistent Stockland conversation archive. Older messages remain stored and can be retrieved in the conversation history. Only the most recent context fitting the provider budget is included in this request; do not claim to remember omitted details.',
				)
			);
		}
		return $messages;
	}

	/** List the authenticated user's conversations, newest first, with offset pagination. */
	public static function list_conversations( $user_id, $page = 1, $per_page = 30 ) {
		global $wpdb;
		$ready = self::ensure_schema();
		if ( is_wp_error( $ready ) ) {
			return $ready;
		}
		$page = max( 1, absint( $page ) );
		$per_page = max( 1, min( 100, absint( $per_page ) ) );
		$offset = ( $page - 1 ) * $per_page;
		$table = self::conversation_table();
		$rows = $wpdb->get_results(
			$wpdb->prepare(
				"SELECT conversation_id,agent_id,title,message_count,created_at_gmt,updated_at_gmt FROM {$table} WHERE user_id=%d ORDER BY updated_at_gmt DESC,id DESC LIMIT %d OFFSET %d",
				absint( $user_id ),
				$per_page,
				$offset
			),
			ARRAY_A
		);
		return is_array( $rows ) ? $rows : array();
	}

	/** Retrieve a page of full conversation messages, checking owner on every request. */
	public static function list_messages( $conversation_id, $user_id, $before_id = 0, $per_page = 100 ) {
		global $wpdb;
		$ready = self::ensure_schema();
		if ( is_wp_error( $ready ) ) {
			return $ready;
		}
		$owner = self::owned_conversation( $conversation_id, $user_id );
		if ( is_wp_error( $owner ) ) {
			return $owner;
		}
		$per_page = max( 1, min( 200, absint( $per_page ) ) );
		$table = self::message_table();
		$sql = "SELECT id,role,content,created_at_gmt FROM {$table} WHERE conversation_id=%s AND user_id=%d";
		$args = array( $conversation_id, absint( $user_id ) );
		if ( $before_id > 0 ) {
			$sql .= ' AND id < %d';
			$args[] = absint( $before_id );
		}
		$sql .= ' ORDER BY id DESC LIMIT %d';
		$args[] = $per_page;
		$rows = $wpdb->get_results( $wpdb->prepare( $sql, $args ), ARRAY_A );
		return is_array( $rows ) ? array_reverse( $rows ) : array();
	}

	private static function owned_conversation( $conversation_id, $user_id ) {
		global $wpdb;
		$table = self::conversation_table();
		$row = $wpdb->get_row(
			$wpdb->prepare( "SELECT conversation_id,user_id,agent_id,title,message_count FROM {$table} WHERE conversation_id=%s AND user_id=%d LIMIT 1", $conversation_id, absint( $user_id ) ),
			ARRAY_A
		);
		if ( ! is_array( $row ) ) {
			return new WP_Error( 'stockland_agent_conversation_not_found', 'The requested conversation was not found in your account.', array( 'status' => 404 ) );
		}
		return $row;
	}

	/** Delete conversation and its messages only for its authenticated owner. */
	public static function delete_conversation( $conversation_id, $user_id ) {
		global $wpdb;
		$ready = self::ensure_schema();
		if ( is_wp_error( $ready ) ) {
			return $ready;
		}
		$owner = self::owned_conversation( $conversation_id, $user_id );
		if ( is_wp_error( $owner ) ) {
			return $owner;
		}
		$agent_id = sanitize_key( (string) ( $owner['agent_id'] ?? '' ) );
		$wpdb->delete( self::message_table(), array( 'conversation_id' => $conversation_id, 'user_id' => absint( $user_id ) ), array( '%s', '%d' ) );
		$wpdb->delete( self::conversation_table(), array( 'conversation_id' => $conversation_id, 'user_id' => absint( $user_id ) ), array( '%s', '%d' ) );
		if ( '' !== $agent_id ) {
			delete_user_meta( absint( $user_id ), 'stockland_agent_history_' . $agent_id . '_' . $conversation_id );
		}
		return true;
	}
}

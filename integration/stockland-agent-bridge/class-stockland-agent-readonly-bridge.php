<?php
/**
 * Signed, aggregate-only WordPress bridge for the optional Cloudflare read runtime.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

/**
 * Exposes only existing Stockland dashboard aggregates to one explicitly
 * authorized service identity. It never reads or writes ERP tables directly.
 */
final class Stockland_Agent_Readonly_Bridge {
	const REST_NAMESPACE = 'stockland/v16';
	const REST_ROUTE = '/agent/insights';
	const NONCE_PREFIX = 'stockland_agent_bridge_nonce_';
	const MAX_CLOCK_SKEW = 300;
	const NONCE_TTL = 600;
	const NONCE_CLEANUP_LIMIT = 100;

	/** Register the single enabled signed report-read endpoint. */
	public static function register_routes() {
		register_rest_route(
			self::REST_NAMESPACE,
			self::REST_ROUTE,
			array(
				'methods'             => WP_REST_Server::READABLE,
				'callback'            => array( __CLASS__, 'read_insights' ),
				'permission_callback' => array( __CLASS__, 'authorize_request' ),
				'args'                => array(
					'period' => array(
						'type'              => 'string',
						'default'           => '7d',
						'enum'              => array( '7d', '14d', '30d', 'mtd' ),
						'validate_callback' => 'rest_validate_request_arg',
						'sanitize_callback' => 'sanitize_key',
					),
					'location_id' => array(
						'type'              => 'integer',
						'minimum'           => 1,
						'validate_callback' => 'rest_validate_request_arg',
						'sanitize_callback' => 'absint',
					),
				),
			)
		);
	}

	/** Authenticate the Worker signature and the dedicated Stockland identity. */
	public static function authorize_request( $request ) {
		if ( ! ( $request instanceof WP_REST_Request ) ) {
			return new WP_Error( 'stockland_agent_bridge_invalid_request', 'Invalid bridge request.', array( 'status' => 400 ) );
		}
		if ( ! is_user_logged_in() ) {
			return new WP_Error( 'stockland_agent_bridge_login_required', 'A dedicated authenticated service identity is required.', array( 'status' => 401 ) );
		}
		$signature_result = self::verify_signature( $request );
		if ( is_wp_error( $signature_result ) ) {
			return $signature_result;
		}
		if ( true !== $signature_result ) {
			return new WP_Error( 'stockland_agent_bridge_unauthorized', 'The signed bridge request is invalid or expired.', array( 'status' => 401 ) );
		}
		if ( ! current_user_can( 'stockland_use_agent_bridge' ) ) {
			return new WP_Error( 'stockland_agent_bridge_forbidden', 'The dedicated bridge capability is required.', array( 'status' => 403 ) );
		}
		if ( ! class_exists( 'Stockland_Authority' ) || ! method_exists( 'Stockland_Authority', 'assert_profile' ) ) {
			return new WP_Error( 'stockland_agent_bridge_profile_unavailable', 'Stockland ERP profile authorization is unavailable.', array( 'status' => 503 ) );
		}
		$profile = Stockland_Authority::assert_profile();
		if ( is_wp_error( $profile ) || true !== $profile ) {
			return new WP_Error( 'stockland_agent_bridge_inactive_profile', 'An active Stockland ERP profile is required.', array( 'status' => 403 ) );
		}
		// The external bridge is for a specifically scoped service identity, not
		// company-wide Owner, Management or Auditor access.
		if (
			! method_exists( 'Stockland_Authority', 'company_scope' ) ||
			true === Stockland_Authority::company_scope() ||
			! method_exists( 'Stockland_Authority', 'location_ids' )
		) {
			return new WP_Error( 'stockland_agent_bridge_scope_unavailable', 'A branch/location-scoped service profile is required.', array( 'status' => 403 ) );
		}
		$locations = array_values(
			array_unique(
				array_filter(
					array_map( 'intval', (array) Stockland_Authority::location_ids() ),
					static function ( $location_id ) {
						return $location_id > 0;
					}
				)
			)
		);
		if ( empty( $locations ) ) {
			return new WP_Error( 'stockland_agent_bridge_location_required', 'The service profile must have an active assigned location.', array( 'status' => 403 ) );
		}
		if ( class_exists( 'Stockland_Roles' ) && method_exists( 'Stockland_Roles', 'get_profile' ) ) {
			$profile_data = Stockland_Roles::get_profile( get_current_user_id() );
			$primary_location = is_array( $profile_data ) ? absint( $profile_data['branch_location_id'] ?? 0 ) : 0;
			if ( $primary_location > 0 && ! in_array( $primary_location, $locations, true ) ) {
				return new WP_Error( 'stockland_agent_bridge_primary_location_mismatch', 'The profile primary location is outside the active assigned location scope.', array( 'status' => 403 ) );
			}
		}
		return true;
	}

	/** Read existing ERP dashboard data and return a strict aggregate-only shape. */
	public static function read_insights( WP_REST_Request $request ) {
		$period = (string) $request->get_param( 'period' );
		if ( '' === $period ) {
			$period = '7d';
		}
		$params = array( 'period' => $period );
		$location_id = absint( $request->get_param( 'location_id' ) );
		if ( $location_id > 0 ) {
			$params['location_id'] = $location_id;
		}

		// Delegate to the existing 16.2.18 read route so Stockland's current
		// business query, profile checks and location filtering remain canonical.
		$internal = new WP_REST_Request( 'GET', '/stockland/v16/app/dashboard/insights' );
		$internal->set_query_params( $params );
		$response = rest_do_request( $internal );
		if ( is_wp_error( $response ) ) {
			return $response;
		}
		if ( ! ( $response instanceof WP_REST_Response ) ) {
			return new WP_Error( 'stockland_agent_bridge_source_unavailable', 'The existing Stockland dashboard insights could not be read.', array( 'status' => 502 ) );
		}
		if ( $response->get_status() >= 400 ) {
			$source_error = $response->get_data();
			$source_status = (int) $response->get_status();
			$source_code = is_array( $source_error ) && isset( $source_error['code'] ) ? sanitize_key( $source_error['code'] ) : 'stockland_agent_bridge_source_rejected';
			$source_message = is_array( $source_error ) && isset( $source_error['message'] ) ? sanitize_text_field( $source_error['message'] ) : 'The existing Stockland dashboard denied this request.';
			return new WP_Error( $source_code, $source_message, array( 'status' => $source_status ) );
		}
		// Deliberately omit recent_sales and all row-level identifiers from the signed bridge response.
		$data = $response->get_data();
		if ( ! is_array( $data ) ) {
			return new WP_Error( 'stockland_agent_bridge_invalid_source', 'The existing Stockland dashboard returned an invalid response.', array( 'status' => 502 ) );
		}

		$trend = self::normalize_trend( $data['trend'] ?? null );
		$categories = self::normalize_categories( $data['categories'] ?? null );
		$branches = self::normalize_branches( $data['branches'] ?? null );
		$range = self::normalize_range( $data['range'] ?? null );
		if ( false === $trend || false === $categories || false === $branches || false === $range ) {
			return new WP_Error( 'stockland_agent_bridge_invalid_aggregates', 'The existing dashboard aggregates did not match the read-only bridge contract.', array( 'status' => 502 ) );
		}

		$source = 'CLOSED_RETAIL_SALES_ONLY';
		return rest_ensure_response(
			array(
				'agent_contract' => array(
					'version' => 1,
					'mode'    => 'READ_ONLY_AGGREGATES',
					'source'  => $source,
				),
				'trend'        => $trend,
				'categories'   => $categories,
				'branches'     => $branches,
				'range'        => $range,
				'filters'      => array(
					'period'      => $period,
					'location_id' => $location_id,
				),
				'source'       => $source,
				'generated_at' => current_time( 'c' ),
			)
		);
	}

	/** Validate the exact Worker-to-WordPress HMAC canonical request. */
	private static function verify_signature( WP_REST_Request $request ) {
		$secret = self::bridge_secret();
		if ( strlen( $secret ) < 32 || 'GET' !== strtoupper( $request->get_method() ) || '' !== (string) $request->get_body() ) {
			return false;
		}
		$timestamp = (string) $request->get_header( 'x-stockland-timestamp' );
		$nonce = (string) $request->get_header( 'x-stockland-nonce' );
		$idempotency_key = (string) $request->get_header( 'x-stockland-idempotency-key' );
		$signature = strtolower( (string) $request->get_header( 'x-stockland-signature' ) );
		if ( ! preg_match( '/^[0-9]{10}$/', $timestamp ) || abs( time() - (int) $timestamp ) > self::MAX_CLOCK_SKEW ) {
			return false;
		}
		if ( ! preg_match( '/^[A-Za-z0-9_-]{16,128}$/', $nonce ) ||
			! preg_match( '/^[A-Za-z0-9._:-]{8,128}$/', $idempotency_key ) ||
			! preg_match( '/^[a-f0-9]{64}$/', $signature ) ) {
			return false;
		}
		$uri = isset( $_SERVER['REQUEST_URI'] ) ? (string) wp_unslash( $_SERVER['REQUEST_URI'] ) : '';
		$actual_path = wp_parse_url( $uri, PHP_URL_PATH );
		$expected_path = wp_parse_url( trailingslashit( rest_url( 'stockland/v16/agent/insights' ) ), PHP_URL_PATH );
		if ( ! is_string( $actual_path ) || ! is_string( $expected_path ) || $actual_path !== $expected_path ) {
			return false;
		}
		$raw_query = wp_parse_url( $uri, PHP_URL_QUERY );
		$canonical_query = self::canonical_query( is_string( $raw_query ) ? $raw_query : '' );
		if ( false === $canonical_query ) {
			return false;
		}
		$query_params = $request->get_query_params();
		$allowed_query_keys = array( 'location_id', 'period' );
		$actual_query_keys = array_keys( $query_params );
		sort( $actual_query_keys, SORT_STRING );
		if ( array_diff( $actual_query_keys, $allowed_query_keys ) ) {
			return false;
		}
		$body_hash = hash( 'sha256', '' );
		$canonical = implode(
			"\n",
			array(
				'GET',
				$actual_path,
				$canonical_query,
				$timestamp,
				$nonce,
				$idempotency_key,
				$body_hash,
			)
		);
		$expected_signature = hash_hmac( 'sha256', $canonical, $secret );
		if ( ! hash_equals( $expected_signature, $signature ) ) {
			return false;
		}

		if ( ! self::consume_nonce( $nonce ) ) {
			return new WP_Error( 'stockland_agent_bridge_replay', 'The signed request nonce has already been used.', array( 'status' => 409 ) );
		}
		return true;
	}

	/** Worker uses URLSearchParams + RFC3986 encoding and sorted query keys. */
	private static function canonical_query( $raw_query ) {
		if ( '' === $raw_query ) {
			return '';
		}
		$entries = array();
		$seen = array();
		foreach ( explode( '&', $raw_query ) as $part ) {
			if ( '' === $part ) {
				return false;
			}
			$pair = explode( '=', $part, 2 );
			$key = urldecode( $pair[0] );
			$value = isset( $pair[1] ) ? urldecode( $pair[1] ) : '';
			if ( '' === $key || isset( $seen[ $key ] ) ) {
				return false;
			}
			$seen[ $key ] = true;
			$entries[ $key ] = rawurlencode( $key ) . '=' . rawurlencode( $value );
		}
		ksort( $entries, SORT_STRING );
		return implode( '&', array_values( $entries ) );
	}

	/** Atomic one-use nonce record plus bounded expiry cleanup. */
	private static function consume_nonce( $nonce ) {
		global $wpdb;
		$now = time();
		self::cleanup_expired_nonces( $now );
		$option_name = self::NONCE_PREFIX . hash( 'sha256', $nonce );
		return add_option( $option_name, $now + self::NONCE_TTL, '', false );
	}

	/** Delete at most 100 expired service-nonce records on each accepted request. */
	private static function cleanup_expired_nonces( $now ) {
		global $wpdb;
		$like = $wpdb->esc_like( self::NONCE_PREFIX ) . '%';
		$expired = $wpdb->get_col(
			$wpdb->prepare(
				'SELECT option_name FROM %i WHERE option_name LIKE %s AND CAST(option_value AS UNSIGNED) < %d ORDER BY option_id ASC LIMIT %d',
				$wpdb->options,
				$like,
				$now,
				self::NONCE_CLEANUP_LIMIT
			)
		);
		foreach ( (array) $expired as $option_name ) {
			delete_option( $option_name );
		}
	}

	/** Resolve the Owner-configured HMAC secret without persisting it. */
	private static function bridge_secret() {
		if ( defined( 'STOCKLAND_AGENT_BRIDGE_SECRET' ) ) {
			return trim( (string) STOCKLAND_AGENT_BRIDGE_SECRET );
		}
		$value = getenv( 'STOCKLAND_AGENT_BRIDGE_SECRET' );
		return is_string( $value ) ? trim( $value ) : '';
	}

	/** Return only validated daily aggregate trend points. */
	private static function normalize_trend( $rows ) {
		if ( ! is_array( $rows ) || count( $rows ) > 31 ) {
			return false;
		}
		$result = array();
		foreach ( $rows as $row ) {
			if ( ! is_array( $row ) || ! isset( $row['date'], $row['sales'] ) ||
				! is_string( $row['date'] ) || ! preg_match( '/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/', $row['date'] ) ||
				! is_numeric( $row['sales'] ) || ! is_finite( (float) $row['sales'] ) ) {
				return false;
			}
			$result[] = array( 'date' => $row['date'], 'sales' => (float) $row['sales'] );
		}
		return $result;
	}

	/** Return only top-level category totals. */
	private static function normalize_categories( $rows ) {
		if ( ! is_array( $rows ) || count( $rows ) > 8 ) {
			return false;
		}
		$result = array();
		foreach ( $rows as $row ) {
			if ( ! is_array( $row ) || ! isset( $row['category'], $row['sales'] ) ||
				! is_string( $row['category'] ) || strlen( $row['category'] ) > 120 ||
				! is_numeric( $row['sales'] ) || ! is_finite( (float) $row['sales'] ) ) {
				return false;
			}
			$result[] = array( 'category' => $row['category'], 'sales' => (float) $row['sales'] );
		}
		return $result;
	}

	/** Return only location-level branch aggregates. */
	private static function normalize_branches( $rows ) {
		if ( ! is_array( $rows ) || count( $rows ) > 12 ) {
			return false;
		}
		$result = array();
		foreach ( $rows as $row ) {
			if ( ! is_array( $row ) || ! isset( $row['location_id'], $row['location_name'], $row['sales'] ) ||
				! is_numeric( $row['location_id'] ) || (int) $row['location_id'] < 1 ||
				! is_string( $row['location_name'] ) || strlen( $row['location_name'] ) > 120 ||
				! is_numeric( $row['sales'] ) || ! is_finite( (float) $row['sales'] ) ) {
				return false;
			}
			$result[] = array(
				'location_id'   => (int) $row['location_id'],
				'location_name' => $row['location_name'],
				'sales'         => (float) $row['sales'],
			);
		}
		return $result;
	}

	/** Return only the three date-boundary fields understood by the Worker. */
	private static function normalize_range( $range ) {
		if ( ! is_array( $range ) || ! isset( $range['from'], $range['to'], $range['month_from'] ) ) {
			return false;
		}
		foreach ( array( 'from', 'to', 'month_from' ) as $key ) {
			if ( ! is_string( $range[ $key ] ) || ! preg_match( '/^[0-9]{4}-[0-9]{2}-[0-9]{2}$/', $range[ $key ] ) ) {
				return false;
			}
		}
		return array(
			'from'       => $range['from'],
			'to'         => $range['to'],
			'month_from' => $range['month_from'],
		);
	}
}

add_action( 'rest_api_init', array( 'Stockland_Agent_Readonly_Bridge', 'register_routes' ), 30 );

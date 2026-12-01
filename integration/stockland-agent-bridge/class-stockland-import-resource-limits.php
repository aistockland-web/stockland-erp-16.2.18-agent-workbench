<?php
/**
 * Host-adaptive resource limits for the canonical Stockland CSV/XLSX import pipeline.
 *
 * Limits follow the active PHP upload/post/memory configuration, current
 * request memory headroom and administrator filters. This replaces the old
 * fixed 8 MB and 5,000-row import ceilings without disabling ZIP/XML safety.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}
if ( defined( 'STOCKLAND_IMPORT_RESOURCE_LIMITS_LOADED' ) ) {
	return;
}
define( 'STOCKLAND_IMPORT_RESOURCE_LIMITS_LOADED', true );

final class Stockland_Import_Resource_Limits {
	const DEFAULT_MAX_FILE_BYTES = 64 * 1024 * 1024;
	const DEFAULT_MAX_UNCOMPRESSED_BYTES = 512 * 1024 * 1024;
	const DEFAULT_MAX_ROWS = 500000;
	const DEFAULT_RESERVE_BYTES = 24 * 1024 * 1024;

	private static function ini_bytes( $value ) {
		$value = trim( (string) $value );
		if ( '' === $value || '-1' === $value || '0' === $value ) {
			return 0;
		}
		if ( ! preg_match( '/^([0-9]+)\s*([KMG]?)$/i', $value, $m ) ) {
			return 0;
		}
		$factor = 'G' === strtoupper( $m[2] ?? '' ) ? 1024 * 1024 * 1024 : ( 'M' === strtoupper( $m[2] ?? '' ) ? 1024 * 1024 : ( 'K' === strtoupper( $m[2] ?? '' ) ? 1024 : 1 ) );
		return (int) $m[1] * $factor;
	}

	public static function memory_headroom_bytes() {
		$limit = self::ini_bytes( ini_get( 'memory_limit' ) );
		if ( $limit <= 0 ) {
			return PHP_INT_MAX;
		}
		$used = function_exists( 'memory_get_usage' ) ? memory_get_usage( true ) : 0;
		$reserve = max( 8 * 1024 * 1024, (int) apply_filters( 'stockland_import_memory_reserve_bytes', self::DEFAULT_RESERVE_BYTES ) );
		return max( 1 * 1024 * 1024, $limit - $used - $reserve );
	}

	/** Maximum accepted compressed input file for the current host/request. */
	public static function max_file_bytes( $kind = 'general' ) {
		$headroom = self::memory_headroom_bytes();
		$memory_cap = PHP_INT_MAX === $headroom ? self::DEFAULT_MAX_FILE_BYTES : (int) floor( $headroom * 0.35 );
		$post = self::ini_bytes( ini_get( 'post_max_size' ) );
		$upload = self::ini_bytes( ini_get( 'upload_max_filesize' ) );
		$wp = function_exists( 'wp_max_upload_size' ) ? (int) wp_max_upload_size() : 0;
		$post_cap = $post > 0 ? max( 1, $post - 1024 * 1024 ) : 0;
		$configured = (int) apply_filters( 'stockland_import_max_file_bytes', self::DEFAULT_MAX_FILE_BYTES, sanitize_key( (string) $kind ) );
		$candidates = array_filter( array( $configured, $memory_cap, $post_cap, $upload, $wp ), static function ( $value ) { return $value > 0; } );
		return max( 1, min( $candidates ) );
	}

	/** Compressed archive expansion budget; protects XLSX ZIP bombs. */
	public static function max_uncompressed_bytes() {
		$headroom = self::memory_headroom_bytes();
		$memory_cap = PHP_INT_MAX === $headroom ? self::DEFAULT_MAX_UNCOMPRESSED_BYTES : (int) floor( $headroom * 0.65 );
		$configured = (int) apply_filters( 'stockland_import_max_uncompressed_bytes', self::DEFAULT_MAX_UNCOMPRESSED_BYTES );
		return max( 1 * 1024 * 1024, min( $configured, $memory_cap ) );
	}

	public static function max_shared_xml_bytes() {
		$headroom = self::memory_headroom_bytes();
		$memory_cap = PHP_INT_MAX === $headroom ? 64 * 1024 * 1024 : (int) floor( $headroom * 0.20 );
		return max( 1 * 1024 * 1024, min( (int) apply_filters( 'stockland_import_max_shared_xml_bytes', 64 * 1024 * 1024 ), $memory_cap ) );
	}

	public static function max_sheet_xml_bytes() {
		$headroom = self::memory_headroom_bytes();
		$memory_cap = PHP_INT_MAX === $headroom ? 256 * 1024 * 1024 : (int) floor( $headroom * 0.55 );
		return max( 2 * 1024 * 1024, min( (int) apply_filters( 'stockland_import_max_sheet_xml_bytes', 256 * 1024 * 1024 ), $memory_cap ) );
	}

	public static function max_row_xml_bytes() {
		$headroom = self::memory_headroom_bytes();
		$memory_cap = PHP_INT_MAX === $headroom ? 32 * 1024 * 1024 : (int) floor( $headroom * 0.10 );
		return max( 512 * 1024, min( (int) apply_filters( 'stockland_import_max_row_xml_bytes', 32 * 1024 * 1024 ), $memory_cap ) );
	}

	public static function max_shared_strings() {
		$headroom = self::memory_headroom_bytes();
		$memory_cap = PHP_INT_MAX === $headroom ? 1000000 : (int) floor( $headroom / 512 );
		return max( 10000, min( 1000000, (int) apply_filters( 'stockland_import_max_shared_strings', 1000000 ), $memory_cap ) );
	}

	/** Rows are bounded by actual remaining PHP memory, not a fixed small ceiling. */
	public static function max_import_rows() {
		$headroom = self::memory_headroom_bytes();
		$memory_cap = PHP_INT_MAX === $headroom ? self::DEFAULT_MAX_ROWS : (int) floor( $headroom / 16384 );
		$configured = (int) apply_filters( 'stockland_import_max_rows', self::DEFAULT_MAX_ROWS );
		return max( 1000, min( self::DEFAULT_MAX_ROWS, $configured, $memory_cap ) );
	}

	public static function max_physical_row_nodes() {
		return min( self::DEFAULT_MAX_ROWS + 10000, self::max_import_rows() + 10000 );
	}

	/** Dynamic database posting chunk based on available PHP memory and module. */
	public static function commit_chunk( $kind = 'daily_pos' ) {
		$headroom = self::memory_headroom_bytes();
		$memory_cap = PHP_INT_MAX === $headroom ? 5000 : (int) floor( $headroom / 65536 );
		$default = 'product_master' === $kind ? 1000 : 500;
		$filter = 'product_master' === $kind ? 'stockland_import_product_chunk' : 'stockland_import_daily_chunk';
		$configured = (int) apply_filters( $filter, $default );
		return max( 10, min( 10000, $configured, $memory_cap ) );
	}

	public static function diagnostics() {
		return array(
			'max_file_bytes' => self::max_file_bytes(),
			'max_uncompressed_bytes' => self::max_uncompressed_bytes(),
			'max_import_rows' => self::max_import_rows(),
			'max_physical_row_nodes' => self::max_physical_row_nodes(),
			'daily_commit_chunk' => self::commit_chunk( 'daily_pos' ),
			'product_commit_chunk' => self::commit_chunk( 'product_master' ),
			'memory_headroom_bytes' => self::memory_headroom_bytes(),
			'php_upload_max_filesize' => (string) ini_get( 'upload_max_filesize' ),
			'php_post_max_size' => (string) ini_get( 'post_max_size' ),
			'php_memory_limit' => (string) ini_get( 'memory_limit' ),
		);
	}
}

<?php
/**
 * First-party CLI entry point for the Stockland ERP durable queue worker.
 *
 * Run with PHP CLI from any working directory. This script locates the
 * existing WordPress installation, loads the ERP plugin and uses its
 * database-backed queue and domain services. No WP-CLI package is required.
 *
 * Example:
 * php wp-content/plugins/stockland-erp-app/includes/cli/stockland-erp-worker.php --idle-sleep=2
 *
 * @package Stockland_ERP
 */
if ( 'cli' !== PHP_SAPI ) {
	if ( ! headers_sent() ) {
		http_response_code( 404 );
	}
	exit( 1 );
}

if ( ! defined( 'WP_USE_THEMES' ) ) {
	define( 'WP_USE_THEMES', false );
}

$options = array(
	'idle-sleep'  => 2,
	'max-runtime' => 0,
	'max-ticks'   => 0,
);
$limits = array(
	'idle-sleep'  => array( 1, 30 ),
	'max-runtime' => array( 0, 604800 ),
	'max-ticks'   => array( 0, 1000000 ),
);

foreach ( array_slice( $argv, 1 ) as $argument ) {
	if ( ! preg_match( '/^--([a-z-]+)=([0-9]+)$/D', (string) $argument, $matches ) ) {
		fwrite( STDERR, "Unknown worker argument. Use --idle-sleep=N, --max-runtime=N or --max-ticks=N.\n" );
		exit( 2 );
	}
	$name = $matches[1];
	$value = filter_var( $matches[2], FILTER_VALIDATE_INT );
	if ( ! isset( $limits[ $name ] ) || false === $value || $value < $limits[ $name ][0] || $value > $limits[ $name ][1] ) {
		fwrite( STDERR, "Invalid worker argument: " . $name . ".\n" );
		exit( 2 );
	}
	$options[ $name ] = (int) $value;
}

$wordpress_root = getenv( 'STOCKLAND_WP_PATH' );
if ( ! is_string( $wordpress_root ) || '' === trim( $wordpress_root ) ) {
	$directory = __DIR__;
	for ( $depth = 0; $depth < 12; $depth++ ) {
		if ( is_file( $directory . DIRECTORY_SEPARATOR . 'wp-load.php' ) ) {
			$wordpress_root = $directory;
			break;
		}
		$parent = dirname( $directory );
		if ( $parent === $directory ) {
			break;
		}
		$directory = $parent;
	}
}

if ( ! is_string( $wordpress_root ) || ! is_file( rtrim( $wordpress_root, DIRECTORY_SEPARATOR ) . DIRECTORY_SEPARATOR . 'wp-load.php' ) ) {
	fwrite( STDERR, "Cannot locate wp-load.php. Set STOCKLAND_WP_PATH to this ERP installation's WordPress root.\n" );
	exit( 2 );
}

$wordpress_root = realpath( $wordpress_root );
if ( false === $wordpress_root ) {
	fwrite( STDERR, "The configured WordPress installation path is invalid.\n" );
	exit( 2 );
}

$_SERVER['HTTP_HOST'] = $_SERVER['HTTP_HOST'] ?? 'localhost';
$_SERVER['SERVER_NAME'] = $_SERVER['SERVER_NAME'] ?? 'localhost';
$_SERVER['REQUEST_METHOD'] = 'CLI';
$_SERVER['REQUEST_URI'] = '/';
require $wordpress_root . DIRECTORY_SEPARATOR . 'wp-load.php';

if ( ! class_exists( 'Stockland_Server_Automation' ) ) {
	fwrite( STDERR, "Stockland ERP server automation did not load from this WordPress installation.\n" );
	exit( 3 );
}

try {
	$result = Stockland_Server_Automation::cli_worker( array(), $options );
} catch ( Throwable $exception ) {
	fwrite( STDERR, "Stockland ERP worker stopped with an internal error: " . get_class( $exception ) . "\n" );
	exit( 1 );
}

if ( function_exists( 'wp_json_encode' ) ) {
	$summary = wp_json_encode( $result );
} else {
	$summary = json_encode( $result );
}
if ( is_string( $summary ) ) {
	fwrite( STDOUT, $summary . "\n" );
}
$status = is_array( $result ) ? (string) ( $result['status'] ?? '' ) : '';
exit( in_array( $status, array( 'STOPPED', 'MAX_RUNTIME_REACHED', 'MAX_TICKS_REACHED' ), true ) ? 0 : 1 );

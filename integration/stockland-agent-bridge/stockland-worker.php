<?php
/**
 * Stockland ERP same-host supervised PHP CLI worker.
 *
 * Usage:
 *   STOCKLAND_WP_ROOT=/var/www/stockland php stockland-worker.php --once
 *   STOCKLAND_WP_ROOT=/var/www/stockland php stockland-worker.php --daemon
 *
 * This worker loads the existing WordPress/Stockland plugin and executes the
 * durable MySQL queue. It does not use a second database or external provider.
 */
if ( PHP_SAPI !== 'cli' ) {
	fwrite( STDERR, "Stockland worker must run under PHP CLI.\n" );
	exit( 1 );
}

$wp_root = getenv( 'STOCKLAND_WP_ROOT' );
$wp_root = is_string( $wp_root ) ? trim( $wp_root ) : '';
$wp_load = '';
foreach ( $GLOBALS['argv'] as $argument ) {
	if ( 0 === strpos( $argument, '--wp-root=' ) ) {
		$wp_root = substr( $argument, strlen( '--wp-root=' ) );
	}
	if ( 0 === strpos( $argument, '--wp-load=' ) ) {
		$wp_load = substr( $argument, strlen( '--wp-load=' ) );
	}
}
if ( '' === $wp_load ) {
	if ( '' === $wp_root ) {
		$wp_root = dirname( __DIR__, 5 );
	}
	$wp_load = rtrim( $wp_root, '/\\' ) . '/wp-load.php';
}
$wp_load_real = realpath( $wp_load );
if ( false === $wp_load_real || ! is_file( $wp_load_real ) || ! is_readable( $wp_load_real ) ) {
	fwrite( STDERR, "Stockland worker cannot locate the configured WordPress wp-load.php. Set STOCKLAND_WP_ROOT.\n" );
	exit( 2 );
}

$memory_limit = getenv( 'STOCKLAND_WORKER_MEMORY_LIMIT' );
$memory_limit = is_string( $memory_limit ) && '' !== trim( $memory_limit ) ? trim( $memory_limit ) : '-1';
if ( function_exists( 'ini_set' ) ) {
	@ini_set( 'memory_limit', $memory_limit );
}
if ( function_exists( 'set_time_limit' ) ) {
	@set_time_limit( 0 );
}
if ( ! defined( 'WP_USE_THEMES' ) ) {
	define( 'WP_USE_THEMES', false );
}
// Avoid the ordinary init fallback in this dedicated worker process.
// The loop below runs the durable queue explicitly and records its heartbeat.
if ( ! defined( 'STOCKLAND_SUPERVISED_WORKER' ) ) {
	define( 'STOCKLAND_SUPERVISED_WORKER', true );
}
require_once $wp_load_real;

if ( ! class_exists( 'Stockland_Server_Automation' ) ) {
	fwrite( STDERR, "Stockland Server Automation did not load. Confirm the integrated 16.2.18 plugin is active.\n" );
	exit( 3 );
}

$daemon = in_array( '--daemon', $GLOBALS['argv'], true );
$poll_seconds = (int) ( getenv( 'STOCKLAND_WORKER_POLL_SECONDS' ) ?: 5 );
$poll_seconds = max( 1, min( 60, $poll_seconds ) );
$emit = static function ( $state ) {
	if ( ! is_array( $state ) ) {
		return;
	}
	$queue = isset( $state['queue'] ) && is_array( $state['queue'] ) ? $state['queue'] : array();
	if ( empty( $queue['processed'] ) && 'FAILED' !== ( $state['status'] ?? '' ) && 'LOCKED' !== ( $state['status'] ?? '' ) ) {
		return;
	}
	$line = array(
		'time_gmt' => gmdate( 'c' ),
		'status' => (string) ( $state['status'] ?? 'UNKNOWN' ),
		'trigger' => (string) ( $state['trigger'] ?? 'SUPERVISED_PHP_CLI_WORKER' ),
		'queue' => $queue,
		'error_code' => (string) ( $state['error_code'] ?? '' ),
	);
	fwrite( STDOUT, wp_json_encode( $line ) . PHP_EOL );
	if ( function_exists( 'flush' ) ) {
		flush();
	}
};

if ( ! $daemon ) {
	$emit( Stockland_Server_Automation::run_tick( 'SUPERVISED_PHP_CLI_WORKER', true ) );
	exit( 0 );
}

if (
	! function_exists( 'pcntl_async_signals' )
	|| ! function_exists( 'pcntl_signal' )
	|| ! defined( 'SIGTERM' )
	|| ! defined( 'SIGINT' )
) {
	fwrite( STDERR, "Stockland daemon worker requires PHP CLI pcntl signal support for graceful systemd shutdown.\n" );
	exit( 4 );
}

$shutdown_requested = false;
$shutdown_signal = 0;
pcntl_async_signals( true );
$handle_shutdown = static function ( $signal ) use ( &$shutdown_requested, &$shutdown_signal ) {
	$shutdown_requested = true;
	$shutdown_signal = (int) $signal;
};
pcntl_signal( SIGTERM, $handle_shutdown );
pcntl_signal( SIGINT, $handle_shutdown );

while ( ! $shutdown_requested ) {
	try {
		$state = Stockland_Server_Automation::run_tick( 'SUPERVISED_PHP_CLI_WORKER', true );
		$emit( $state );
	} catch ( Throwable $error ) {
		fwrite( STDERR, wp_json_encode( array( 'time_gmt' => gmdate( 'c' ), 'status' => 'FAILED', 'error_code' => sanitize_key( get_class( $error ) ) ) ) . PHP_EOL );
	}
	if ( ! $shutdown_requested ) {
		sleep( $poll_seconds );
	}
}

fwrite(
	STDOUT,
	wp_json_encode(
		array(
			'time_gmt' => gmdate( 'c' ),
			'status' => 'STOPPED',
			'trigger' => 'SUPERVISED_PHP_CLI_WORKER',
			'signal' => SIGTERM === $shutdown_signal ? 'SIGTERM' : 'SIGINT',
		)
	) . PHP_EOL
);
if ( function_exists( 'flush' ) ) {
	flush();
}

<?php
/**
 * Stock availability is serialized per location across business dates: while one connection holds the lock for
 * a location on one date, a second connection cannot take the lock for the same location on another date, but
 * can for a different location. Disposable site only.
 */
if ( ! defined( 'ABSPATH' ) || ! class_exists( 'Stockland_DB' ) ) {
	fwrite( STDERR, "FAIL: run with wp eval-file on the installed ERP.\n" );
	exit( 1 );
}
$failed = 0;
$check  = static function ( $label, $ok, $detail = '' ) use ( &$failed ) {
	echo ( $ok ? 'PASS ' : 'FAIL ' ) . $label . ( $detail ? ' — ' . $detail : '' ) . PHP_EOL;
	if ( ! $ok ) { ++$failed; }
};
$host = DB_HOST; $port = null; $socket = null;
if ( false !== strpos( $host, ':' ) ) { list( $host, $extra ) = explode( ':', $host, 2 ); if ( ctype_digit( $extra ) ) { $port = (int) $extra; } else { $socket = $extra; } }
$other = @new mysqli( $host, DB_USER, DB_PASSWORD, DB_NAME, $port ?: 3306, $socket );
$check( 'L0 second database connection opened', ! $other->connect_errno, (string) $other->connect_error );
$try = static function ( $name ) use ( $other ) {
	$stmt = $other->prepare( 'SELECT GET_LOCK(?,0)' );
	$stmt->bind_param( 's', $name );
	$stmt->execute();
	$stmt->bind_result( $got );
	$stmt->fetch();
	$stmt->close();
	if ( '1' === (string) $got ) {
		$rel = $other->prepare( 'SELECT RELEASE_LOCK(?)' );
		$rel->bind_param( 's', $name );
		$rel->execute();
		$rel->close();
	}
	return '1' === (string) $got;
};
$stock_name = static function ( $loc ) { return 'stockland_' . substr( hash( 'sha256', sanitize_key( 'stock_' . (int) $loc ) ), 0, 48 ); };

$lock = Stockland_DB::acquire_day_lock( 7001, '2026-03-01', 2 );
$check( 'L1 day lock acquired', ! empty( $lock['ok'] ) );
$check( 'L2 the same location on ANOTHER date is blocked (stock lock held)', false === $try( $stock_name( 7001 ) ) );
$check( 'L3 a different location is not blocked', true === $try( $stock_name( 7002 ) ) );
Stockland_DB::release_day_lock( $lock );
$check( 'L4 the stock lock is released with the day lock', true === $try( $stock_name( 7001 ) ) );

$multi = Stockland_DB::acquire_location_locks( array( 7003, 7002 ), '2026-03-02', 2 );
$check( 'L5 multi-location locks acquired in order', ! empty( $multi['ok'] ) && 2 === count( $multi['locks'] ) );
$check( 'L6 both locations are held', false === $try( $stock_name( 7002 ) ) && false === $try( $stock_name( 7003 ) ) );
Stockland_DB::release_day_locks( $multi['locks'] );
$check( 'L7 all locks released', true === $try( $stock_name( 7002 ) ) && true === $try( $stock_name( 7003 ) ) );
echo $failed ? "FAILED $failed\n" : "PASS: stock lock integration complete\n";
if ( $failed ) {
	exit( 1 );
}

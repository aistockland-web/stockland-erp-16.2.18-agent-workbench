<?php
/**
 * Durable Stockland automation queue integration test.
 *
 * Runs only in the disposable WordPress installation after the 16.2.18
 * integrated plugin has been activated. Uses synthetic metadata-only handlers.
 *
 * @package Stockland_ERP_QA
 */

if ( ! defined( 'ABSPATH' ) || ! class_exists( 'Stockland_Server_Automation' ) ) {
	fwrite( STDERR, "FAIL: WordPress and the Stockland automation component must be loaded." . PHP_EOL );
	exit( 1 );
}

function stockland_queue_assert( $condition, $message ) {
	if ( ! $condition ) {
		fwrite( STDERR, 'FAIL: ' . $message . PHP_EOL );
		exit( 1 );
	}
	echo 'PASS: ' . $message . PHP_EOL;
}

global $wpdb;
$processed = 0;
$retry_calls = 0;

add_filter(
	'stockland_server_automation_task_handlers',
	static function ( $handlers ) use ( &$processed, &$retry_calls ) {
		$handlers['qa_queue_increment'] = static function ( $payload, $context ) use ( &$processed ) {
			++$processed;
			return array(
				'processed' => true,
				'fixture_id' => absint( $payload['fixture_id'] ?? 0 ),
				'attempt' => absint( $context['attempt'] ?? 0 ),
			);
		};
		$handlers['qa_queue_retry_once'] = static function ( $payload, $context ) use ( &$retry_calls ) {
			++$retry_calls;
			if ( 1 === $retry_calls ) {
				return new WP_Error( 'qa_transient_failure', 'Synthetic transient failure.' );
			}
			return array( 'processed' => true, 'attempt' => absint( $context['attempt'] ?? 0 ) );
		};
		return $handlers;
	}
);

$job = Stockland_Server_Automation::enqueue_task(
	'qa_queue_increment',
	array( 'fixture_id' => 16218 ),
	'stockland-qa-idempotency-key-16218',
	3,
	0
);
stockland_queue_assert( is_array( $job ) && ! empty( $job['job_id'] ) && 'QUEUED' === $job['status'], 'queue persists a new synthetic job' );

$duplicate = Stockland_Server_Automation::enqueue_task(
	'qa_queue_increment',
	array( 'fixture_id' => 16218 ),
	'stockland-qa-idempotency-key-16218',
	3,
	0
);
stockland_queue_assert( is_array( $duplicate ) && ! empty( $duplicate['duplicate'] ) && $duplicate['job_id'] === $job['job_id'], 'idempotency key returns the same job instead of inserting a duplicate' );

$first_tick = Stockland_Server_Automation::run_tick( 'DISPOSABLE_QUEUE_QA' );
stockland_queue_assert( 'COMPLETED' === ( $first_tick['status'] ?? '' ) || 'YIELDED' === ( $first_tick['status'] ?? '' ), 'worker executes a bounded queue tick' );
stockland_queue_assert( 1 === $processed, 'idempotent job invokes its handler exactly once' );

$table = $wpdb->prefix . 'stockland_agent_jobs';
$stored = $wpdb->get_row(
	$wpdb->prepare( "SELECT status,attempts,result_json FROM {$table} WHERE job_id=%s LIMIT 1", $job['job_id'] ),
	ARRAY_A
);
stockland_queue_assert( is_array( $stored ) && 'COMPLETE' === $stored['status'] && 1 === (int) $stored['attempts'], 'successful job persists COMPLETE state, attempt count and result' );

$retry_job = Stockland_Server_Automation::enqueue_task(
	'qa_queue_retry_once',
	array( 'fixture_id' => 16219 ),
	'stockland-qa-retry-idempotency-key-16219',
	3,
	0
);
stockland_queue_assert( is_array( $retry_job ) && ! empty( $retry_job['job_id'] ), 'retry fixture job is persisted' );

Stockland_Server_Automation::run_tick( 'DISPOSABLE_QUEUE_RETRY_QA' );
$retry_row = $wpdb->get_row(
	$wpdb->prepare( "SELECT status,attempts FROM {$table} WHERE job_id=%s LIMIT 1", $retry_job['job_id'] ),
	ARRAY_A
);
stockland_queue_assert( is_array( $retry_row ) && 'RETRY' === $retry_row['status'] && 1 === (int) $retry_row['attempts'], 'transient handler failure transitions to RETRY' );

$wpdb->update(
	$table,
	array( 'run_after_gmt' => gmdate( 'Y-m-d H:i:s', time() - 1 ) ),
	array( 'job_id' => $retry_job['job_id'], 'status' => 'RETRY' ),
	array( '%s' ),
	array( '%s', '%s' )
);
Stockland_Server_Automation::run_tick( 'DISPOSABLE_QUEUE_RETRY_QA', true );
$retry_row = $wpdb->get_row(
	$wpdb->prepare( "SELECT status,attempts,result_json FROM {$table} WHERE job_id=%s LIMIT 1", $retry_job['job_id'] ),
	ARRAY_A
);
stockland_queue_assert( is_array( $retry_row ) && 'COMPLETE' === $retry_row['status'] && 2 === (int) $retry_row['attempts'], 'retry succeeds on the next attempt without creating a second job' );

wp_schedule_single_event( time() + 60, Stockland_Server_Automation::CRON_HOOK );
Stockland_Server_Automation::remove_legacy_scheduled_event();
stockland_queue_assert( false === wp_next_scheduled( Stockland_Server_Automation::CRON_HOOK ), 'legacy recurring/single cron events are removed and the ERP does not register a timer' );
$runtime_status = Stockland_Server_Automation::read_status();
stockland_queue_assert( 'REQUEST_DRIVEN_DUE_WORK_QUEUE' === ( $runtime_status['scheduler']['mode'] ?? '' ), 'runtime status describes the request-driven due-work queue' );
stockland_queue_assert( false === ( $runtime_status['scheduler']['external_scheduler_required'] ?? true ), 'external scheduler is optional and not required' );
stockland_queue_assert( true === ( $runtime_status['scheduler']['waits_for_next_request_when_idle'] ?? false ), 'idle work waits for the next legitimate request' );

if ( ! defined( 'STOCKLAND_AUTOMATION_TRIGGER_SECRET' ) ) {
	define( 'STOCKLAND_AUTOMATION_TRIGGER_SECRET', 'stockland-disposable-trigger-secret-16218-qa-only-2026' );
}
$trigger_body = wp_json_encode( array( 'source' => 'disposable-qa' ) );
$trigger_timestamp = (string) time();
$trigger_nonce = wp_generate_password( 32, false, false );
$trigger_signature = hash_hmac( 'sha256', $trigger_timestamp . "\n" . $trigger_nonce . "\n" . $trigger_body, STOCKLAND_AUTOMATION_TRIGGER_SECRET );
$trigger_request = new WP_REST_Request( 'POST', '/stockland/v16/system/server-automation/trigger' );
$trigger_request->set_body( $trigger_body );
$trigger_request->set_header( 'x-stockland-timestamp', $trigger_timestamp );
$trigger_request->set_header( 'x-stockland-nonce', $trigger_nonce );
$trigger_request->set_header( 'x-stockland-signature', $trigger_signature );
$trigger_first = Stockland_Server_Automation::verify_signed_trigger( $trigger_request );
stockland_queue_assert( true === $trigger_first, 'valid signed external trigger passes HMAC and timestamp verification' );
$trigger_replay = Stockland_Server_Automation::verify_signed_trigger( $trigger_request );
stockland_queue_assert( is_wp_error( $trigger_replay ) && 'stockland_automation_trigger_replayed' === $trigger_replay->get_error_code(), 'replayed signed trigger nonce is rejected by persistent MySQL protection' );
stockland_queue_assert( 2 === $retry_calls, 'retry handler runs exactly twice across one failed and one successful attempt' );

$unknown = Stockland_Server_Automation::enqueue_task(
	'qa_handler_that_is_not_registered',
	array( 'fixture_id' => 1 ),
	'stockland-qa-unknown-handler',
	1,
	0
);
stockland_queue_assert( is_wp_error( $unknown ) && 'stockland_automation_handler_unregistered' === $unknown->get_error_code(), 'unregistered arbitrary task handlers are rejected' );

echo "STOCKLAND DURABLE AUTOMATION QUEUE E2E PASS" . PHP_EOL;

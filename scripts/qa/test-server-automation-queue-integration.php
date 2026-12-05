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
update_option( Stockland_Server_Automation::QUEUE_SCHEMA_OPTION, '1.0.0', false );
$schema_before = Stockland_Server_Automation::ensure_queue_schema();
stockland_queue_assert( true === $schema_before && '1.1.0' === get_option( Stockland_Server_Automation::QUEUE_SCHEMA_OPTION ), 'existing 1.0.0 queue schema upgrades additively to 1.1.0 before request processing' );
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

$unsafe_payload = Stockland_Server_Automation::enqueue_task( 'qa_queue_increment', array( 'fixture_id' => 16217, 'employee_email' => 'synthetic@example.invalid', 'amount' => 123 ), 'stockland-qa-unsafe-payload-16217', 1, 0 );
stockland_queue_assert( is_wp_error( $unsafe_payload ) && 'stockland_automation_payload_invalid' === $unsafe_payload->get_error_code(), 'queue rejects personal and financial fields before persisting a task' );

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
$stored_result = json_decode( (string) $stored['result_json'], true );
stockland_queue_assert( is_array( $stored_result ) && true === ( $stored_result['processed'] ?? false ) && 16218 === (int) ( $stored_result['fixture_id'] ?? 0 ), 'successful queue result persists only bounded synthetic metadata' );

$wpdb->update( $table, array( 'completed_at_gmt' => gmdate( 'Y-m-d H:i:s', time() - ( 31 * DAY_IN_SECONDS ) ), 'payload_json' => '{"fixture_id":16218}', 'result_json' => '{"processed":true}', 'last_error' => 'SYNTHETIC_OLD_ERROR' ), array( 'job_id' => $job['job_id'] ), array( '%s', '%s', '%s', '%s' ), array( '%s' ) );
$purge_method = new ReflectionMethod( 'Stockland_Server_Automation', 'purge_terminal_payloads' );
$purge_method->setAccessible( true );
$purge_method->invoke( null );
$purged = $wpdb->get_row( $wpdb->prepare( "SELECT status,payload_json,result_json,last_error,idempotency_key FROM {$table} WHERE job_id=%s LIMIT 1", $job['job_id'] ), ARRAY_A );
stockland_queue_assert( is_array( $purged ) && 'COMPLETE' === $purged['status'] && null === $purged['payload_json'] && null === $purged['result_json'] && null === $purged['last_error'], 'old terminal job payload/result/error are purged after retention while terminal state remains' );
stockland_queue_assert( ! empty( $purged['idempotency_key'] ), 'terminal row keeps its unique idempotency tombstone after payload purge' );
$old_duplicate = Stockland_Server_Automation::enqueue_task( 'qa_queue_increment', array( 'fixture_id' => 16218 ), 'stockland-qa-idempotency-key-16218', 3, 0 );
stockland_queue_assert( is_array( $old_duplicate ) && ! empty( $old_duplicate['duplicate'] ) && $old_duplicate['job_id'] === $job['job_id'], 'replayed old idempotency key resolves to its retained tombstone instead of creating a second task' );

// Simulate an old worker whose lease expires, then prove a new lease owner wins.
$stale_fixture = Stockland_Server_Automation::enqueue_task(
	'qa_queue_increment',
	array( 'fixture_id' => 16220 ),
	'stockland-qa-lease-recovery-16220',
	3,
	0
);
stockland_queue_assert( is_array( $stale_fixture ) && ! empty( $stale_fixture['job_id'] ), 'lease-recovery fixture job is persisted' );
$old_token = wp_generate_uuid4();
$wpdb->update(
	$table,
	array(
		'status' => 'RUNNING',
		'attempts' => 1,
		'lease_token' => $old_token,
		'lease_expires_gmt' => gmdate( 'Y-m-d H:i:s', time() - 2 ),
	),
	array( 'job_id' => $stale_fixture['job_id'], 'status' => 'QUEUED' ),
	array( '%s', '%d', '%s', '%s' ),
	array( '%s', '%s' )
);
$claim_method = new ReflectionMethod( 'Stockland_Server_Automation', 'claim_job' );
$claim_method->setAccessible( true );
$new_owner = $claim_method->invoke( null );
stockland_queue_assert( is_array( $new_owner ) && $new_owner['job_id'] === $stale_fixture['job_id'] && $new_owner['lease_token'] !== $old_token, 'expired lease is atomically reclaimed under a new worker token' );
$second_claim = $claim_method->invoke( null );
stockland_queue_assert( false === $second_claim, 'a currently leased job cannot be claimed a second time before its new lease expires' );
$finish_method = new ReflectionMethod( 'Stockland_Server_Automation', 'finish_job' );
$finish_method->setAccessible( true );
$old_worker = array(
	'job_id' => $stale_fixture['job_id'],
	'lease_token' => $old_token,
	'attempts' => 1,
	'max_attempts' => 3,
);
$old_finish = $finish_method->invoke( null, $old_worker, true, array( 'processed' => true, 'fixture_id' => 16220 ), '' );
stockland_queue_assert( 'STALE_LEASE' === $old_finish, 'former lease owner cannot persist a completion after its lease is replaced' );
$current_owner = $wpdb->get_row(
	$wpdb->prepare( "SELECT status,lease_token FROM {$table} WHERE job_id=%s LIMIT 1", $stale_fixture['job_id'] ),
	ARRAY_A
);
stockland_queue_assert( is_array( $current_owner ) && 'RUNNING' === $current_owner['status'] && $current_owner['lease_token'] === $new_owner['lease_token'], 'stale completion leaves the current worker lease intact' );
$new_finish = $finish_method->invoke( null, $new_owner, true, array( 'processed' => true, 'fixture_id' => 16220 ), '' );
stockland_queue_assert( 'COMPLETE' === $new_finish, 'current lease owner can finish the reclaimed job successfully' );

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
Stockland_Server_Automation::run_tick( 'DISPOSABLE_QUEUE_RETRY_QA' );
$retry_row = $wpdb->get_row(
	$wpdb->prepare( "SELECT status,attempts,result_json FROM {$table} WHERE job_id=%s LIMIT 1", $retry_job['job_id'] ),
	ARRAY_A
);
stockland_queue_assert( is_array( $retry_row ) && 'COMPLETE' === $retry_row['status'] && 2 === (int) $retry_row['attempts'], 'retry succeeds on the next attempt without creating a second job' );

wp_schedule_single_event( time() + 60, Stockland_Server_Automation::CRON_HOOK );
Stockland_Server_Automation::remove_legacy_scheduled_event();
stockland_queue_assert( false === wp_next_scheduled( Stockland_Server_Automation::CRON_HOOK ), 'legacy recurring/single cron events are removed and the ERP does not register a timer' );
$runtime_response = Stockland_Server_Automation::read_status();
$runtime_status = is_object( $runtime_response ) && method_exists( $runtime_response, 'get_data' ) ? $runtime_response->get_data() : $runtime_response;
stockland_queue_assert( 'ERP_OWNED_DURABLE_MYSQL_QUEUE' === ( $runtime_status['scheduler']['mode'] ?? '' ), 'runtime status describes the ERP-owned durable queue' );
stockland_queue_assert( true === ( $runtime_status['scheduler']['first_party_supervised_worker_available'] ?? false ), 'runtime status exposes the first-party worker' );
stockland_queue_assert( false === ( $runtime_status['scheduler']['external_scheduler_required'] ?? true ), 'no external scheduler is required' );
stockland_queue_assert( true === ( $runtime_status['scheduler']['waits_for_next_request_when_no_worker_is_running'] ?? false ), 'request tick remains the fallback when the worker is stopped' );
stockland_queue_assert( 'php wp-content/plugins/stockland-erp-app/includes/cli/stockland-erp-worker.php --idle-sleep=2' === ( $runtime_status['scheduler']['first_party_php_cli_worker_command'] ?? '' ), 'runtime status describes the direct PHP worker entry point' );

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

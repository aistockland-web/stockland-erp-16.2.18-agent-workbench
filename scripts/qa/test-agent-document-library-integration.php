<?php
/**
 * Disposable end-to-end checks for encrypted private document storage, indexing,
 * role-scoped retrieval, explicit Owner sharing and deletion.
 *
 * @package Stockland_ERP_QA
 */
if (
	! defined( 'ABSPATH' ) ||
	! class_exists( 'Stockland_Agent_Document_Library' ) ||
	! class_exists( 'Stockland_Server_Automation' ) ||
	! class_exists( 'Stockland_Authority' )
) {
	fwrite( STDERR, "FAIL: WordPress and private document services must be loaded.\n" );
	exit( 1 );
}
if ( 'yes' !== (string) getenv( 'STOCKLAND_DISPOSABLE_SITE' ) ) {
	fwrite( STDERR, "FAIL: document-library integration tests are restricted to a disposable site.\n" );
	exit( 1 );
}
$assert = static function ( $condition, $message ) {
	if ( ! $condition ) {
		fwrite( STDERR, 'FAIL: ' . $message . PHP_EOL );
		exit( 1 );
	}
	echo 'PASS: ' . $message . PHP_EOL;
};

global $wpdb;
$users_table = Stockland_DB::table( 'users' );
$owner_id = (int) Stockland_DB::read_var(
	$wpdb->prepare( "SELECT wp_user_id FROM %i WHERE role='owner' AND is_active=1 ORDER BY id DESC LIMIT 1", $users_table )
);
if ( ! $owner_id ) {
	$admins = get_users( array( 'role' => 'administrator', 'number' => 1, 'fields' => 'ID' ) );
	$owner_id = ! empty( $admins ) ? absint( $admins[0] ) : 0;
}
$assert( $owner_id > 0 && Stockland_Authority::is_owner( $owner_id ), 'synthetic Stockland Owner account is available' );
$assert( true === Stockland_Agent_Document_Library::ensure_schema(), 'private document metadata, chunk and access-grant tables are ready' );

$root = Stockland_Agent_Document_Library::storage_root();
$assert( ! is_wp_error( $root ), 'private document storage resolves to a writable path outside the web root' );
$web_root = isset( $_SERVER['DOCUMENT_ROOT'] ) ? realpath( (string) $_SERVER['DOCUMENT_ROOT'] ) : realpath( ABSPATH );
$real_root = realpath( $root );
$assert( false !== $real_root && false !== $web_root && 0 !== strpos( $real_root . DIRECTORY_SEPARATOR, rtrim( $web_root, DIRECTORY_SEPARATOR ) . DIRECTORY_SEPARATOR ), 'private storage is not reachable beneath the web document root' );

$plain = "StocklandDocumentIndexContract This synthetic note is for private document retrieval testing only. It contains no employee, payroll, customer or live business data.\n";
$temp_source = tempnam( sys_get_temp_dir(), 'stockland-document-qa-' );
$assert( false !== $temp_source && false !== file_put_contents( $temp_source, $plain ), 'synthetic text document fixture is created' );

$document = Stockland_Agent_Document_Library::store_file( $temp_source, 'stockland-document-qa.txt', $owner_id, false );
$assert( is_array( $document ) && ! empty( $document['id'] ), 'text document is stored under a stable private document ID' );
$row = Stockland_Agent_Document_Library::get_for_user( $document['id'], $owner_id );
$assert( is_array( $row ) && 'STORED' === $row['status'], 'stored document metadata is private to the owner before indexing' );
$cipher_path = $root . DIRECTORY_SEPARATOR . (string) $row['storage_name'];
$ciphertext = is_file( $cipher_path ) ? (string) file_get_contents( $cipher_path ) : '';
$assert( '' !== $ciphertext && false === strpos( $ciphertext, 'StocklandDocumentIndexContract' ), 'original document bytes are AES-GCM ciphertext rather than plaintext on disk' );

$queued = Stockland_Agent_Document_Library::enqueue_index( $document['id'] );
$assert( is_array( $queued ) && ! empty( $queued['job_id'] ), 'document indexing is persisted to the native idempotent automation queue' );
$duplicate = Stockland_Agent_Document_Library::enqueue_index( $document['id'] );
$assert( is_array( $duplicate ) && ! empty( $duplicate['duplicate'] ), 'repeated indexing requests reuse the existing queue job' );

$worker_results = array();
for ( $attempt = 0; $attempt < 4; $attempt++ ) {
	$worker_results[] = Stockland_Server_Automation::worker_step( 'AGENT_DOCUMENT_QA' );
	$row = Stockland_Agent_Document_Library::get_for_user( $document['id'], $owner_id );
	if ( is_array( $row ) && 'INDEXED' === (string) $row['status'] ) {
		break;
	}
}
$queue_table = $wpdb->prefix . 'stockland_agent_jobs';
$queue_row = $wpdb->get_row(
	$wpdb->prepare( "SELECT status,last_error,attempts FROM {$queue_table} WHERE job_id=%s LIMIT 1", $queued['job_id'] ),
	ARRAY_A
);
$assert( is_array( $queue_row ) && 'COMPLETE' === (string) $queue_row['status'] && 1 === (int) $queue_row['attempts'], 'document indexing job completes exactly once in the native durable queue' );
$worker_diagnostics = wp_json_encode(
	array(
		'document_status' => is_array( $row ) ? (string) ( $row['status'] ?? '' ) : 'MISSING',
		'document_error' => is_array( $row ) ? (string) ( $row['error_code'] ?? '' ) : '',
		'queue' => $queue_row,
		'worker_results' => $worker_results,
		'document_key_configured' => strlen( (string) getenv( 'STOCKLAND_AGENT_DOCUMENT_KEY' ) ) >= 32,
	)
);
$assert(
	is_array( $row ) && 'INDEXED' === (string) $row['status'] && (int) $row['chunk_count'] > 0,
	'native PHP worker decrypts, extracts and indexes the document into bounded text chunks; diagnostics=' . $worker_diagnostics
);
$chunks_table = $wpdb->prefix . 'stockland_agent_document_chunks';
$stored_chunk = (string) $wpdb->get_var( $wpdb->prepare( "SELECT content FROM {$chunks_table} WHERE document_id=%s ORDER BY chunk_index LIMIT 1", $document['id'] ) );
$assert( 0 === strpos( $stored_chunk, 'stk1:' ) && false === strpos( $stored_chunk, 'StocklandDocumentIndexContract' ), 'searchable document chunks are authenticated-encrypted at rest in the database' );

$owner_hits = Stockland_Agent_Document_Library::search_for_user( $owner_id, 'StocklandDocumentIndexContract', 5 );
$assert( is_array( $owner_hits ) && ! empty( $owner_hits ), 'owner can retrieve indexed document text using bounded keyword search' );
$context = Stockland_Agent_Document_Library::context_for_user( $owner_id, 'StocklandDocumentIndexContract' );
$assert( is_array( $context ) && false !== strpos( $context['context'], '[Stockland Document: stockland-document-qa.txt, page 1]' ), 'Agent retrieval context includes a filename and page citation' );
$listed = Stockland_Agent_Document_Library::list_for_user( $owner_id );
$listed_item = null;
foreach ( (array) $listed as $item ) {
	if ( $document['id'] === (string) $item['id'] ) { $listed_item = $item; break; }
}
$assert( is_array( $listed_item ) && ! empty( $listed_item['download_url'] ) && ! empty( $listed_item['can_share'] ), 'Owner document list exposes a nonce-protected download URL and Owner-only sharing control' );
$assert( false !== has_action( 'template_redirect', array( 'Stockland_Agent_Document_Library', 'download_request' ) ), 'private document download URLs are connected to the authenticated download handler' );

// Create a second active Stockland ERP profile. Being a WordPress account alone
// does not confer document access.
$login = 'stockland-document-qa-' . strtolower( wp_generate_password( 8, false, false ) );
$secondary_id = wp_insert_user(
	array(
		'user_login' => $login,
		'user_pass' => wp_generate_password( 28, true, true ),
		'user_email' => $login . '@example.invalid',
		'role' => Stockland_Roles::ROLE_BRANCH_MANAGER,
	)
);
$assert( ! is_wp_error( $secondary_id ) && $secondary_id > 0, 'second synthetic ERP account is created' );
$locations_table = Stockland_DB::table( 'locations' );
$branch_id = (int) Stockland_DB::read_var(
	$wpdb->prepare( 'SELECT id FROM %i WHERE location_name=%s AND is_active=1 LIMIT 1', $locations_table, 'Goro' )
);
$assert( $branch_id > 0, 'seeded Goro branch is available for the synthetic profile' );
$profile_insert = $wpdb->insert(
	$users_table,
	array( 'wp_user_id' => (int) $secondary_id, 'role' => 'branch_manager', 'branch_location_id' => $branch_id, 'is_active' => 1 ),
	array( '%d', '%s', '%d', '%d' )
);
$assert( false !== $profile_insert, 'second account receives an active branch-scoped Stockland ERP profile' );
$locations_user_table = $wpdb->prefix . 'stock_user_locations';
if ( Stockland_DB::table_exists( $locations_user_table ) ) {
	$wpdb->insert( $locations_user_table, array( 'wp_user_id' => (int) $secondary_id, 'location_id' => $branch_id, 'is_primary' => 1, 'is_active' => 1 ), array( '%d', '%d', '%d', '%d' ) );
}

$secondary_hits = Stockland_Agent_Document_Library::search_for_user( $secondary_id, 'StocklandDocumentIndexContract', 5 );
$assert( is_array( $secondary_hits ) && empty( $secondary_hits ), 'another active ERP account cannot search the owner private document before a grant' );
$forbidden_grant = Stockland_Agent_Document_Library::grant_access( $document['id'], $owner_id, $secondary_id );
$assert( is_wp_error( $forbidden_grant ) && 'stockland_agent_document_share_forbidden' === $forbidden_grant->get_error_code(), 'non-owner cannot grant cross-user document access' );
$granted = Stockland_Agent_Document_Library::grant_access( $document['id'], $secondary_id, $owner_id );
$assert( true === $granted, 'Stockland Owner can explicitly grant an active ERP user access' );
$shared_hits = Stockland_Agent_Document_Library::search_for_user( $secondary_id, 'StocklandDocumentIndexContract', 5 );
$assert( is_array( $shared_hits ) && ! empty( $shared_hits ), 'explicitly shared recipient can retrieve the granted document' );
$recipient_list = Stockland_Agent_Document_Library::list_for_user( $secondary_id );
$recipient_item = null;
foreach ( (array) $recipient_list as $item ) {
	if ( $document['id'] === (string) $item['id'] ) { $recipient_item = $item; break; }
}
$assert( is_array( $recipient_item ) && empty( $recipient_item['can_share'] ), 'shared recipient receives no Owner-only sharing controls' );
$assert( ! empty( $recipient_item['download_url'] ), 'explicitly shared recipient receives a download URL subject to current ERP-profile authorization' );
$cross_delete = Stockland_Agent_Document_Library::delete_document( $document['id'], $secondary_id );
$assert( is_wp_error( $cross_delete ), 'shared recipient cannot delete the document owned by another account' );
$revoked = Stockland_Agent_Document_Library::revoke_access( $document['id'], $secondary_id, $owner_id );
$assert( true === $revoked, 'Stockland Owner can revoke an explicit document grant' );
$revoked_hits = Stockland_Agent_Document_Library::search_for_user( $secondary_id, 'StocklandDocumentIndexContract', 5 );
$assert( is_array( $revoked_hits ) && empty( $revoked_hits ), 'revoked document grant immediately removes search visibility' );

$deleted = Stockland_Agent_Document_Library::delete_document( $document['id'], $owner_id );
$assert( true === $deleted, 'document owner can permanently delete the encrypted original and its index' );
$assert( ! is_file( $cipher_path ), 'document ciphertext is removed from private storage after deletion' );
$deleted_row = $wpdb->get_row( $wpdb->prepare( 'SELECT status,chunk_count FROM ' . $wpdb->prefix . 'stockland_agent_documents WHERE document_id=%s', $document['id'] ), ARRAY_A );
$chunk_count = (int) $wpdb->get_var( $wpdb->prepare( 'SELECT COUNT(*) FROM ' . $wpdb->prefix . 'stockland_agent_document_chunks WHERE document_id=%s', $document['id'] ) );
$assert( is_array( $deleted_row ) && 'DELETED' === $deleted_row['status'] && 0 === $chunk_count, 'deletion removes indexed chunks and leaves an auditable tombstone state' );
wp_delete_file( $temp_source );
wp_delete_user( $secondary_id );
$wpdb->delete( $users_table, array( 'wp_user_id' => (int) $secondary_id ), array( '%d' ) );
if ( Stockland_DB::table_exists( $locations_user_table ) ) {
	$wpdb->delete( $locations_user_table, array( 'wp_user_id' => (int) $secondary_id ), array( '%d' ) );
}
$assert( true, 'private document indexing, authorization, share/revoke and deletion E2E passed' );

<?php
/**
 * Disposable integration tests for explicit Agent memory, telemetry and MCP.
 * Runs only against the temporary ERP WordPress/MariaDB/MySQL installation.
 *
 * @package Stockland_ERP_QA
 */
if (
	! defined( 'ABSPATH' ) ||
	! class_exists( 'Stockland_Agent_Memory_Store' ) ||
	! class_exists( 'Stockland_Agent_Observability' ) ||
	! class_exists( 'Stockland_Agent_Gateway' )
) {
	fwrite( STDERR, "FAIL: WordPress and integrated memory/observability/MCP services must be loaded.\n" );
	exit( 1 );
}
function stockland_memory_mcp_assert( $condition, $message ) {
	if ( ! $condition ) {
		fwrite( STDERR, 'FAIL: ' . $message . PHP_EOL );
		exit( 1 );
	}
	echo 'PASS: ' . $message . PHP_EOL;
}

global $wpdb;
$owner_id = 0;
if ( class_exists( 'Stockland_DB' ) && class_exists( 'Stockland_Authority' ) ) {
	$users_table = Stockland_DB::table( 'users' );
	$owner_id = (int) Stockland_DB::read_var(
		$wpdb->prepare( "SELECT wp_user_id FROM %i WHERE role='owner' AND is_active=1 ORDER BY id DESC LIMIT 1", $users_table )
	);
}
if ( ! $owner_id ) {
	$admins = get_users( array( 'role' => 'administrator', 'number' => 1, 'fields' => 'ID' ) );
	$owner_id = ! empty( $admins ) ? absint( $admins[0] ) : 0;
}
stockland_memory_mcp_assert( $owner_id > 0, 'synthetic Stockland Owner account is available' );
$secondary_id = wp_insert_user(
	array(
		'user_login' => 'stockland-memory-qa-secondary',
		'user_pass' => wp_generate_password( 28, true, true ),
		'user_email' => 'stockland-memory-qa-secondary@example.invalid',
		'role' => 'subscriber',
	)
);
if ( is_wp_error( $secondary_id ) ) {
	$secondary_id = username_exists( 'stockland-memory-qa-secondary' );
}
stockland_memory_mcp_assert( $secondary_id && ! is_wp_error( $secondary_id ), 'second synthetic account is available for cross-user isolation testing' );

stockland_memory_mcp_assert( ! Stockland_Agent_Memory_Store::enabled( $owner_id ), 'personal memory is off by default for each ERP user' );
$disabled_save = Stockland_Agent_Memory_Store::save_for_user( $owner_id, 'QA note', 'User-approved context must not be saved when memory is off.' );
stockland_memory_mcp_assert( is_wp_error( $disabled_save ) && 'stockland_agent_memory_disabled' === $disabled_save->get_error_code(), 'disabled memory rejects note persistence' );
stockland_memory_mcp_assert( true === Stockland_Agent_Memory_Store::set_enabled( $owner_id, true ), 'user can explicitly enable personal memory' );
$secret_note = Stockland_Agent_Memory_Store::save_for_user( $owner_id, 'QA preference', 'User prefers exact Stockland SKU and current authenticated warehouse location results.' );
stockland_memory_mcp_assert( is_array( $secret_note ) && ! empty( $secret_note['id'] ), 'explicit user note is stored successfully' );
$items = Stockland_Agent_Memory_Store::list_for_user( $owner_id );
stockland_memory_mcp_assert( is_array( $items ) && 1 === count( $items ) && false !== strpos( $items[0]['content'], 'exact Stockland SKU' ), 'Owner can read back the decrypted personal note' );
$memory_table = $wpdb->prefix . 'stockland_agent_memories';
$ciphertext = (string) $wpdb->get_var( $wpdb->prepare( "SELECT content_ciphertext FROM {$memory_table} WHERE id=%d AND user_id=%d", $secret_note['id'], $owner_id ) );
stockland_memory_mcp_assert( '' !== $ciphertext && false === strpos( $ciphertext, 'exact Stockland SKU' ), 'stored memory body is ciphertext and does not expose plaintext in the database' );
$secret_rejected = Stockland_Agent_Memory_Store::save_for_user( $owner_id, 'Unsafe QA key', 'provider api_key = do-not-store-this-value' );
stockland_memory_mcp_assert( is_wp_error( $secret_rejected ) && 'stockland_agent_memory_secret_rejected' === $secret_rejected->get_error_code(), 'credential-like notes are rejected before persistence' );
$owner_context = Stockland_Agent_Memory_Store::context_for_user( $owner_id, 'product-master' );
stockland_memory_mcp_assert( false !== strpos( $owner_context, 'exact Stockland SKU' ), 'enabled and explicitly saved note appears in the bounded specialist context' );
stockland_memory_mcp_assert( array() === Stockland_Agent_Memory_Store::list_for_user( $secondary_id ), 'another ERP account cannot list the Owner personal notes' );
stockland_memory_mcp_assert( '' === Stockland_Agent_Memory_Store::context_for_user( $secondary_id, 'product-master' ), 'another ERP account cannot receive the Owner personal memory context' );
$cross_delete = Stockland_Agent_Memory_Store::delete_for_user( $secondary_id, $secret_note['id'] );
stockland_memory_mcp_assert( false === $cross_delete, 'another ERP account cannot delete the Owner note' );
stockland_memory_mcp_assert( true === Stockland_Agent_Memory_Store::set_enabled( $owner_id, false ), 'user can disable future memory use' );
stockland_memory_mcp_assert( false === Stockland_Agent_Memory_Store::enabled( $owner_id ), 'disabled memory preference is persisted for the user' );
stockland_memory_mcp_assert( '' === Stockland_Agent_Memory_Store::context_for_user( $owner_id, 'product-master' ), 'disabled memory is excluded from assistant context' );
stockland_memory_mcp_assert( 1 === Stockland_Agent_Memory_Store::delete_all_for_user( $owner_id ), 'user can erase every saved personal note' );
stockland_memory_mcp_assert( array() === Stockland_Agent_Memory_Store::list_for_user( $owner_id ), 'full erase leaves no personal notes' );

stockland_memory_mcp_assert( true === Stockland_Agent_Observability::ensure_schema(), 'privacy-minimized telemetry table is created in the installed database' );
$request_id = wp_generate_uuid4();
stockland_memory_mcp_assert( true === Stockland_Agent_Observability::record( $request_id, 'qa_test', $owner_id, 'product-master', 'stockland_product_search', 'completed', 17 ), 'Agent runtime event can be recorded' );
$events = Stockland_Agent_Observability::recent( 10 );
$found_event = null;
foreach ( $events as $event ) {
	if ( $request_id === $event['request_id'] ) {
		$found_event = $event;
		break;
	}
}
stockland_memory_mcp_assert( is_array( $found_event ) && 17 === (int) $found_event['duration_ms'] && 'stockland_product_search' === $found_event['capability'], 'Owner telemetry returns typed capability and duration fields' );
stockland_memory_mcp_assert( ! array_key_exists( 'prompt', $found_event ) && ! array_key_exists( 'reply', $found_event ) && ! array_key_exists( 'payload', $found_event ), 'telemetry records contain no prompt, reply or attachment/provider payload fields' );

$gateway = new Stockland_Agent_Gateway();
wp_set_current_user( 0 );
$anonymous_telemetry = $gateway->permission_observability();
stockland_memory_mcp_assert( is_wp_error( $anonymous_telemetry ), 'anonymous users cannot access Owner telemetry' );
$anonymous_mcp = $gateway->permission_mcp( new WP_REST_Request( 'POST', '/stockland-agent/v1/mcp' ) );
stockland_memory_mcp_assert( is_wp_error( $anonymous_mcp ), 'anonymous users cannot access MCP tools' );

wp_set_current_user( $owner_id );
stockland_memory_mcp_assert( true === $gateway->permission_observability(), 'the authorized Stockland Owner can access telemetry' );
$foreign_origin = new WP_REST_Request( 'POST', '/stockland-agent/v1/mcp' );
$foreign_origin->set_header( 'Origin', 'https://untrusted.example' );
$origin_denied = $gateway->permission_mcp( $foreign_origin );
stockland_memory_mcp_assert( is_wp_error( $origin_denied ) && 'stockland_agent_mcp_origin_forbidden' === $origin_denied->get_error_code(), 'MCP rejects an Origin outside the exact ERP origin' );
$valid_origin = new WP_REST_Request( 'POST', '/stockland-agent/v1/mcp' );
$valid_origin->set_header( 'Origin', untrailingslashit( home_url( '/' ) ) );
stockland_memory_mcp_assert( true === $gateway->permission_mcp( $valid_origin ), 'MCP accepts the authenticated ERP origin with Stockland authority' );

$mcp_request = static function ( $method, $params, $tool_name = '', $include_id = true, $method_header_override = null, $protocol_header_override = null ) use ( $gateway ) {
	$request = new WP_REST_Request( 'POST', '/stockland-agent/v1/mcp' );
	$protocol_header_value = null === $protocol_header_override ? '2026-07-28' : (string) $protocol_header_override;
	$method_header_value = null === $method_header_override ? (string) $method : (string) $method_header_override;
	if ( '' !== $protocol_header_value ) {
		$request->set_header( 'MCP-Protocol-Version', $protocol_header_value );
	}
	if ( '' !== $method_header_value ) {
		$request->set_header( 'Mcp-Method', $method_header_value );
	}
	$request->set_header( 'Content-Type', 'application/json' );
	$request->set_header( 'Accept', 'application/json, text/event-stream' );
	if ( '' !== $tool_name ) {
		$request->set_header( 'Mcp-Name', $tool_name );
	}
	$payload = array(
		'jsonrpc' => '2.0',
		'method' => $method,
		'params' => $params,
	);
	if ( $include_id ) {
		$payload['id'] = 'stockland-mcp-qa-' . wp_generate_uuid4();
	}
	$request->set_body( wp_json_encode( $payload ) );
	return $gateway->mcp_endpoint( $request );
};

$mcp_meta = array(
	'io.modelcontextprotocol/protocolVersion' => '2026-07-28',
	'io.modelcontextprotocol/clientCapabilities' => (object) array(),
	'io.modelcontextprotocol/clientInfo' => array( 'name' => 'Stockland QA', 'version' => '1.0.0' ),
);

$method_header_mismatch = $mcp_request( 'tools/list', array( '_meta' => $mcp_meta ), '', true, 'tools/call' );
stockland_memory_mcp_assert(
	400 === $method_header_mismatch->get_status()
	&& -32020 === ( $method_header_mismatch->get_data()['error']['code'] ?? 0 ),
	'Mcp-Method/body mismatch returns the SEP-2243 HeaderMismatch error -32020'
);
$method_header_missing = $mcp_request( 'tools/list', array( '_meta' => $mcp_meta ), '', true, '' );
stockland_memory_mcp_assert(
	400 === $method_header_missing->get_status()
	&& -32020 === ( $method_header_missing->get_data()['error']['code'] ?? 0 ),
	'missing required Mcp-Method returns HeaderMismatch -32020'
);
$protocol_header_mismatch = $mcp_request( 'server/discover', array( '_meta' => $mcp_meta ), '', true, null, '2025-11-25' );
stockland_memory_mcp_assert(
	400 === $protocol_header_mismatch->get_status()
	&& -32020 === ( $protocol_header_mismatch->get_data()['error']['code'] ?? 0 ),
	'Mcp-Protocol-Version/header metadata mismatch returns HeaderMismatch -32020'
);
$wrong_meta_version = $mcp_meta;
$wrong_meta_version['io.modelcontextprotocol/protocolVersion'] = '2025-11-25';
$meta_version_mismatch = $mcp_request( 'server/discover', array( '_meta' => $wrong_meta_version ) );
stockland_memory_mcp_assert(
	400 === $meta_version_mismatch->get_status()
	&& -32020 === ( $meta_version_mismatch->get_data()['error']['code'] ?? 0 ),
	'protocolVersion/header mismatch returns HeaderMismatch -32020'
);
$unsupported_meta_version = $mcp_meta;
$unsupported_meta_version['io.modelcontextprotocol/protocolVersion'] = '2025-11-25';
$unsupported_protocol_version = $mcp_request(
	'server/discover',
	array( '_meta' => $unsupported_meta_version ),
	'',
	true,
	null,
	'2025-11-25'
);
stockland_memory_mcp_assert(
	400 === $unsupported_protocol_version->get_status()
	&& -32022 === ( $unsupported_protocol_version->get_data()['error']['code'] ?? 0 ),
	'matching but unsupported protocol header and metadata return UnsupportedProtocolVersion -32022'
);
$missing_client_capabilities = $mcp_request(
	'server/discover',
	array( '_meta' => array( 'io.modelcontextprotocol/protocolVersion' => '2026-07-28' ) )
);
stockland_memory_mcp_assert(
	400 === $missing_client_capabilities->get_status()
	&& -32600 === ( $missing_client_capabilities->get_data()['error']['code'] ?? 0 ),
	'every accepted request must declare clientCapabilities, even without optional clientInfo'
);
$missing_id_request = $mcp_request( 'tools/list', array( '_meta' => $mcp_meta ), '', false, '', '' );
stockland_memory_mcp_assert(
	400 === $missing_id_request->get_status()
	&& -32600 === ( $missing_id_request->get_data()['error']['code'] ?? 0 ),
	'core MCP request methods cannot be sent as notifications without a JSON-RPC id'
);
$missing_tool_name_header = $mcp_request(
	'tools/call',
	array( '_meta' => $mcp_meta, 'name' => 'stockland_product_search', 'arguments' => array( 'q' => 'QA-1', 'limit' => 1 ) )
);
stockland_memory_mcp_assert(
	400 === $missing_tool_name_header->get_status()
	&& -32020 === ( $missing_tool_name_header->get_data()['error']['code'] ?? 0 ),
	'missing required Mcp-Name on tools/call returns HeaderMismatch -32020'
);
$name_header_mismatch = $mcp_request(
	'tools/call',
	array( '_meta' => $mcp_meta, 'name' => 'stockland_product_search', 'arguments' => array( 'q' => 'QA-1', 'limit' => 1 ) ),
	'stockland_wrong_tool'
);
stockland_memory_mcp_assert(
	400 === $name_header_mismatch->get_status()
	&& -32020 === ( $name_header_mismatch->get_data()['error']['code'] ?? 0 ),
	'Mcp-Name/body mismatch returns HeaderMismatch -32020'
);

$discover_response = $mcp_request( 'server/discover', array( '_meta' => $mcp_meta ) );
$discover_data = $discover_response->get_data();
$discover_result = $discover_data['result'] ?? array();
stockland_memory_mcp_assert(
	200 === $discover_response->get_status()
	&& 'complete' === ( $discover_result['resultType'] ?? '' )
	&& array( '2026-07-28' ) === ( $discover_result['supportedVersions'] ?? array() )
	&& isset( $discover_result['capabilities']['tools'] )
	&& 0 === (int) ( $discover_result['ttlMs'] ?? -1 )
	&& 'private' === ( $discover_result['cacheScope'] ?? '' )
	&& 'Stockland ERP MCP Server' === ( $discover_result['_meta']['io.modelcontextprotocol/serverInfo']['name'] ?? '' ),
	'2026-07-28 server/discover returns supported versions, tools capability, server identity and private cache contract'
);

$meta_without_client_info = array(
	'io.modelcontextprotocol/protocolVersion' => '2026-07-28',
	'io.modelcontextprotocol/clientCapabilities' => (object) array(),
);
$discover_without_client_info = $mcp_request( 'server/discover', array( '_meta' => $meta_without_client_info ) );
stockland_memory_mcp_assert(
	200 === $discover_without_client_info->get_status(),
	'2026-07-28 requests remain compatible when optional clientInfo is omitted'
);
$malformed_client_info = $meta_without_client_info;
$malformed_client_info['io.modelcontextprotocol/clientInfo'] = array( 'name' => 'Missing-version' );
$invalid_client_info_response = $mcp_request( 'server/discover', array( '_meta' => $malformed_client_info ) );
stockland_memory_mcp_assert(
	400 === $invalid_client_info_response->get_status(),
	'MCP rejects a present but malformed optional clientInfo object'
);

$tools_response = $mcp_request( 'tools/list', array( '_meta' => $mcp_meta ) );
$tools_data = $tools_response->get_data();
$tools_result = $tools_data['result'] ?? array();
$offered_tool_names = array_column( (array) ( $tools_result['tools'] ?? array() ), 'name' );
stockland_memory_mcp_assert(
	200 === $tools_response->get_status()
	&& 'complete' === ( $tools_result['resultType'] ?? '' )
	&& 0 === (int) ( $tools_result['ttlMs'] ?? -1 )
	&& 'private' === ( $tools_result['cacheScope'] ?? '' )
	&& in_array( 'stockland_product_search', $offered_tool_names, true )
	&& ! in_array( 'stockland_purchase_order_prepare_approve', $offered_tool_names, true ),
	'tools/list returns an A0-only tool list with complete result and private cache hints'
);

$read_tool_response = $mcp_request(
	'tools/call',
	array(
		'_meta' => $mcp_meta,
		'name' => 'stockland_product_search',
		'arguments' => array( 'q' => 'QA-MCP-NO-SUCH-SKU-16-2-18', 'limit' => 1 ),
	),
	'stockland_product_search'
);
$read_tool_data = $read_tool_response->get_data();
$read_tool_result = $read_tool_data['result'] ?? array();
stockland_memory_mcp_assert(
	200 === $read_tool_response->get_status()
	&& 'complete' === ( $read_tool_result['resultType'] ?? '' )
	&& ! empty( $read_tool_result['content'] )
	&& empty( $read_tool_result['isError'] )
	&& 'Stockland ERP MCP Server' === ( $read_tool_result['_meta']['io.modelcontextprotocol/serverInfo']['name'] ?? '' ),
	'tools/call executes the authorized A0 Product Master read and returns a complete result envelope'
);

$restricted_tool_response = $mcp_request(
	'tools/call',
	array( '_meta' => $mcp_meta, 'name' => 'stockland_purchase_order_prepare_approve', 'arguments' => array() ),
	'stockland_purchase_order_prepare_approve'
);
$restricted_tool_result = $restricted_tool_response->get_data()['result'] ?? array();
stockland_memory_mcp_assert(
	200 === $restricted_tool_response->get_status()
	&& 'complete' === ( $restricted_tool_result['resultType'] ?? '' )
	&& true === ( $restricted_tool_result['isError'] ?? false ),
	'MCP refuses an A1 purchase-order approval action even for the Owner session'
);

$legacy_ping_response = $mcp_request( 'ping', array( '_meta' => $mcp_meta ) );
stockland_memory_mcp_assert(
	404 === $legacy_ping_response->get_status()
	&& -32601 === ( $legacy_ping_response->get_data()['error']['code'] ?? 0 ),
	'the removed 2026-07-28 ping method is not advertised as supported'
);

$notification_response = $mcp_request(
	'notifications/cancelled',
	array( '_meta' => $mcp_meta ),
	'',
	false,
	'',
	''
);
stockland_memory_mcp_assert(
	400 === $notification_response->get_status()
	&& -32601 === ( $notification_response->get_data()['error']['code'] ?? 0 ),
	'unsupported client-to-server notifications receive an HTTP error; HTTP cancellation uses stream closure'
);

$prior_adapter = getenv( 'STOCKLAND_AGENT_PROVIDER_ADAPTER' );
$prior_endpoint = getenv( 'STOCKLAND_AGENT_ENDPOINT' );
$prior_model = getenv( 'STOCKLAND_AGENT_MODEL' );
$prior_enabled = getenv( 'STOCKLAND_AGENT_ENABLED' );
putenv( 'STOCKLAND_AGENT_PROVIDER_ADAPTER=ollama_local' );
putenv( 'STOCKLAND_AGENT_ENDPOINT=http://127.0.0.1:11434/v1/responses' );
putenv( 'STOCKLAND_AGENT_MODEL=qa-model' );
putenv( 'STOCKLAND_AGENT_ENABLED=1' );
stockland_memory_mcp_assert( 'http://127.0.0.1:11434/v1/responses' === Stockland_Agent_Provider_Config::endpoint(), 'optional Ollama is restricted to the exact local Responses endpoint' );
stockland_memory_mcp_assert( '' === Stockland_Agent_Provider_Config::safe_endpoint( 'http://169.254.169.254:11434/v1/responses' ), 'Ollama configuration cannot reach non-loopback or metadata IP addresses' );
stockland_memory_mcp_assert( '' === Stockland_Agent_Provider_Config::safe_endpoint( 'http://127.0.0.1:11434/v1/chat/completions' ), 'Ollama configuration cannot change the endpoint path to an unverified route' );
stockland_memory_mcp_assert( '' === Stockland_Agent_Provider_Config::safe_endpoint( 'https://api.openai.com/v1/responses?override=1' ), 'provider endpoint validation rejects query-string destination overrides' );
stockland_memory_mcp_assert( 'stockland-local-runtime-no-key' === Stockland_Agent_Provider_Config::api_key(), 'Ollama does not require a remote cloud API key' );
$local_adapter = Stockland_Agent_Provider_Config::make_adapter( $gateway );
stockland_memory_mcp_assert( $local_adapter instanceof Stockland_Agent_Ollama_Responses_Provider, 'provider factory returns the allow-listed local Ollama adapter' );
$local_caps = $local_adapter->capabilities();
stockland_memory_mcp_assert( ! $local_caps['document_input'] && ! $local_caps['audio_file_transcription'] && ! $local_caps['realtime_audio_input'] && ! $local_caps['video_file_pipeline'], 'Ollama reports unsupported modalities as unavailable' );
stockland_memory_mcp_assert( ! Stockland_Agent_Provider_Config::realtime_supported(), 'local Ollama cannot enable Realtime audio' );
foreach ( array( 'STOCKLAND_AGENT_PROVIDER_ADAPTER' => $prior_adapter, 'STOCKLAND_AGENT_ENDPOINT' => $prior_endpoint, 'STOCKLAND_AGENT_MODEL' => $prior_model, 'STOCKLAND_AGENT_ENABLED' => $prior_enabled ) as $name => $value ) {
	putenv( false === $value ? $name : $name . '=' . $value );
}
wp_set_current_user( 0 );

echo "STOCKLAND MEMORY, OBSERVABILITY, MCP AND PROVIDER E2E PASS" . PHP_EOL;

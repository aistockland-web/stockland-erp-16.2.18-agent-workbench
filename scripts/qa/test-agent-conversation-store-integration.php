<?php
/**
 * Persistent assistant conversation store integration test.
 *
 * Runs only inside the disposable WordPress ERP installation.
 *
 * @package Stockland_ERP_QA
 */

if ( ! defined( 'ABSPATH' ) || ! class_exists( 'Stockland_Agent_Conversation_Store' ) ) {
	fwrite( STDERR, "FAIL: WordPress and Stockland conversation store must be loaded." . PHP_EOL );
	exit( 1 );
}

function stockland_conversation_assert( $condition, $message ) {
	if ( ! $condition ) {
		fwrite( STDERR, 'FAIL: ' . $message . PHP_EOL );
		exit( 1 );
	}
	echo 'PASS: ' . $message . PHP_EOL;
}

$user_a = get_current_user_id();
if ( ! $user_a ) {
	$admins = get_users( array( 'role' => 'administrator', 'number' => 1, 'fields' => 'ID' ) );
	$user_a = ! empty( $admins ) ? absint( $admins[0] ) : 0;
}
stockland_conversation_assert( $user_a > 0, 'disposable owner account is available' );

$user_b = wp_insert_user(
	array(
		'user_login' => 'stockland-conversation-qa-secondary',
		'user_pass' => wp_generate_password( 24, true, true ),
		'user_email' => 'stockland-conversation-qa-secondary@example.invalid',
		'role' => 'subscriber',
	)
);
if ( is_wp_error( $user_b ) ) {
	$user_b = username_exists( 'stockland-conversation-qa-secondary' );
}
stockland_conversation_assert( $user_b && ! is_wp_error( $user_b ), 'second synthetic account is available for isolation testing' );

$conversation_id = wp_generate_uuid4();
$created = Stockland_Agent_Conversation_Store::create_or_get( $conversation_id, $user_a, 'stockland_general_runtime', 'Persistent archive QA' );
stockland_conversation_assert( is_array( $created ) && $created['conversation_id'] === $conversation_id, 'conversation archive is created and bound to its owner and generic assistant' );

for ( $i = 1; $i <= 35; $i++ ) {
	$result = Stockland_Agent_Conversation_Store::append_message(
		$conversation_id,
		$user_a,
		$i % 2 ? 'user' : 'assistant',
		sprintf( 'Persistent Stockland conversation message %02d · %s', $i, str_repeat( 'context ', 30 ) )
	);
	stockland_conversation_assert( ! is_wp_error( $result ), 'conversation message ' . $i . ' is stored' );
}

$summary = Stockland_Agent_Conversation_Store::create_or_get( $conversation_id, $user_a, 'stockland_general_runtime' );
stockland_conversation_assert( 35 === (int) $summary['message_count'], 'all 35 messages remain stored with no 20-message truncation' );

$page_one = Stockland_Agent_Conversation_Store::list_messages( $conversation_id, $user_a, 0, 10 );
stockland_conversation_assert( is_array( $page_one ) && 10 === count( $page_one ), 'conversation history returns a ten-message page' );
stockland_conversation_assert( 'Persistent Stockland conversation message 26' === substr( $page_one[0]['content'], 0, 48 ), 'history page is in chronological order' );

$before_id = (int) $page_one[0]['id'];
$older = Stockland_Agent_Conversation_Store::list_messages( $conversation_id, $user_a, $before_id, 10 );
stockland_conversation_assert( is_array( $older ) && 10 === count( $older ) && (int) $older[0]['id'] < $before_id, 'older history pages use a stable keyset cursor' );

add_filter( 'stockland_agent_context_budget_bytes', static function () { return 32768; } );
$context = Stockland_Agent_Conversation_Store::context_messages( $conversation_id, $user_a, 'stockland_general_runtime' );
stockland_conversation_assert( is_array( $context ) && count( $context ) < 35, 'provider context is trimmed to its bounded request budget' );
stockland_conversation_assert( 35 === (int) Stockland_Agent_Conversation_Store::create_or_get( $conversation_id, $user_a, 'stockland_general_runtime' )['message_count'], 'context trimming does not delete archived messages' );

$forbidden = Stockland_Agent_Conversation_Store::list_messages( $conversation_id, $user_b, 0, 10 );
stockland_conversation_assert( is_wp_error( $forbidden ) && 'stockland_agent_conversation_not_found' === $forbidden->get_error_code(), 'another user cannot read the owner conversation' );
$cross_append = Stockland_Agent_Conversation_Store::append_message( $conversation_id, $user_b, 'user', 'unauthorized cross-user message' );
stockland_conversation_assert( is_wp_error( $cross_append ) && 'stockland_agent_conversation_not_found' === $cross_append->get_error_code(), 'another user cannot append to the owner conversation' );
$cross_delete = Stockland_Agent_Conversation_Store::delete_conversation( $conversation_id, $user_b );
stockland_conversation_assert( is_wp_error( $cross_delete ), 'another user cannot delete the owner conversation' );

$deleted = Stockland_Agent_Conversation_Store::delete_conversation( $conversation_id, $user_a );
stockland_conversation_assert( true === $deleted, 'owner can explicitly delete the complete conversation archive' );
$after_delete = Stockland_Agent_Conversation_Store::list_messages( $conversation_id, $user_a, 0, 10 );
stockland_conversation_assert( is_wp_error( $after_delete ), 'explicit owner deletion removes the conversation and messages' );

echo "STOCKLAND PERSISTENT CONVERSATION STORE E2E PASS" . PHP_EOL;

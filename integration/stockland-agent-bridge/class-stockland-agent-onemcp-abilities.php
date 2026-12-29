<?php
/**
 * OneMCP / WordPress Abilities API bridge for Stockland ERP.
 *
 * The bridge exposes a deliberately bounded set of Stockland capabilities
 * through the site's existing OneMCP Streamable HTTP endpoint. It does not
 * create another server, relay, router or provider dependency.
 *
 * API credentials are intentionally excluded from all ability input/output.
 *
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) {
	exit;
}

final class Stockland_Agent_OneMCP_Abilities {
	const CATEGORY = 'stockland-erp';

	/** Register after the ERP gateway has loaded and before the Abilities API init hooks fire. */
	public static function boot() {
		if ( ! function_exists( 'wp_register_ability' ) ) {
			return;
		}
		add_action( 'wp_abilities_api_categories_init', array( __CLASS__, 'register_category' ), 20 );
		add_action( 'wp_abilities_api_init', array( __CLASS__, 'register_abilities' ), 20 );
	}

	/** Register the Stockland category once. */
	public static function register_category() {
		if ( ! function_exists( 'wp_register_ability_category' ) ) {
			return;
		}
		if ( function_exists( 'wp_has_ability_category' ) && wp_has_ability_category( self::CATEGORY ) ) {
			return;
		}
		wp_register_ability_category(
			self::CATEGORY,
			array(
				'label'       => 'Stockland ERP',
				'description' => 'Role-scoped Stockland ERP operations and Owner-managed specialist routing.',
			)
		);
	}

	/** Fixed tool catalogue. Every business capability is A0/read-only. */
	private static function definitions() {
		$read_only = array(
			'readonly'    => true,
			'destructive' => false,
			'idempotent'  => true,
		);
		return array(
			'stockland-erp/search-products' => array(
				'label' => 'Search Stockland Product Master',
				'description' => 'Search exact Stockland SKU, product, brand, size, colour or barcode records. Read-only; it does not create or change products.',
				'tool' => 'stockland_product_search',
				'agents' => array( 'product-master', 'warehouse-inventory' ),
				'input_schema' => array(
					'type' => 'object',
					'properties' => array(
						'q' => array( 'type' => 'string', 'maxLength' => 100 ),
						'limit' => array( 'type' => 'integer', 'minimum' => 1, 'maximum' => 30 ),
					),
					'required' => array( 'q', 'limit' ),
					'additionalProperties' => false,
				),
				'meta' => array( 'annotations' => $read_only ),
			),
			'stockland-erp/get-stock' => array(
				'label' => 'Get Stock by SKU and Location',
				'description' => 'Read physical and available stock using the signed-in Stockland user location scope. A caller cannot widen its branch or warehouse scope.',
				'tool' => 'stockland_inventory_get_stock',
				'agents' => array( 'warehouse-inventory' ),
				'input_schema' => array(
					'type' => 'object',
					'properties' => array(
						'sku' => array( 'type' => 'string', 'maxLength' => 64 ),
						'location_id' => array( 'type' => array( 'integer', 'null' ) ),
					),
					'required' => array( 'sku', 'location_id' ),
					'additionalProperties' => false,
				),
				'meta' => array( 'annotations' => $read_only ),
			),
			'stockland-erp/list-pos-import-jobs' => array(
				'label' => 'List Daily POS Import Jobs',
				'description' => 'List daily POS import jobs visible to the current authorized Stockland role. It cannot release or post a job.',
				'tool' => 'stockland_pos_list_import_jobs',
				'agents' => array( 'retail-pos' ),
				'input_schema' => array( 'type' => 'object', 'properties' => (object) array(), 'required' => array(), 'additionalProperties' => false ),
				'meta' => array( 'annotations' => $read_only ),
			),
			'stockland-erp/get-pos-import-job' => array(
				'label' => 'Get Daily POS Import Job',
				'description' => 'Read one daily POS import job, preview rows, errors and reconciliation status in the current user\'s scope. Read-only.',
				'tool' => 'stockland_pos_get_import_job',
				'agents' => array( 'retail-pos' ),
				'input_schema' => array(
					'type' => 'object',
					'properties' => array( 'job_id' => array( 'type' => 'integer', 'minimum' => 1 ) ),
					'required' => array( 'job_id' ),
					'additionalProperties' => false,
				),
				'meta' => array( 'annotations' => $read_only ),
			),
			'stockland-erp/search-suppliers' => array(
				'label' => 'Search Authorized Suppliers',
				'description' => 'Search suppliers available to the current financial role and location. Read-only.',
				'tool' => 'stockland_supplier_search',
				'agents' => array( 'procurement-receiving' ),
				'input_schema' => array(
					'type' => 'object',
					'properties' => array( 'q' => array( 'type' => 'string', 'maxLength' => 100 ) ),
					'required' => array( 'q' ),
					'additionalProperties' => false,
				),
				'meta' => array( 'annotations' => $read_only ),
			),
			'stockland-erp/list-purchase-orders' => array(
				'label' => 'List Authorized Purchase Orders',
				'description' => 'List external-supply purchase orders in the current user\'s authorized scope. Read-only.',
				'tool' => 'stockland_purchase_orders_list',
				'agents' => array( 'procurement-receiving' ),
				'input_schema' => array(
					'type' => 'object',
					'properties' => array( 'status' => array( 'type' => array( 'string', 'null' ), 'maxLength' => 32 ) ),
					'required' => array( 'status' ),
					'additionalProperties' => false,
				),
				'meta' => array( 'annotations' => $read_only ),
			),
			'stockland-erp/get-purchase-order' => array(
				'label' => 'Get Authorized Purchase Order',
				'description' => 'Read one external-supply purchase order and its exact line IDs and received quantities.',
				'tool' => 'stockland_purchase_order_get',
				'agents' => array( 'procurement-receiving' ),
				'input_schema' => array(
					'type' => 'object',
					'properties' => array( 'purchase_order_id' => array( 'type' => 'integer', 'minimum' => 1 ) ),
					'required' => array( 'purchase_order_id' ),
					'additionalProperties' => false,
				),
				'meta' => array( 'annotations' => $read_only ),
			),
			'stockland-erp/search-private-documents' => array(
				'label' => 'Search Private Stockland Documents',
				'description' => 'Search extracted text only in documents owned by or explicitly shared with the authenticated Stockland user. Returns bounded excerpts.',
				'tool' => 'stockland_document_search',
				'agents' => array( 'product-master', 'warehouse-inventory', 'retail-pos', 'procurement-receiving', 'management-intelligence' ),
				'input_schema' => array(
					'type' => 'object',
					'properties' => array(
						'query' => array( 'type' => 'string', 'minLength' => 3, 'maxLength' => 160 ),
						'limit' => array( 'type' => 'integer', 'minimum' => 1, 'maximum' => 10 ),
					),
					'required' => array( 'query', 'limit' ),
					'additionalProperties' => false,
				),
				'meta' => array( 'annotations' => $read_only ),
			),
			'stockland-erp/get-management-dashboard' => array(
				'label' => 'Get Management Dashboard',
				'description' => 'Read management dashboard information only when the current Stockland role has the required management and cost/profit permission.',
				'tool' => 'stockland_management_dashboard',
				'agents' => array( 'management-intelligence' ),
				'input_schema' => array( 'type' => 'object', 'properties' => (object) array(), 'required' => array(), 'additionalProperties' => false ),
				'meta' => array( 'annotations' => $read_only ),
			),
			'stockland-erp/get-agent-router-status' => array(
				'label' => 'Get Five Specialist Router Status',
				'description' => 'Owner-only status for the five independent provider routes. Returns endpoint/model metadata and whether each key exists, never any key or encrypted secret.',
				'kind' => 'owner_read',
				'input_schema' => array( 'type' => 'object', 'properties' => (object) array(), 'required' => array(), 'additionalProperties' => false ),
				'meta' => array( 'annotations' => $read_only ),
			),
			'stockland-erp/save-agent-router-draft' => array(
				'label' => 'Save One Specialist Router Draft',
				'description' => 'Owner-only. Save one specialist endpoint/model/authentication draft with that route disabled. Does not accept, reveal or transmit API keys. Enter the route credential in the encrypted ERP Owner configuration screen.',
				'kind' => 'owner_write',
				'input_schema' => array(
					'type' => 'object',
					'properties' => array(
						'agent_id' => array( 'type' => 'string', 'enum' => array( 'product-master', 'warehouse-inventory', 'retail-pos', 'procurement-receiving', 'management-intelligence' ) ),
						'provider' => array( 'type' => 'string', 'maxLength' => 48 ),
						'protocol' => array( 'type' => 'string', 'enum' => array( 'openai_chat_completions', 'anthropic_messages' ) ),
						'auth_mode' => array( 'type' => 'string', 'enum' => array( 'bearer', 'cloudflare_ai_gateway', 'cloudflare_ai_gateway_rest', 'anthropic' ) ),
						'gateway_id' => array( 'type' => 'string', 'maxLength' => 64 ),
						'label' => array( 'type' => 'string', 'maxLength' => 100 ),
						'endpoint' => array( 'type' => 'string', 'maxLength' => 2048 ),
						'model' => array( 'type' => 'string', 'maxLength' => 160 ),
						'function_calling' => array( 'type' => 'boolean' ),
					),
					'required' => array( 'agent_id', 'provider', 'protocol', 'auth_mode', 'gateway_id', 'label', 'endpoint', 'model', 'function_calling' ),
					'additionalProperties' => false,
				),
				'meta' => array( 'annotations' => array( 'readonly' => false, 'destructive' => false, 'idempotent' => true ) ),
			),
			'stockland-erp/test-agent-router' => array(
				'label' => 'Test One Specialist Router',
				'description' => 'Owner-only. Sends a harmless function-calling compatibility probe to one saved specialist route. No Stockland business records or ERP tools are included.',
				'kind' => 'owner_test',
				'input_schema' => array(
					'type' => 'object',
					'properties' => array( 'agent_id' => array( 'type' => 'string', 'enum' => array( 'product-master', 'warehouse-inventory', 'retail-pos', 'procurement-receiving', 'management-intelligence' ) ) ),
					'required' => array( 'agent_id' ),
					'additionalProperties' => false,
				),
				'meta' => array( 'annotations' => array( 'readonly' => true, 'destructive' => false, 'idempotent' => true ) ),
			),
			'stockland-erp/activate-agent-router' => array(
				'label' => 'Test and Activate One Specialist Router',
				'description' => 'Owner-only. First sends a harmless function-calling probe, then enables only that specialist if the probe passes and that specialist has its own saved credential.',
				'kind' => 'owner_write',
				'input_schema' => array(
					'type' => 'object',
					'properties' => array( 'agent_id' => array( 'type' => 'string', 'enum' => array( 'product-master', 'warehouse-inventory', 'retail-pos', 'procurement-receiving', 'management-intelligence' ) ) ),
					'required' => array( 'agent_id' ),
					'additionalProperties' => false,
				),
				'meta' => array( 'annotations' => array( 'readonly' => false, 'destructive' => false, 'idempotent' => true ) ),
			),
			'stockland-erp/disable-agent-router' => array(
				'label' => 'Disable One Specialist Router',
				'description' => 'Owner-only. Disable exactly one specialist route without changing the other four routes or their encrypted keys.',
				'kind' => 'owner_write',
				'input_schema' => array(
					'type' => 'object',
					'properties' => array( 'agent_id' => array( 'type' => 'string', 'enum' => array( 'product-master', 'warehouse-inventory', 'retail-pos', 'procurement-receiving', 'management-intelligence' ) ) ),
					'required' => array( 'agent_id' ),
					'additionalProperties' => false,
				),
				'meta' => array( 'annotations' => array( 'readonly' => false, 'destructive' => false, 'idempotent' => true ) ),
			),
		);
	}

	/** Register the tool catalogue with the WordPress Abilities API. */
	public static function register_abilities() {
		if ( ! function_exists( 'wp_register_ability' ) ) {
			return;
		}
		foreach ( self::definitions() as $name => $definition ) {
			$definition['ability_name'] = $name;
			if ( function_exists( 'wp_get_ability' ) && wp_get_ability( $name ) ) {
				continue;
			}
			$args = array(
				'label' => $definition['label'],
				'description' => $definition['description'],
				'category' => self::CATEGORY,
				'input_schema' => $definition['input_schema'],
				'execute_callback' => static function ( $input = array() ) use ( $definition ) {
					return self::execute( $definition, is_array( $input ) ? $input : array() );
				},
				'permission_callback' => static function ( $input = array() ) use ( $definition ) {
					return self::authorize( $definition, is_array( $input ) ? $input : array() );
				},
				'meta' => array_merge(
					array(
						'public' => true,
						'show_in_rest' => false,
						'mcp' => array( 'public' => true, 'type' => 'tool' ),
					),
				(array) ( $definition['meta'] ?? array() )
				),
			);
			wp_register_ability( $name, $args );
		}
	}

	/** Authorize each tool against the current WordPress application-password user and native Stockland role. */
	private static function authorize( $definition, $input ) {
		if ( ! is_user_logged_in() || ! class_exists( 'Stockland_Authority' ) ) {
			return new WP_Error( 'stockland_onemcp_login_required', 'Authenticate with a WordPress application password for a user with an active Stockland ERP profile.', array( 'status' => 401 ) );
		}
		if ( in_array( $definition['kind'] ?? '', array( 'owner_read', 'owner_write', 'owner_test' ), true ) ) {
			return self::owner_permission();
		}
		$gateway = new Stockland_Agent_Gateway();
		return $gateway->can_invoke_external_ability( (array) ( $definition['agents'] ?? array() ), (string) ( $definition['tool'] ?? '' ) );
	}

	/** Owner-only tools are never authorized by WordPress administrator status alone. */
	private static function owner_permission() {
		if ( ! is_user_logged_in() || ! class_exists( 'Stockland_Authority' ) ) {
			return new WP_Error( 'stockland_onemcp_owner_login_required', 'Sign in with an authenticated Stockland Owner account.', array( 'status' => 401 ) );
		}
		$profile = Stockland_Authority::assert_profile();
		if ( is_wp_error( $profile ) || ! Stockland_Authority::is_owner( get_current_user_id() ) ) {
			return new WP_Error( 'stockland_onemcp_owner_required', 'Only the authenticated Stockland Owner may inspect or change specialist provider routes.', array( 'status' => 403 ) );
		}
		return true;
	}

	/** Execute only the fixed business tools or explicit Owner route-management operations. */
	private static function execute( $definition, $input ) {
		$kind = (string) ( $definition['kind'] ?? 'business_read' );
		if ( 'owner_read' === $kind ) {
			$permission = self::owner_permission();
			if ( is_wp_error( $permission ) ) { return $permission; }
			return Stockland_Agent_Route_Store::public_config();
		}
		if ( 'owner_write' === $kind ) {
			$permission = self::owner_permission();
			if ( is_wp_error( $permission ) ) { return $permission; }
			if ( 'stockland-erp/save-agent-router-draft' === ( $definition['ability_name'] ?? '' ) ) {
				$agent_id = sanitize_key( (string) ( $input['agent_id'] ?? '' ) );
				unset( $input['agent_id'] );
				return Stockland_Agent_Route_Store::save_agent_draft( $agent_id, $input, get_current_user_id() );
			}
			$agent_id = sanitize_key( (string) ( $input['agent_id'] ?? '' ) );
			if ( 'stockland-erp/activate-agent-router' === ( $definition['ability_name'] ?? '' ) ) {
				return Stockland_Agent_Route_Store::activate_agent_route( $agent_id, get_current_user_id() );
			}
			if ( 'stockland-erp/disable-agent-router' === ( $definition['ability_name'] ?? '' ) ) {
				return Stockland_Agent_Route_Store::disable_agent_route( $agent_id, get_current_user_id() );
			}
		}
		if ( 'owner_test' === $kind ) {
			$permission = self::owner_permission();
			if ( is_wp_error( $permission ) ) { return $permission; }
			return Stockland_Agent_Route_Store::test_connection( sanitize_key( (string) ( $input['agent_id'] ?? '' ) ) );
		}
		$gateway = new Stockland_Agent_Gateway();
		return $gateway->invoke_external_ability(
			(array) ( $definition['agents'] ?? array() ),
			(string) ( $definition['tool'] ?? '' ),
			$input
		);
	}
}

// OneMCP reads abilities from the WordPress Abilities API. Only the explicit
// Stockland abilities above are marked public for MCP; their callbacks enforce
// the actual ERP role/location/Owner permissions on every invocation.

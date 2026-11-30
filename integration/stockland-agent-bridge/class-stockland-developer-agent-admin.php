<?php
/**
 * Stockland Admin Developer Agent and Agent Configuration Room.
 * @package Stockland_ERP
 */
if ( ! defined( 'ABSPATH' ) ) { exit; }
if ( defined( 'STOCKLAND_DEVELOPER_AGENT_LOADED' ) ) { return; }
define( 'STOCKLAND_DEVELOPER_AGENT_LOADED', true );

add_action( 'plugins_loaded', static function () {
	if ( class_exists( 'Stockland_Authority' ) ) {
		$component = new Stockland_Developer_Agent_Admin();
		$component->boot();
	}
}, 25 );

class Stockland_Developer_Agent_Admin {
	const NS = 'stockland-agent/v1';
	const TASK_OPTION = 'stockland_developer_agent_tasks';
	const AGENT_OPTION = 'stockland_agent_definitions';
	const REPOSITORY = 'aistockland-web/stockland-erp-16.2.18-agent-workbench';
	const BASE_REF = 'work/agent-native-integration';
	const TASK_LIMIT = 50;

	public function boot() {
		add_action( 'admin_menu', array( $this, 'admin_menu' ) );
		add_action( 'admin_enqueue_scripts', array( $this, 'enqueue_admin_assets' ) );
		add_action( 'rest_api_init', array( $this, 'register_routes' ) );
	}

	public function admin_menu() {
		add_menu_page( 'Stockland Agent Workbench', 'Stockland Agents', 'manage_options', 'stockland-agent-workbench', array( $this, 'render_developer_page' ), 'dashicons-admin-tools', 58 );
		add_submenu_page( 'stockland-agent-workbench', 'Developer Agent', 'Developer Agent', 'manage_options', 'stockland-agent-workbench', array( $this, 'render_developer_page' ) );
		add_submenu_page( 'stockland-agent-workbench', 'Agent Configuration Room', 'Agent Configuration Room', 'manage_options', 'stockland-agent-configuration', array( $this, 'render_configuration_page' ) );
	}

	public function enqueue_admin_assets( $hook ) {
		if ( false === strpos( (string) $hook, 'stockland-agent-' ) ) { return; }
		$plugin_file = dirname( __DIR__ ) . '/stockland-inventory.php';
		wp_enqueue_style( 'stockland-admin-agent', plugins_url( 'assets/admin-agent.css', $plugin_file ), array(), '0.1.0' );
		wp_enqueue_script( 'stockland-admin-agent', plugins_url( 'assets/admin-agent.js', $plugin_file ), array(), '0.1.0', true );
		wp_localize_script( 'stockland-admin-agent', 'StocklandAdminAgentConfig', array(
			'statusUrl' => esc_url_raw( rest_url( self::NS . '/developer/status' ) ),
			'tasksUrl' => esc_url_raw( rest_url( self::NS . '/developer/tasks' ) ),
			'configurationUrl' => esc_url_raw( rest_url( self::NS . '/configuration/agents' ) ),
			'nonce' => wp_create_nonce( 'wp_rest' ),
			'repository' => self::REPOSITORY,
			'baseRef' => self::BASE_REF,
		) );
	}

	public function render_developer_page() {
		if ( ! current_user_can( 'manage_options' ) ) { wp_die( esc_html__( 'You are not allowed to access the Stockland Developer Agent.', 'stockland-erp' ), '', array( 'response' => 403 ) ); }
		echo '<div class="wrap sl-admin-agent"><h1>Stockland ERP Developer Agent</h1>';
		echo '<p class="description">Describe a change to the existing ERP. The Developer Agent inspects the workbench, implements code in an isolated branch, runs the build and tests, and returns an upgrade package and review link.</p>';
		echo '<div class="sl-admin-agent-status" id="slDevStatus" role="status">Checking developer runner configuration…</div>';
		echo '<section class="sl-admin-agent-card"><h2>New development task</h2>';
		echo '<label for="slDevRequest"><strong>What should change in Stockland ERP?</strong></label>';
		echo '<textarea id="slDevRequest" rows="6" maxlength="14000" placeholder="Example: Add a complete manufacturing workflow to the existing ERP, integrated with Product Master, Central Warehouse, costing, accounting and reports."></textarea>';
		echo '<label for="slDevSpec"><strong>API / OpenAPI / JSON / JSON Schema / sample payload (optional)</strong></label>';
		echo '<textarea id="slDevSpec" rows="5" maxlength="16000" placeholder="Paste an API specification or structured configuration. Do not paste passwords, API keys or live customer/employee data."></textarea>';
		echo '<p><button class="button button-primary" id="slDevSubmit">Start development</button> <span id="slDevSubmitStatus" aria-live="polite"></span></p></section>';
		echo '<section class="sl-admin-agent-card"><h2>Development task history</h2><button class="button" id="slDevRefresh">Refresh</button><div id="slDevTasks" aria-live="polite">Loading tasks…</div></section>';
		echo '<p class="description">The code runner is isolated from production ERP data. Sensitive production releases continue to use Stockland authorization and recovery controls.</p></div>';
	}

	public function render_configuration_page() {
		if ( ! current_user_can( 'manage_options' ) ) { wp_die( esc_html__( 'You are not allowed to access the Agent Configuration Room.', 'stockland-erp' ), '', array( 'response' => 403 ) ); }
		echo '<div class="wrap sl-admin-agent"><h1>Stockland Agent Configuration Room</h1>';
		echo '<p class="description">Create operational specialist definitions using validated JSON. Agents can use only capabilities already implemented and registered by Stockland ERP.</p>';
		echo '<section class="sl-admin-agent-card"><h2>Agent definition</h2>';
		echo '<textarea id="slAgentDefinition" rows="18" spellcheck="false"></textarea>';
		echo '<p><button class="button button-primary" id="slAgentSave">Validate and save agent</button> <button class="button" id="slAgentLoadExample">Load example</button> <span id="slAgentSaveStatus" aria-live="polite"></span></p></section>';
		echo '<section class="sl-admin-agent-card"><h2>Registered operational agents</h2><button class="button" id="slAgentRefresh">Refresh</button><div id="slAgentList">Loading agents…</div></section>';
		echo '<p class="description">Configuration combines existing capabilities; it does not create an API, device driver, financial calculation or business process by itself. Request a missing capability through the Developer Agent.</p></div>';
	}

	public function register_routes() {
		register_rest_route( self::NS, '/developer/status', array( 'methods' => WP_REST_Server::READABLE, 'callback' => array( $this, 'developer_status' ), 'permission_callback' => array( $this, 'admin_permission' ) ) );
		register_rest_route( self::NS, '/developer/tasks', array(
			array( 'methods' => WP_REST_Server::READABLE, 'callback' => array( $this, 'list_tasks' ), 'permission_callback' => array( $this, 'admin_permission' ) ),
			array( 'methods' => WP_REST_Server::CREATABLE, 'callback' => array( $this, 'create_task' ), 'permission_callback' => array( $this, 'admin_permission' ) ),
		) );
		register_rest_route( self::NS, '/configuration/agents', array(
			array( 'methods' => WP_REST_Server::READABLE, 'callback' => array( $this, 'list_agents' ), 'permission_callback' => array( $this, 'admin_permission' ) ),
			array( 'methods' => WP_REST_Server::CREATABLE, 'callback' => array( $this, 'save_agent' ), 'permission_callback' => array( $this, 'admin_permission' ) ),
		) );
		register_rest_route( self::NS, '/developer/callback', array( 'methods' => WP_REST_Server::CREATABLE, 'callback' => array( $this, 'runner_callback' ), 'permission_callback' => '__return_true' ) );
	}

	public function admin_permission() {
		if ( ! is_user_logged_in() ) { return new WP_Error( 'stockland_developer_login_required', 'Sign in to Stockland ERP first.', array( 'status' => 401 ) ); }
		return current_user_can( 'manage_options' ) ? true : new WP_Error( 'stockland_developer_forbidden', 'The Developer Agent and Configuration Room are restricted to Stockland administrators.', array( 'status' => 403 ) );
	}

	public function developer_status() {
		$token = $this->secret_value( 'STOCKLAND_DEVELOPER_GITHUB_TOKEN' );
		$secret = $this->secret_value( 'STOCKLAND_DEVELOPER_CALLBACK_SECRET' );
		return rest_ensure_response( array(
			'available' => '' !== $token && '' !== $secret,
			'runner' => 'github_actions',
			'repository' => self::REPOSITORY,
			'base_ref' => self::BASE_REF,
			'github_dispatch' => '' !== $token,
			'signed_callback' => '' !== $secret,
			'message' => ( '' !== $token && '' !== $secret )
				? 'Developer runner connection is configured.'
				: 'Developer runner is not connected. Configure the repository-scoped dispatch token and callback secret in the server environment; no secret is stored in the browser or database.',
		) );
	}

	public function list_tasks() {
		$tasks = get_option( self::TASK_OPTION, array() );
		return rest_ensure_response( is_array( $tasks ) ? array_values( $tasks ) : array() );
	}

	public function create_task( WP_REST_Request $request ) {
		$text = trim( (string) $request->get_param( 'request' ) );
		$spec = trim( (string) $request->get_param( 'specification' ) );
		if ( '' === $text || strlen( $text ) > 14000 || strlen( $spec ) > 16000 ) {
			return new WP_Error( 'stockland_developer_invalid_request', 'Enter a task up to 14,000 characters and an optional specification up to 16,000 characters.', array( 'status' => 400 ) );
		}
		if ( '' !== $spec && ( '{' === substr( ltrim( $spec ), 0, 1 ) || '[' === substr( ltrim( $spec ), 0, 1 ) ) ) {
			json_decode( $spec, true );
			if ( JSON_ERROR_NONE !== json_last_error() ) { return new WP_Error( 'stockland_developer_invalid_specification', 'The JSON specification is not valid. API/OpenAPI text in other supported formats may be supplied as plain text.', array( 'status' => 400 ) ); }
		}
		$token = $this->secret_value( 'STOCKLAND_DEVELOPER_GITHUB_TOKEN' );
		$callback_secret = $this->secret_value( 'STOCKLAND_DEVELOPER_CALLBACK_SECRET' );
		if ( '' === $token || '' === $callback_secret ) {
			return new WP_Error( 'stockland_developer_runner_not_configured', 'The isolated development runner is not connected. Configure its server-side credentials before dispatch.', array( 'status' => 503 ) );
		}
		$task_id = wp_generate_uuid4();
		$task = array(
			'task_id' => $task_id,
			'request' => sanitize_textarea_field( $text ),
			'status' => 'queued',
			'message' => 'Task accepted. Dispatching to the isolated development runner.',
			'created_at' => current_time( 'mysql', true ),
			'updated_at' => current_time( 'mysql', true ),
			'created_by' => get_current_user_id(),
			'repository' => self::REPOSITORY,
			'base_ref' => self::BASE_REF,
			'branch' => '',
			'commit' => '',
			'pull_request' => '',
			'artifact_sha256' => '',
		);
		$tasks = get_option( self::TASK_OPTION, array() );
		$tasks = is_array( $tasks ) ? $tasks : array();
		array_unshift( $tasks, $task );
		update_option( self::TASK_OPTION, array_slice( $tasks, 0, self::TASK_LIMIT ), false );

		$url = 'https://api.github.com/repos/' . self::REPOSITORY . '/actions/workflows/developer-agent.yml/dispatches';
		$response = wp_remote_post( $url, array(
			'timeout' => 20,
			'redirection' => 0,
			'headers' => array(
				'Accept' => 'application/vnd.github+json',
				'Authorization' => 'Bearer ' . $token,
				'X-GitHub-Api-Version' => '2022-11-28',
				'Content-Type' => 'application/json',
			),
			'body' => wp_json_encode( array(
				'ref' => self::BASE_REF,
				'inputs' => array(
					'task_id' => $task_id,
					'request_text' => $task['request'],
					'specification' => $spec,
					'base_ref' => self::BASE_REF,
					'callback_url' => esc_url_raw( rest_url( self::NS . '/developer/callback' ) ),
				),
			) ),
		) );
		if ( is_wp_error( $response ) || 204 !== (int) wp_remote_retrieve_response_code( $response ) ) {
			$this->update_task( $task_id, array( 'status' => 'failed', 'message' => 'GitHub did not accept the development job. Check repository Actions permission and workflow availability.' ) );
			return new WP_Error( 'stockland_developer_dispatch_failed', 'The development job could not be dispatched. No ERP code was changed.', array( 'status' => 502 ) );
		}
		return rest_ensure_response( array( 'task' => $task ) );
	}

	public function list_agents() {
		return rest_ensure_response( array( 'agents' => $this->agent_definitions(), 'capabilities' => $this->registered_capability_names() ) );
	}

	public function save_agent( WP_REST_Request $request ) {
		$agent = $request->get_json_params();
		if ( ! is_array( $agent ) ) { return new WP_Error( 'stockland_agent_config_invalid', 'Submit one JSON agent object.', array( 'status' => 400 ) ); }
		$allowed_fields = array( 'id', 'name', 'purpose', 'domain', 'roles', 'capabilities', 'provider', 'action_tier', 'enabled' );
		$unexpected_fields = array_diff( array_keys( $agent ), $allowed_fields );
		if ( ! empty( $unexpected_fields ) ) {
			return new WP_Error( 'stockland_agent_config_unknown_fields', 'The agent definition contains unsupported fields: ' . implode( ', ', array_map( 'sanitize_key', $unexpected_fields ) ), array( 'status' => 400 ) );
		}
				$id = isset( $agent['id'] ) ? sanitize_key( (string) $agent['id'] ) : '';
		$name = isset( $agent['name'] ) ? sanitize_text_field( (string) $agent['name'] ) : '';
		$purpose = isset( $agent['purpose'] ) ? sanitize_textarea_field( (string) $agent['purpose'] ) : '';
		$domain = isset( $agent['domain'] ) ? sanitize_key( (string) $agent['domain'] ) : '';
		$roles = isset( $agent['roles'] ) && is_array( $agent['roles'] ) ? array_values( array_unique( array_map( 'sanitize_key', $agent['roles'] ) ) ) : array();
		$caps = isset( $agent['capabilities'] ) && is_array( $agent['capabilities'] ) ? array_values( array_unique( array_map( 'sanitize_key', $agent['capabilities'] ) ) ) : array();
		$provider = isset( $agent['provider'] ) ? sanitize_key( (string) $agent['provider'] ) : 'openai_responses';
		$tier = isset( $agent['action_tier'] ) ? strtoupper( sanitize_text_field( (string) $agent['action_tier'] ) ) : 'A0';
		$enabled = isset( $agent['enabled'] ) ? rest_sanitize_boolean( $agent['enabled'] ) : false;
		if ( ! preg_match( '/^[a-z0-9][a-z0-9_-]{1,47}$/', $id ) || '' === $name || strlen( $name ) > 80 || '' === $purpose || strlen( $purpose ) > 1200 || '' === $domain || ! in_array( $tier, array( 'A0', 'A1' ), true ) ) {
			return new WP_Error( 'stockland_agent_config_invalid_fields', 'The agent needs a valid id, name, purpose, domain and A0–A4 action tier.', array( 'status' => 400 ) );
		}
		$allowed_roles = array( 'administrator', 'owner', 'management', 'branch_manager', 'warehouse_manager', 'sales_employee', 'accountant', 'hr_manager', 'employee' );
		foreach ( $roles as $role ) {
			if ( ! in_array( $role, $allowed_roles, true ) ) { return new WP_Error( 'stockland_agent_config_invalid_role', 'One or more roles are not in the Stockland agent role allowlist.', array( 'status' => 400 ) ); }
		}
		$known = $this->registered_capability_names();
		foreach ( $caps as $capability ) {
			if ( ! in_array( $capability, $known, true ) ) { return new WP_Error( 'stockland_agent_config_unknown_capability', 'Unknown capability: ' . $capability . '. Implement and register it before assigning it to an agent.', array( 'status' => 400 ) ); }
		}
		if ( ! in_array( $provider, array( 'openai_responses' ), true ) ) {
			return new WP_Error( 'stockland_agent_config_provider_invalid', 'Select a registered provider adapter.', array( 'status' => 400 ) );
		}
		$agents = $this->agent_definitions();
		$version = isset( $agents[ $id ]['version'] ) ? (int) $agents[ $id ]['version'] + 1 : 1;
		$agents[ $id ] = array(
			'id' => $id, 'name' => $name, 'purpose' => $purpose, 'domain' => $domain,
			'roles' => $roles, 'capabilities' => $caps, 'provider' => $provider,
			'action_tier' => $tier, 'enabled' => $enabled, 'version' => $version,
			'updated_at' => current_time( 'mysql', true ), 'updated_by' => get_current_user_id(),
			'status' => 'saved_not_published',
		);
		update_option( self::AGENT_OPTION, $agents, false );
		return rest_ensure_response( array( 'agent' => $agents[ $id ], 'message' => 'Validated and saved. This configuration is not yet connected to runtime routing.' ) );
	}

	public function runner_callback( WP_REST_Request $request ) {
		$secret = $this->secret_value( 'STOCKLAND_DEVELOPER_CALLBACK_SECRET' );
		$raw = $request->get_body();
		$timestamp = (string) $request->get_header( 'x-stockland-timestamp' );
		$nonce = sanitize_text_field( (string) $request->get_header( 'x-stockland-nonce' ) );
		$signature = (string) $request->get_header( 'x-stockland-signature' );
		if ( '' === $secret || ! ctype_digit( $timestamp ) || abs( time() - (int) $timestamp ) > 300 || ! preg_match( '/^[a-f0-9-]{16,64}$/i', $nonce ) ) {
			return new WP_Error( 'stockland_developer_callback_invalid', 'Invalid callback authentication envelope.', array( 'status' => 401 ) );
		}
		$expected = hash_hmac( 'sha256', $timestamp . '.' . $nonce . '.' . $raw, $secret );
		if ( ! hash_equals( $expected, $signature ) ) { return new WP_Error( 'stockland_developer_callback_signature', 'Callback signature rejected.', array( 'status' => 401 ) ); }
		$replay_key = 'stockland_dev_cb_' . hash( 'sha256', $nonce );
		if ( get_transient( $replay_key ) ) { return new WP_Error( 'stockland_developer_callback_replay', 'Callback nonce has already been used.', array( 'status' => 409 ) ); }
		set_transient( $replay_key, 1, 10 * MINUTE_IN_SECONDS );
		$body = $request->get_json_params();
		if ( ! is_array( $body ) || empty( $body['task_id'] ) || empty( $body['status'] ) ) { return new WP_Error( 'stockland_developer_callback_body', 'Callback task and status are required.', array( 'status' => 400 ) ); }
		$status = sanitize_key( $body['status'] );
		if ( ! in_array( $status, array( 'running', 'awaiting_review', 'completed', 'failed' ), true ) ) { return new WP_Error( 'stockland_developer_callback_status', 'Callback status is invalid.', array( 'status' => 400 ) ); }
		$patch = array( 'status' => $status, 'message' => isset( $body['message'] ) ? sanitize_textarea_field( (string) $body['message'] ) : 'Runner status updated.' );
		if ( isset( $body['branch'] ) && preg_match( '/^agent\/[a-f0-9-]{8,48}$/', (string) $body['branch'] ) ) { $patch['branch'] = (string) $body['branch']; }
		if ( isset( $body['commit'] ) && preg_match( '/^[a-f0-9]{40}$/', (string) $body['commit'] ) ) { $patch['commit'] = (string) $body['commit']; }
		if ( isset( $body['pull_request'] ) ) {
			$url = esc_url_raw( (string) $body['pull_request'] );
			if ( 0 === strpos( $url, 'https://github.com/' . self::REPOSITORY . '/pull/' ) ) { $patch['pull_request'] = $url; }
		}
		if ( isset( $body['artifact_sha256'] ) && preg_match( '/^[a-f0-9]{64}$/', (string) $body['artifact_sha256'] ) ) { $patch['artifact_sha256'] = (string) $body['artifact_sha256']; }
		if ( isset( $body['workflow_run_url'] ) ) {
			$run_url = esc_url_raw( (string) $body['workflow_run_url'] );
			if ( 0 === strpos( $run_url, 'https://github.com/' . self::REPOSITORY . '/actions/runs/' ) ) { $patch['workflow_run_url'] = $run_url; }
		}
		$this->update_task( sanitize_text_field( (string) $body['task_id'] ), $patch );
		return rest_ensure_response( array( 'received' => true ) );
	}

	private function update_task( $task_id, $patch ) {
		$tasks = get_option( self::TASK_OPTION, array() );
		if ( ! is_array( $tasks ) ) { return false; }
		$found = false;
		foreach ( $tasks as $index => $task ) {
			if ( isset( $task['task_id'] ) && hash_equals( (string) $task['task_id'], (string) $task_id ) ) {
				$tasks[ $index ] = array_merge( $task, $patch, array( 'updated_at' => current_time( 'mysql', true ) ) );
				$found = true;
				break;
			}
		}
		if ( $found ) { update_option( self::TASK_OPTION, $tasks, false ); }
		return $found;
	}

	private function agent_definitions() {
		$agents = get_option( self::AGENT_OPTION, array() );
		return is_array( $agents ) ? $agents : array();
	}

	private function registered_capability_names() {
		return array(
			'stockland_product_search', 'stockland_inventory_get_stock',
			'stockland_pos_list_import_jobs', 'stockland_pos_get_import_job',
			'stockland_management_dashboard', 'stockland_agent_prepare_workflow_brief',
		);
	}

	private function secret_value( $name ) {
		if ( defined( $name ) ) { return trim( (string) constant( $name ) ); }
		$value = getenv( $name );
		return false === $value ? '' : trim( (string) $value );
	}
}

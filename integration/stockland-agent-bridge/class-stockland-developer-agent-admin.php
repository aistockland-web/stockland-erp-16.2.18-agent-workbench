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
	const BASE_REF = 'upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30';
	const TASK_LIMIT = 50;

	public function boot() {
		add_action( 'stockland_erp_frontend_footer', array( $this, 'render_frontend_workbench' ), 20 );
		add_action( 'rest_api_init', array( $this, 'register_routes' ) );
	}

	/** True only for the Stockland Owner or a WordPress platform administrator. */
	private function can_manage_agent_workbench() {
		return current_user_can( 'stockland_owner' ) || current_user_can( 'manage_options' );
	}

	/** Render the Owner workbench in the standalone Stockland ERP frontend. */
	public function render_frontend_workbench() {
		if ( ! is_user_logged_in() || ! $this->can_manage_agent_workbench() ) {
			return;
		}
		$plugin_file = dirname( __DIR__ ) . '/stockland-inventory.php';
		$css_url = add_query_arg( 'ver', '0.3.0', plugins_url( 'assets/admin-agent.css', $plugin_file ) );
		$js_url = add_query_arg( 'ver', '0.3.0', plugins_url( 'assets/admin-agent.js', $plugin_file ) );
		$attributes = array(
			'data-status-url' => esc_url( rest_url( self::NS . '/developer/status' ) ),
			'data-tasks-url' => esc_url( rest_url( self::NS . '/developer/tasks' ) ),
			'data-configuration-url' => esc_url( rest_url( self::NS . '/configuration/agents' ) ),
			'data-nonce' => wp_create_nonce( 'wp_rest' ),
			'data-repository' => self::REPOSITORY,
			'data-base-ref' => self::BASE_REF,
		);
		echo '<link rel="stylesheet" id="stockland-admin-agent-css" href="' . esc_url( $css_url ) . '" media="all" />';
		?>
		<div id="slAdminAgentWorkbench" class="sl-admin-agent-overlay" hidden aria-hidden="true"
			<?php foreach ( $attributes as $name => $value ) : ?>
				<?php echo esc_attr( $name ); ?>="<?php echo esc_attr( $value ); ?>"
			<?php endforeach; ?>>
			<div class="sl-admin-agent-dialog" role="dialog" aria-modal="true" aria-labelledby="slAdminAgentTitle">
				<header class="sl-admin-agent-header">
					<div><span>STOCKLAND ETHIOPIA · OWNER WORKSPACE</span><h2 id="slAdminAgentTitle">ERP Developer Agent</h2></div>
					<button type="button" class="sl-admin-agent-close" id="slAdminAgentClose" aria-label="Close Agent Workbench">×</button>
				</header>
				<nav class="sl-admin-agent-tabs" aria-label="Agent administration">
					<button type="button" data-agent-tab="developer" class="active" aria-selected="true">Developer Agent</button>
					<button type="button" data-agent-tab="configuration" aria-selected="false">Agent Configuration Room</button>
				</nav>
				<section class="sl-admin-agent-view" data-agent-view="developer">
					<h3>Develop and upgrade Stockland ERP</h3>
					<p class="description">Describe a frontend, backend, API, or business-module change. The Developer Agent inspects the existing ERP, develops in an isolated versioned branch, runs tests, and prepares one integrated upgrade for this ERP.</p>
					<div class="sl-admin-agent-status" id="slDevStatus" role="status">Checking developer runner configuration…</div>
					<section class="sl-admin-agent-card"><h4>New development task</h4>
						<label for="slDevRequest"><strong>What should change in Stockland ERP?</strong></label>
						<textarea id="slDevRequest" rows="5" maxlength="14000" placeholder="Example: Add a complete manufacturing workflow to this ERP, integrated with Product Master, Central Warehouse, costing, accounting and reports."></textarea>
						<label for="slDevSpec"><strong>API / OpenAPI / JSON / JSON Schema / sample payload (optional)</strong></label>
						<textarea id="slDevSpec" rows="4" maxlength="16000" placeholder="Paste an API specification or JSON configuration. Do not paste passwords, API keys or live customer/employee data."></textarea>
						<p><button class="sl-admin-agent-primary" id="slDevSubmit" type="button">Start development</button> <span id="slDevSubmitStatus" aria-live="polite"></span></p>
					</section>
					<section class="sl-admin-agent-card"><h4>Development task history</h4><button type="button" class="sl-admin-agent-secondary" id="slDevRefresh">Refresh</button><div id="slDevTasks" aria-live="polite">Loading tasks…</div></section>
					<p class="description">The build runner uses an isolated workspace and synthetic test data. Production release follows Stockland backup, authorization, health-check and rollback controls.</p>
				</section>
				<section class="sl-admin-agent-view" data-agent-view="configuration" hidden>
					<h3>Configure operational specialists</h3>
					<p class="description">Create and maintain business-agent definitions using validated JSON. Only capabilities implemented and registered in Stockland ERP can be assigned.</p>
					<section class="sl-admin-agent-card"><h4>Agent definition</h4>
						<textarea id="slAgentDefinition" rows="16" spellcheck="false"></textarea>
						<p><button type="button" class="sl-admin-agent-primary" id="slAgentSave">Validate and save agent</button> <button type="button" class="sl-admin-agent-secondary" id="slAgentLoadExample">Load example</button> <span id="slAgentSaveStatus" aria-live="polite"></span></p>
					</section>
					<section class="sl-admin-agent-card"><h4>Registered operational agents</h4><button type="button" class="sl-admin-agent-secondary" id="slAgentRefresh">Refresh</button><div id="slAgentList">Loading agents…</div></section>
					<p class="description">Configuration combines existing capabilities. A missing API, device driver, data model or business process is developed once through the Developer Agent, then becomes reusable here.</p>
				</section>
			</div>
		</div>
		<script id="stockland-admin-agent-js" src="<?php echo esc_url( $js_url ); ?>" defer></script>
		<?php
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
		if ( ! is_user_logged_in() ) {
			return new WP_Error( 'stockland_developer_login_required', 'Sign in to Stockland ERP first.', array( 'status' => 401 ) );
		}
		return $this->can_manage_agent_workbench()
			? true
			: new WP_Error( 'stockland_developer_forbidden', 'The Developer Agent and Agent Configuration Room are restricted to the Stockland Owner.', array( 'status' => 403 ) );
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
			return new WP_Error( 'stockland_agent_config_invalid_fields', 'The agent needs a valid id, name, purpose, domain and a currently supported A0/A1 action tier.', array( 'status' => 400 ) );
		}
		$allowed_roles = array( 'owner', 'management', 'branch_manager', 'sales_employee', 'warehouse_employee', 'warehouse_manager', 'auditor' );
		foreach ( $roles as $role ) {
			if ( ! in_array( $role, $allowed_roles, true ) ) { return new WP_Error( 'stockland_agent_config_invalid_role', 'One or more roles are not in the Stockland agent role allowlist.', array( 'status' => 400 ) ); }
		}
		$known = $this->registered_capability_names();
		foreach ( $caps as $capability ) {
			if ( ! in_array( $capability, $known, true ) ) { return new WP_Error( 'stockland_agent_config_unknown_capability', 'Unknown capability: ' . $capability . '. Implement and register it before assigning it to an agent.', array( 'status' => 400 ) ); }
		}
		$registered_providers = class_exists( 'Stockland_Agent_Provider_Config' ) ? Stockland_Agent_Provider_Config::registered_adapter_ids() : array();
		if ( ! in_array( $provider, $registered_providers, true ) ) {
			return new WP_Error( 'stockland_agent_config_provider_invalid', 'Select an installed provider adapter registered by the ERP.', array( 'status' => 400 ) );
		}
		$agents = $this->agent_definitions();
		$version = isset( $agents[ $id ]['version'] ) ? (int) $agents[ $id ]['version'] + 1 : 1;
		$agents[ $id ] = array(
			'id' => $id, 'name' => $name, 'purpose' => $purpose, 'domain' => $domain,
			'roles' => $roles, 'capabilities' => $caps, 'provider' => $provider,
			'action_tier' => $tier, 'enabled' => $enabled, 'version' => $version,
			'updated_at' => current_time( 'mysql', true ), 'updated_by' => get_current_user_id(),
			'status' => $enabled ? 'active' : 'paused',
		);
		update_option( self::AGENT_OPTION, $agents, false );
		return rest_ensure_response( array( 'agent' => $agents[ $id ], 'message' => $enabled ? 'Validated and saved as an active operational-agent definition.' : 'Validated and saved as a paused operational-agent definition.' ) );
	}

	/** Atomically consume a signed callback nonce and prune at most 100 expired records. */
	private function consume_callback_nonce( $nonce ) {
		$key = 'stockland_dev_cb_' . hash( 'sha256', (string) $nonce );
		$expires_at = time() + 600;
		if ( ! add_option( $key, $expires_at, '', false ) ) {
			if ( null !== get_option( $key, null ) ) {
				return false;
			}
			return new WP_Error( 'stockland_developer_callback_nonce_store', 'The callback replay guard could not record this nonce.', array( 'status' => 503 ) );
		}
		global $wpdb;
		$prefix = $wpdb->esc_like( 'stockland_dev_cb_' ) . '%';
		$wpdb->query(
			$wpdb->prepare(
				"DELETE FROM {$wpdb->options} WHERE option_name LIKE %s AND CAST(option_value AS UNSIGNED) < %d LIMIT 100",
				$prefix,
				time()
			)
		);
		return true;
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
		$nonce_result = $this->consume_callback_nonce( $nonce );
		if ( is_wp_error( $nonce_result ) ) { return $nonce_result; }
		if ( false === $nonce_result ) { return new WP_Error( 'stockland_developer_callback_replay', 'Callback nonce has already been used.', array( 'status' => 409 ) ); }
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
		$agents = array();
		$defaults_path = trailingslashit( STOCKLAND_PLUGIN_DIR ) . 'includes/operational-agent-defaults.json';
		if ( is_file( $defaults_path ) && is_readable( $defaults_path ) ) {
			$raw = file_get_contents( $defaults_path ); // phpcs:ignore WordPress.WP.AlternativeFunctions.file_get_contents_file_get_contents -- Bundled read-only defaults.
			$decoded = is_string( $raw ) ? json_decode( $raw, true ) : null;
			if ( is_array( $decoded ) && isset( $decoded['agents'] ) && is_array( $decoded['agents'] ) ) {
				foreach ( $decoded['agents'] as $definition ) {
					if ( ! is_array( $definition ) || empty( $definition['id'] ) ) { continue; }
					$id = sanitize_key( $definition['id'] );
					if ( '' !== $id ) { $agents[ $id ] = $definition; }
				}
			}
		}
		$overrides = get_option( self::AGENT_OPTION, array() );
		if ( is_array( $overrides ) ) {
			foreach ( $overrides as $id => $definition ) {
				if ( ! is_array( $definition ) || empty( $definition['id'] ) || sanitize_key( $definition['id'] ) !== $id ) { continue; }
				$agents[ $id ] = array_merge( isset( $agents[ $id ] ) ? $agents[ $id ] : array(), $definition );
			}
		}
		return $agents;
	}

	private function registered_capability_names() {
		return array(
			'stockland_product_search',
			'stockland_inventory_get_stock',
			'stockland_pos_list_import_jobs',
			'stockland_pos_get_import_job',
			'stockland_management_dashboard',
			'stockland_agent_prepare_workflow_brief',
		);
	}


	private function secret_value( $name ) {
		if ( defined( $name ) ) { return trim( (string) constant( $name ) ); }
		$value = getenv( $name );
		return false === $value ? '' : trim( (string) $value );
	}
}

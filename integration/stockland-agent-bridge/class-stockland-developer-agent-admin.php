<?php
require_once __DIR__ . '/class-stockland-agent-registry-store.php';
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
	const BASE_REF = 'main';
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
			'data-registry-url' => esc_url( rest_url( self::NS . '/configuration/agents/registry' ) ),
			'data-registry-preview-url' => esc_url( rest_url( self::NS . '/configuration/agents/registry/preview' ) ),
			'data-registry-rollback-url' => esc_url( rest_url( self::NS . '/configuration/agents/registry/rollback' ) ),
			'data-provider-url' => esc_url( rest_url( self::NS . '/configuration/provider' ) ),
			'data-provider-test-url' => esc_url( rest_url( self::NS . '/configuration/provider/test' ) ),
			'data-observability-url' => esc_url( rest_url( 'stockland-agent/v1/observability' ) ),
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
			<div class="sl-admin-agent-dialog" tabindex="-1" role="dialog" aria-modal="true" aria-labelledby="slAdminAgentTitle">
				<header class="sl-admin-agent-header">
					<div><span>STOCKLAND ETHIOPIA · OWNER WORKSPACE</span><h2 id="slAdminAgentTitle">ERP Developer Agent</h2></div>
					<button type="button" class="sl-admin-agent-close" id="slAdminAgentClose" aria-label="Close Agent Workbench">×</button>
				</header>
				<nav class="sl-admin-agent-tabs" aria-label="Agent administration">
					<button type="button" data-agent-tab="developer" class="active" aria-selected="true">Developer Agent</button>
					<button type="button" data-agent-tab="configuration" aria-selected="false">Agent Configuration Room</button>
					<button type="button" data-agent-tab="observability" aria-selected="false">Runtime observability</button>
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
					<p class="description">The generic Stockland assistant does not depend on named profiles. Import a complete v2 JSON registry to replace all optional specialists. Profiles may select implemented capabilities but cannot create permissions, routes, SQL or provider credentials.</p>
					<section class="sl-admin-agent-card" id="slProviderCard">
						<h4>AI provider and API connection</h4>
						<p class="description">Connect the assistant to your AI provider. The API key is stored encrypted on this server, is never shown again and never reaches the browser. Values fixed by server configuration are shown as locked.</p>
						<div class="sl-provider-grid">
							<label for="slProvAdapter"><strong>Provider adapter</strong></label><select id="slProvAdapter"></select>
							<label for="slProvEndpoint"><strong>Endpoint (https)</strong></label><input type="url" id="slProvEndpoint" autocomplete="off" placeholder="https://api.example.com/v1/responses" />
							<label for="slProvModel"><strong>Model</strong></label><input type="text" id="slProvModel" autocomplete="off" maxlength="120" />
							<label for="slProvTranscription"><strong>Transcription model (optional)</strong></label><input type="text" id="slProvTranscription" autocomplete="off" maxlength="120" />
							<label for="slProvRealtime"><strong>Realtime voice model (optional)</strong></label><input type="text" id="slProvRealtime" autocomplete="off" maxlength="120" />
							<label for="slProvKey"><strong>API key</strong></label><input type="password" id="slProvKey" autocomplete="new-password" spellcheck="false" placeholder="Leave empty to keep the saved key" />
							<label for="slProvEnabled"><strong>Assistant enabled</strong></label><label class="sl-provider-check"><input type="checkbox" id="slProvEnabled" /> Allow staff to use the assistant</label>
						</div>
						<p class="sl-provider-actions"><button type="button" class="sl-admin-agent-primary" id="slProvSave">Save provider settings</button>
							<button type="button" class="sl-admin-agent-secondary" id="slProvTest">Test saved connection</button>
							<button type="button" class="sl-admin-agent-secondary" id="slProvClearKey">Remove saved key</button>
							<span id="slProvStatus" role="status" aria-live="polite">Save settings before testing. The test uses the saved server-side endpoint, model and key.</span></p>
					</section>
					<section class="sl-admin-agent-card sl-agent-registry-card">
						<h4>Complete replaceable agent registry · v2</h4>
						<p class="description">Export the current configuration, let Codex prepare a replacement JSON, import it here, preview the exact changes, then replace the complete set or restore an earlier revision.</p>
						<div class="sl-agent-registry-toolbar">
							<button type="button" class="sl-admin-agent-secondary" id="slAgentRegistryRefresh">Load current registry</button>
							<button type="button" class="sl-admin-agent-secondary" id="slAgentRegistryImportButton">Import JSON file</button>
							<button type="button" class="sl-admin-agent-secondary" id="slAgentRegistryExport">Export current JSON</button>
							<input type="file" id="slAgentRegistryFile" accept=".json,application/json" hidden />
						</div>
						<div class="sl-agent-registry-meta" id="slAgentRegistryMeta" aria-live="polite">Loading current registry…</div>
						<label for="slAgentRegistryJson"><strong>Complete registry JSON</strong></label>
						<textarea id="slAgentRegistryJson" rows="18" spellcheck="false" autocomplete="off" autocapitalize="off" placeholder='{"schema_version":"2.0.0","registry_id":"stockland-operational-agents","revision":0,"profiles":[]}'></textarea>
						<div class="sl-agent-registry-toolbar">
							<button type="button" class="sl-admin-agent-secondary" id="slAgentRegistryPreview">Validate and preview changes</button>
							<button type="button" class="sl-admin-agent-primary" id="slAgentRegistryReplace" disabled>Replace complete agent set</button>
						</div>
						<pre class="sl-agent-registry-diff" id="slAgentRegistryDiff" aria-live="polite">Load the current registry, then import or edit a complete JSON replacement.</pre>
						<p><label for="slAgentRegistryRollbackRevision"><strong>Rollback to saved revision</strong></label>
							<select id="slAgentRegistryRollbackRevision"><option value="">No saved revision selected</option></select>
							<button type="button" class="sl-admin-agent-secondary" id="slAgentRegistryRollback">Restore selected revision</button>
						</p>
						<span id="slAgentRegistryStatus" aria-live="polite"></span>
					</section>
					<section class="sl-admin-agent-card"><h4>Single specialist editor</h4>
						<textarea id="slAgentDefinition" rows="16" spellcheck="false"></textarea>
						<p><button type="button" class="sl-admin-agent-primary" id="slAgentSave">Validate and save agent</button> <button type="button" class="sl-admin-agent-secondary" id="slAgentLoadExample">Load example</button> <span id="slAgentSaveStatus" aria-live="polite"></span></p>
					</section>
					<section class="sl-admin-agent-card"><h4>Registered operational agents</h4><button type="button" class="sl-admin-agent-secondary" id="slAgentRefresh">Refresh</button><div id="slAgentList">Loading agents…</div></section>
					<p class="description">Configuration combines existing capabilities. A missing API, device driver, data model or business process is developed once through the Developer Agent, then becomes reusable here.</p>
				</section>
				<section class="sl-admin-agent-view" data-agent-view="observability" hidden>
					<h3>Agent runtime observability</h3>
					<p class="description">Owner-only operational telemetry. It stores request identifiers, role-authorized specialist/tool IDs, status, duration and error codes. Prompts, replies, file contents, attachments and provider request/response bodies are not stored here. Events are retained for up to 90 days.</p>
					<section class="sl-admin-agent-card"><h4>Last 24 hours</h4><button type="button" class="sl-admin-agent-secondary" id="slAgentObservabilityRefresh">Refresh metrics</button><div id="slAgentObservabilitySummary" aria-live="polite">Loading telemetry…</div></section>
					<section class="sl-admin-agent-card"><h4>Recent Agent events</h4><div id="slAgentObservabilityEvents" aria-live="polite">Loading events…</div></section>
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
		register_rest_route( self::NS, '/configuration/agents/registry', array(
			array( 'methods' => WP_REST_Server::READABLE, 'callback' => array( $this, 'get_agent_registry' ), 'permission_callback' => array( $this, 'admin_permission' ) ),
			array( 'methods' => WP_REST_Server::CREATABLE, 'callback' => array( $this, 'replace_agent_registry' ), 'permission_callback' => array( $this, 'admin_permission' ) ),
		) );
		register_rest_route( self::NS, '/configuration/agents/registry/preview', array(
			'methods' => WP_REST_Server::CREATABLE,
			'callback' => array( $this, 'preview_agent_registry' ),
			'permission_callback' => array( $this, 'admin_permission' ),
		) );
		register_rest_route( self::NS, '/configuration/agents/registry/rollback', array(
			'methods' => WP_REST_Server::CREATABLE,
			'callback' => array( $this, 'rollback_agent_registry' ),
			'permission_callback' => array( $this, 'admin_permission' ),
		) );
		register_rest_route( self::NS, '/configuration/provider', array(
			array( 'methods' => WP_REST_Server::READABLE, 'callback' => array( $this, 'get_provider_settings' ), 'permission_callback' => array( $this, 'admin_permission' ) ),
			array( 'methods' => WP_REST_Server::CREATABLE, 'callback' => array( $this, 'save_provider_settings' ), 'permission_callback' => array( $this, 'admin_permission' ) ),
		) );
		register_rest_route( self::NS, '/configuration/provider/test', array( 'methods' => WP_REST_Server::CREATABLE, 'callback' => array( $this, 'test_provider_connection' ), 'permission_callback' => array( $this, 'admin_permission' ) ) );
		register_rest_route( self::NS, '/developer/callback', array( 'methods' => WP_REST_Server::CREATABLE, 'callback' => array( $this, 'runner_callback' ), 'permission_callback' => '__return_true' ) );
	}

	public function get_provider_settings() {
		return rest_ensure_response( array( 'provider' => Stockland_Agent_Provider_Config::settings_view() ) );
	}

	/** Test only the saved server-side provider configuration; never accept a key from the browser. */
	public function test_provider_connection( WP_REST_Request $request ) {
		$adapter = Stockland_Agent_Provider_Config::make_adapter( null );
		if ( is_wp_error( $adapter ) ) { return $adapter; }
		if ( ! method_exists( $adapter, 'test_connection' ) ) {
			return new WP_Error( 'stockland_provider_test_unsupported', 'The installed provider adapter does not expose a connection test.', array( 'status' => 501 ) );
		}
		$result = $adapter->test_connection();
		if ( is_wp_error( $result ) ) { return $result; }
		if ( class_exists( 'Stockland_Audit' ) ) {
			Stockland_Audit::log( get_current_user_id(), null, 'PROVIDER_CONNECTION_TEST', null, null, '', 'SUCCESS', 'AI provider connection test succeeded; credential and payload were not logged', 'agent_provider' );
		}
		return rest_ensure_response( array(
			'ok' => true,
			'provider' => Stockland_Agent_Provider_Config::adapter_id(),
			'model' => Stockland_Agent_Provider_Config::model(),
			'request_id' => sanitize_text_field( (string) ( $result['request_id'] ?? '' ) ),
			'tested_at' => current_time( 'mysql' ),
			'message' => 'Provider connection and selected model test completed successfully.',
		) );
	}

	public function save_provider_settings( WP_REST_Request $request ) {
		$result = Stockland_Agent_Provider_Config::save_settings( $request->get_json_params() );
		if ( is_wp_error( $result ) ) {
			return $result;
		}
		if ( class_exists( 'Stockland_Audit' ) ) {
			Stockland_Audit::log( get_current_user_id(), null, 'SETTING_UPDATE', null, null, '', '', 'AI provider settings changed (API key never logged)', 'agent_provider' );
		}
		return rest_ensure_response( array( 'provider' => $result ) );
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
		$registry = Stockland_Agent_Registry_Store::load( $this->registered_capability_names() );
		if ( is_wp_error( $registry ) ) {
			return $registry;
		}
		$agents = array();
		foreach ( (array) $registry['profiles'] as $profile ) {
			if ( is_array( $profile ) && ! empty( $profile['id'] ) ) {
				$agents[ sanitize_key( $profile['id'] ) ] = $profile;
			}
		}
		return rest_ensure_response( array(
			'agents' => $agents,
			'capabilities' => $this->registered_capability_names(),
			'registry_revision' => (int) $registry['revision'],
		) );
	}

	/** Return the exact live registry and its complete rollback metadata. */
	public function get_agent_registry() {
		$registry = Stockland_Agent_Registry_Store::load( $this->registered_capability_names() );
		if ( is_wp_error( $registry ) ) {
			return $registry;
		}
		$encoded = wp_json_encode( $registry );
		return rest_ensure_response( array(
			'registry' => $registry,
			'revision' => (int) $registry['revision'],
			'sha256' => hash( 'sha256', is_string( $encoded ) ? $encoded : '' ),
			'history' => Stockland_Agent_Registry_Store::history(),
			'capabilities' => $this->registered_capability_names(),
		) );
	}

	/** Validate a whole registry and return the Owner-visible diff without writing. */
	public function preview_agent_registry( WP_REST_Request $request ) {
		$body = $request->get_json_params();
		if ( ! is_array( $body ) || ! isset( $body['registry'], $body['expected_revision'] ) || ! is_array( $body['registry'] ) ) {
			return new WP_Error( 'stockland_agent_registry_preview_invalid', 'Submit registry JSON and expected_revision.', array( 'status' => 400 ) );
		}
		$result = Stockland_Agent_Registry_Store::preview(
			$body['registry'],
			absint( $body['expected_revision'] ),
			$this->registered_capability_names()
		);
		return is_wp_error( $result ) ? $result : rest_ensure_response( $result );
	}

	/** Replace the entire named-agent set after preview and explicit Owner confirmation. */
	public function replace_agent_registry( WP_REST_Request $request ) {
		$body = $request->get_json_params();
		if ( ! is_array( $body ) || ! isset( $body['registry'], $body['expected_revision'] ) || ! is_array( $body['registry'] ) ) {
			return new WP_Error( 'stockland_agent_registry_replace_invalid', 'Submit registry JSON and expected_revision.', array( 'status' => 400 ) );
		}
		$result = Stockland_Agent_Registry_Store::replace(
			$body['registry'],
			absint( $body['expected_revision'] ),
			$this->registered_capability_names(),
			get_current_user_id()
		);
		return is_wp_error( $result ) ? $result : rest_ensure_response( array_merge( $result, array( 'message' => 'The complete Stockland operational-agent registry was atomically replaced. The generic assistant remains available.' ) ) );
	}

	/** Restore a recorded previous registry as a new revision, never rewrite history. */
	public function rollback_agent_registry( WP_REST_Request $request ) {
		$body = $request->get_json_params();
		if ( ! is_array( $body ) || ! isset( $body['target_revision'], $body['expected_revision'] ) ) {
			return new WP_Error( 'stockland_agent_registry_rollback_invalid', 'Submit target_revision and expected_revision.', array( 'status' => 400 ) );
		}
		$result = Stockland_Agent_Registry_Store::rollback(
			absint( $body['target_revision'] ),
			absint( $body['expected_revision'] ),
			$this->registered_capability_names(),
			get_current_user_id()
		);
		return is_wp_error( $result ) ? $result : rest_ensure_response( array_merge( $result, array( 'message' => 'The previous registry revision was restored as a new current revision.' ) ) );
	}

	public function save_agent( WP_REST_Request $request ) {
		$agent = $request->get_json_params();
		if ( ! is_array( $agent ) ) {
			return new WP_Error( 'stockland_agent_config_invalid', 'Submit one JSON agent object.', array( 'status' => 400 ) );
		}
		$allowed_fields = array( 'id', 'name', 'purpose', 'domain', 'roles', 'capabilities', 'provider', 'action_tier', 'enabled', 'instructions', 'language_preferences', 'modality_preferences' );
		$unexpected_fields = array_diff( array_keys( $agent ), $allowed_fields );
		if ( ! empty( $unexpected_fields ) ) {
			return new WP_Error( 'stockland_agent_config_unknown_fields', 'Unsupported agent fields: ' . implode( ', ', array_map( 'sanitize_key', $unexpected_fields ) ), array( 'status' => 400 ) );
		}
		$provider = isset( $agent['provider'] ) ? sanitize_key( (string) $agent['provider'] ) : '';
		if ( '' !== $provider && $provider !== Stockland_Agent_Provider_Config::adapter_id() ) {
			return new WP_Error( 'stockland_agent_config_provider_invalid', 'Select a server-installed provider adapter. Agent JSON cannot install or redirect a provider.', array( 'status' => 400 ) );
		}
		$current = Stockland_Agent_Registry_Store::load( $this->registered_capability_names() );
		if ( is_wp_error( $current ) ) {
			return $current;
		}
		$id = sanitize_key( (string) ( $agent['id'] ?? '' ) );
		$profiles = array();
		$existing = false;
		foreach ( (array) $current['profiles'] as $profile ) {
			if ( isset( $profile['id'] ) && $profile['id'] === $id ) {
				$existing = $profile;
				continue;
			}
			$profiles[] = $profile;
		}
		$old_version = isset( $existing['version'] ) ? (string) $existing['version'] : '0.0.0';
		$version_parts = array_map( 'absint', explode( '.', $old_version ) );
		$patch = isset( $version_parts[2] ) ? $version_parts[2] + 1 : 1;
		$version = ( $version_parts[0] ?? 1 ) . '.' . ( $version_parts[1] ?? 0 ) . '.' . $patch;
		$profile = array(
			'id' => $id,
			'version' => $version,
			'name' => (string) ( $agent['name'] ?? '' ),
			'purpose' => (string) ( $agent['purpose'] ?? '' ),
			'domain' => (string) ( $agent['domain'] ?? '' ),
			'roles' => (array) ( $agent['roles'] ?? array() ),
			'capabilities' => (array) ( $agent['capabilities'] ?? array() ),
			'action_tier' => (string) ( $agent['action_tier'] ?? 'A1' ),
			'enabled' => rest_sanitize_boolean( $agent['enabled'] ?? false ),
			'instructions' => (string) ( $agent['instructions'] ?? '' ),
		);
		foreach ( array( 'language_preferences', 'modality_preferences' ) as $optional ) {
			if ( isset( $agent[ $optional ] ) ) {
				$profile[ $optional ] = $agent[ $optional ];
			}
		}
		$profiles[] = $profile;
		$next = $current;
		$next['profiles'] = $profiles;
		$result = Stockland_Agent_Registry_Store::replace(
			$next,
			(int) $current['revision'],
			$this->registered_capability_names(),
			get_current_user_id()
		);
		if ( is_wp_error( $result ) ) {
			return $result;
		}
		return rest_ensure_response( array(
			'agent' => $profile,
			'registry' => $result['registry'],
			'diff' => $result['diff'],
			'message' => 'Validated and saved this specialist as a new revision of the replaceable registry. The generic Stockland assistant remains independent.',
		) );
	}

	/**
	 * Atomically consume a signed-runner callback nonce to reject replayed deliveries.
	 *
	 * WordPress option_name has a unique index; add_option() makes this a
	 * single-winner operation when callbacks arrive concurrently.
	 */
	private function consume_callback_nonce( $nonce ) {
		$nonce = sanitize_text_field( (string) $nonce );
		if ( ! preg_match( '/^[a-f0-9-]{16,64}$/i', $nonce ) ) {
			return false;
		}
		$key = 'stockland_dev_cb_' . hash( 'sha256', $nonce );
		if ( ! add_option( $key, time(), '', false ) ) {
			return false;
		}
		// Keep replay keys slightly longer than the five-minute signature window.
		global $wpdb;
		$cutoff = time() - ( 10 * MINUTE_IN_SECONDS );
		$wpdb->query(
			$wpdb->prepare(
				"DELETE FROM {$wpdb->options} WHERE option_name LIKE %s AND CAST(option_value AS UNSIGNED) < %d",
				$wpdb->esc_like( 'stockland_dev_cb_' ) . '%',
				$cutoff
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
		if ( ! $this->consume_callback_nonce( $nonce ) ) {
			return new WP_Error( 'stockland_developer_callback_replay', 'Callback nonce has already been used.', array( 'status' => 409 ) );
		}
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
		$registry = Stockland_Agent_Registry_Store::load( $this->registered_capability_names() );
		if ( is_wp_error( $registry ) ) {
			return array();
		}
		$agents = array();
		foreach ( (array) $registry['profiles'] as $profile ) {
			if ( ! is_array( $profile ) || empty( $profile['id'] ) ) {
				continue;
			}
			$agents[ sanitize_key( $profile['id'] ) ] = $profile;
		}
		return $agents;
	}

	private function registered_capability_names() {
		if ( class_exists( 'Stockland_Agent_Gateway' ) ) {
			$gateway = new Stockland_Agent_Gateway();
			return $gateway->registered_capability_names();
		}
		return array();
	}


	private function secret_value( $name ) {
		if ( defined( $name ) ) { return trim( (string) constant( $name ) ); }
		$value = getenv( $name );
		return false === $value ? '' : trim( (string) $value );
	}
}

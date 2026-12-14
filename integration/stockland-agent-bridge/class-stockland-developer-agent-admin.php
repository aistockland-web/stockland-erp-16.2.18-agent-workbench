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
	const CONNECTION_OPTION = 'stockland_developer_agent_connection_v1';
	const ASSET_VERSION = '16.2.18-agent-room-2026.12.08.3';

	public function boot() {
		add_action( 'stockland_erp_frontend_footer', array( $this, 'render_frontend_workbench' ), 20 );
		add_action( 'rest_api_init', array( $this, 'register_routes' ) );
	}

	/** Use the active Stockland ERP Owner profile as the business authority source. */
	private function can_manage_agent_workbench() {
		$erp_owner = class_exists( 'Stockland_Authority' ) && Stockland_Authority::is_owner();
		return $erp_owner || current_user_can( 'manage_options' );
	}

	/** Render the Owner workbench in the standalone Stockland ERP frontend. */
	public function render_frontend_workbench() {
		if ( ! is_user_logged_in() || ! $this->can_manage_agent_workbench() ) {
			return;
		}
		$plugin_file = dirname( __DIR__ ) . '/stockland-inventory.php';
		$css_url = add_query_arg( 'ver', self::ASSET_VERSION, plugins_url( 'assets/admin-agent.css', $plugin_file ) );
		$js_url = add_query_arg( 'ver', self::ASSET_VERSION, plugins_url( 'assets/admin-agent.js', $plugin_file ) );
		$attributes = array(
			'data-status-url' => esc_url( rest_url( self::NS . '/developer/status' ) ),
			'data-connection-url' => esc_url( rest_url( self::NS . '/developer/connection' ) ),
			'data-connection-test-url' => esc_url( rest_url( self::NS . '/developer/connection/test' ) ),
			'data-tasks-url' => esc_url( rest_url( self::NS . '/developer/tasks' ) ),
			'data-configuration-url' => esc_url( rest_url( self::NS . '/configuration/agents' ) ),
			'data-providers-url' => esc_url( rest_url( self::NS . '/configuration/providers' ) ),
			'data-provider-test-url' => esc_url( rest_url( self::NS . '/configuration/providers/test' ) ),
			'data-provider-routes-url' => esc_url( rest_url( self::NS . '/configuration/provider-routes' ) ),
			'data-provider-routes-test-url' => esc_url( rest_url( self::NS . '/configuration/provider-routes/test' ) ),
			'data-runtime-provider-url' => esc_url( rest_url( self::NS . '/configuration/runtime-provider' ) ),
			'data-runtime-provider-test-url' => esc_url( rest_url( self::NS . '/configuration/runtime-provider/test' ) ),
			'data-registry-url' => esc_url( rest_url( self::NS . '/configuration/agents/registry' ) ),
			'data-registry-preview-url' => esc_url( rest_url( self::NS . '/configuration/agents/registry/preview' ) ),
			'data-registry-rollback-url' => esc_url( rest_url( self::NS . '/configuration/agents/registry/rollback' ) ),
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
					<section class="sl-admin-agent-card sl-dev-connection-card" id="slDevConnection">
						<div class="sl-dev-connection-heading"><div><h4>Connect the Developer Agent</h4><p class="description">One-time Owner setup. This connects the ERP to its isolated GitHub Actions runner and syncs the existing encrypted OpenRouter account to the runner.</p></div><span class="sl-dev-connection-mark" aria-hidden="true">↗</span></div>
						<div id="slDevConnectionStatus" class="sl-dev-connection-status" role="status" aria-live="polite">Checking GitHub, provider and callback connections…</div>
						<label for="slDevGitHubToken"><strong>GitHub fine-grained access token</strong></label>
						<input id="slDevGitHubToken" type="password" autocomplete="new-password" spellcheck="false" placeholder="Paste the repository-scoped token; leave blank to keep the saved connection">
						<small>Choose only this repository and grant Actions: read/write, Secrets: read/write, and Variables: read/write. The token is encrypted on the ERP server and is never returned to this screen or sent to the AI model.</small>
						<label for="slDevProviderModel"><strong>Developer model</strong></label>
						<input id="slDevProviderModel" type="text" maxlength="120" value="openrouter/free" autocomplete="off" spellcheck="false" placeholder="openrouter/free">
						<small>The runner reuses the OpenRouter key already saved in Agent Configuration Room. Connect and test that provider there first; a second AI key is not required. Use openrouter/free or a free model ID ending in :free; paid model IDs are rejected.</small>
						<div class="sl-dev-connection-actions"><button type="button" class="sl-admin-agent-primary" id="slDevConnect">Connect and sync</button><button type="button" class="sl-admin-agent-secondary" id="slDevConnectionTest">Test connection</button></div>
						<p class="description">The GitHub token is stored encrypted in this ERP. The callback secret and AI-provider key are written to this repository's Actions secrets using GitHub's public-key encryption. No API key or token is placed in the browser bundle.</p>
						<span id="slDevConnectionMessage" role="status" aria-live="polite"></span>
					</section>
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
					<details class="sl-agent-advanced-routes sl-agent-legacy-provider" id="slAgentLegacySharedProvider">
						<summary>Advanced · shared OpenRouter fallback for generic agent sessions</summary>
						<section class="sl-admin-agent-card sl-agent-provider-card" id="slAgentProviderConfig">
						<h4>Shared OpenRouter fallback for generic agent sessions</h4>
						<p class="description">This is a separate shared fallback for generic agent sessions. The five specialist routes above take priority when enabled. OpenRouter is optional and does not control the Cloudflare AI Gateway selection.</p>
						<div class="sl-agent-provider-status" id="slAgentProviderStatus" role="status" aria-live="polite">Loading provider configuration…</div>
						<div class="sl-agent-provider-key">
							<label for="slAgentProviderApiKey"><strong>OpenRouter API key</strong></label>
							<input type="password" id="slAgentProviderApiKey" autocomplete="new-password" spellcheck="false" placeholder="Paste your OpenRouter key; saved encrypted on the ERP server">
							<small>The key is sent only to the authenticated ERP server, encrypted before storage, never returned to the browser and never included in agent profiles or prompts.</small>
						</div>
						<div class="sl-agent-provider-models">
							<label><strong>Product Master model</strong><input type="text" data-agent-model="product-master" value="openrouter/free" spellcheck="false" autocomplete="off"></label>
							<label><strong>Warehouse &amp; Inventory model</strong><input type="text" data-agent-model="warehouse-inventory" value="openrouter/free" spellcheck="false" autocomplete="off"></label>
							<label><strong>Retail &amp; POS model</strong><input type="text" data-agent-model="retail-pos" value="openrouter/free" spellcheck="false" autocomplete="off"></label>
							<label><strong>Procurement &amp; Receiving model</strong><input type="text" data-agent-model="procurement-receiving" value="openrouter/free" spellcheck="false" autocomplete="off"></label>
							<label><strong>Management Intelligence model</strong><input type="text" data-agent-model="management-intelligence" value="openrouter/free" spellcheck="false" autocomplete="off"></label>
						</div>
						<label class="sl-agent-provider-ack"><input type="checkbox" id="slAgentProviderDataAck"> I understand that prompts and any ERP tool results requested by an agent are sent to the selected external model provider. I will use synthetic data for initial tests and only send confidential Stockland data when its provider data-handling terms have been approved.</label>
						<div class="sl-agent-registry-toolbar">
							<button type="button" class="sl-admin-agent-primary" id="slAgentProviderConnect">Connect OpenRouter account</button>
							<button type="button" class="sl-admin-agent-primary" id="slAgentProviderSave">Save provider and model assignments</button>
							<button type="button" class="sl-admin-agent-secondary" id="slAgentProviderTest" disabled>Test all 5 model assignments</button>
						</div>
						<p class="description">Free-model availability and quotas can change. This adapter is text plus guarded ERP function calling; it does not claim image, document, audio, live voice or video support. Keep the existing multimodal provider adapter available when those modalities are required.</p>
						<span id="slAgentProviderMessage" aria-live="polite"></span>
					</section>
					</details>
					<section class="sl-admin-agent-card sl-agent-provider-card" id="slAgentProviderRoutes">
						<h4>Independent provider and router for each of the five specialists</h4>
						<p class="description"><strong>The five text assistants work without an external provider.</strong> The built-in rule-based engine runs inside this ERP and uses each specialist's existing read-only permissions. It supports selected product, stock, POS-status, supplier, purchase-order, dashboard and document lookups; it is not a language model. Documents, images, camera, recorded audio and live voice require a separately configured optional provider. External routes below replace the built-in engine per specialist when enabled.</p>
						<p class="description">Import a complete route JSON to assign a separate OpenAI-compatible HTTPS endpoint, provider label, model and API token to each specialist. This supports Cloudflare Workers AI, OpenRouter, OpenAI-compatible services and your own router domain. Credentials are encrypted on this ERP server and never returned. The route must support function/tool calling. Use the multimodal provider section separately for camera, documents, audio and live voice.</p>
						<div id="slAgentProviderRoutesStatus" class="sl-agent-provider-status" role="status" aria-live="polite">Loading five-agent route settings…</div>
						<fieldset class="sl-agent-quick-connect" id="slAgentQuickConnect">
							<legend><strong>First-time provider setup · all five Stockland specialists</strong></legend>
							<p class="description">Choose a provider, confirm its endpoint and model, save the credential securely, and run a real harmless function-calling test for each specialist. Only specialists that pass are enabled. Cloudflare is the prefilled option, not a requirement; Stockland ERP and its business data remain on the ERP server.</p>
							<label for="slAgentQuickProvider"><strong>Provider</strong></label>
							<select id="slAgentQuickProvider">
								<option value="openai_responses">OpenAI Responses · five independent GPT models</option>
								<option value="cloudflare_gateway" selected>Cloudflare AI Gateway · Workers AI</option>
								<option value="stockland_router">Stockland optional Workers AI router</option>
								<option value="openrouter">OpenRouter · OpenAI-compatible</option>
								<option value="anthropic">Anthropic Messages</option>
								<option value="custom">Other OpenAI-compatible endpoint</option>
							</select>
							<div id="slAgentCloudflareFields" class="sl-agent-cloudflare-fields">
								<label for="slAgentQuickAccount"><strong>Cloudflare Account ID · editable</strong></label>
								<input type="text" id="slAgentQuickAccount" maxlength="64" spellcheck="false" autocomplete="off" value="e74b389577416bb02b84ee0027581ce9">
								<label for="slAgentQuickGateway"><strong>AI Gateway name · editable</strong></label>
								<input type="text" id="slAgentQuickGateway" maxlength="64" spellcheck="false" autocomplete="off" value="default">
								<p class="description">The “default” gateway is a starting value. Change it or the account ID at any time. The ERP does not create, own or depend on a Cloudflare Worker.</p>
								<a class="sl-admin-agent-secondary" href="https://dash.cloudflare.com/" target="_blank" rel="noopener noreferrer">Open Cloudflare dashboard</a>
							</div>
							<label for="slAgentQuickEndpoint"><strong>Provider endpoint · editable HTTPS URL</strong></label>
							<input type="url" id="slAgentQuickEndpoint" autocomplete="off" spellcheck="false" value="https://api.cloudflare.com/client/v4/accounts/e74b389577416bb02b84ee0027581ce9/ai/v1/chat/completions">
							<label for="slAgentQuickModel"><strong>Model ID · editable · must support function calling</strong></label>
							<input type="text" id="slAgentQuickModel" maxlength="160" autocomplete="off" spellcheck="false" value="@cf/meta/llama-3.3-70b-instruct-fp8-fast">
							<input type="hidden" id="slAgentQuickAuthMode" value="cloudflare_ai_gateway_rest">
							<label for="slAgentQuickKey"><strong>Provider API token</strong></label>
							<input type="password" id="slAgentQuickKey" autocomplete="new-password" autocapitalize="off" spellcheck="false" placeholder="Paste the provider token; it is encrypted on this ERP server">
							<p class="description" id="slAgentQuickKeyNote">For Cloudflare AI Gateway REST, use an account token with Workers AI Read. For OpenAI Responses, select the OpenAI option and reuse the Owner-encrypted key in the multimodal provider section below. Credentials are encrypted on this ERP server and never returned to the screen.</p>
							<label class="sl-agent-provider-ack"><input type="checkbox" id="slAgentProviderRoutesDataAck"> I approve sending prompts and requested ERP tool results to the selected external provider, subject to Stockland data policy.</label>
							<button type="button" class="sl-admin-agent-primary" id="slAgentQuickRun">Save provider and test all five specialists</button>
							<p class="description">Testing sends a harmless function-calling probe, not Stockland business records. The routes stay disabled until they pass. If a model, endpoint or credential fails, that specialist stays off and the ERP keeps working normally.</p>
							<pre id="slAgentProviderRoutesMessage" aria-live="polite"></pre>
						</fieldset>
						<details class="sl-agent-advanced-routes" id="slAgentAdvancedRoutes">
							<summary>Advanced · edit separate endpoints, credentials and models for individual agents (JSON)</summary>
							<p class="description">Most setups only need the guided provider selector above. Use this for a different provider per specialist or separate model IDs. Blank API-key values retain the existing encrypted credential.</p>
							<label for="slAgentProviderRoutesJson"><strong>Five-agent provider routes JSON</strong></label>
							<textarea id="slAgentProviderRoutesJson" rows="18" spellcheck="false" autocomplete="off" autocapitalize="off" placeholder='{"schema_version":"1.0.0","routes":{}}'></textarea>
							<div class="sl-agent-registry-toolbar">
								<button type="button" class="sl-admin-agent-secondary" id="slAgentProviderRoutesTemplate">Load Cloudflare AI Gateway example</button>
								<button type="button" class="sl-admin-agent-secondary" id="slAgentProviderRoutesOpenAITemplate">Load OpenAI five-model template</button>
								<button type="button" class="sl-admin-agent-primary" id="slAgentProviderRoutesSave">Save advanced routes</button>
								<button type="button" class="sl-admin-agent-secondary" id="slAgentProviderRoutesTest" disabled>Test saved routes</button>
							</div>
							<p class="description">Advanced routes use the same encrypted credential storage, Owner-only REST endpoints, safe HTTPS transport and live function-calling tests. Changing or removing Cloudflare settings does not disable the ERP.</p>
						</details>
						
					</details>
					<section class="sl-admin-agent-card sl-agent-provider-card" id="slAgentRuntimeProviderConfig">
						<h4>Multimodal provider for the floating inbox</h4>
						<p class="description">Configure the OpenAI Responses and Realtime adapter used by the shared floating inbox. This enables recorded-audio transcription and live speech-to-speech when the server confirms that each configured model and endpoint is available. Your key is encrypted on this ERP server and is never returned to the browser.</p>
						<div id="slAgentRuntimeProviderStatus" class="sl-agent-provider-status" role="status" aria-live="polite">Loading multimodal provider settings…</div>
						<div class="sl-agent-provider-key">
							<label for="slAgentRuntimeProviderApiKey"><strong>OpenAI API key</strong></label>
							<input type="password" id="slAgentRuntimeProviderApiKey" autocomplete="new-password" spellcheck="false" placeholder="Paste the server provider key; leave blank to keep the saved key">
							<small>The key is sent only to the authenticated ERP server. It is encrypted at rest and never sent to browser JavaScript, agent prompts or the provider configuration response.</small>
						</div>
						<div class="sl-agent-provider-models">
							<label><strong>Responses API endpoint</strong><input type="url" id="slAgentRuntimeProviderEndpoint" value="https://api.openai.com/v1/responses" autocomplete="off" spellcheck="false"></label>
							<label><strong>Allowed provider hostnames</strong><input type="text" id="slAgentRuntimeProviderHosts" value="api.openai.com" autocomplete="off" spellcheck="false"></label>
							<label><strong>Responses model</strong><input type="text" id="slAgentRuntimeProviderModel" value="gpt-6.2-sol" maxlength="120" placeholder="Enter a model available to this API key" autocomplete="off" spellcheck="false"></label>
							<label><strong>Recorded-audio transcription model</strong><input type="text" id="slAgentRuntimeTranscriptionModel" value="gpt-transcribe" maxlength="120" autocomplete="off" spellcheck="false"></label>
							<label><strong>Live voice Realtime model</strong><input type="text" id="slAgentRuntimeRealtimeModel" value="gpt-realtime-2.1-mini" maxlength="120" autocomplete="off" spellcheck="false"></label>
						</div>
						<label class="sl-agent-provider-ack"><input type="checkbox" id="slAgentRuntimeProviderEnabled"> Enable the OpenAI multimodal provider as the active Agent runtime.</label>
						<label class="sl-agent-provider-ack"><input type="checkbox" id="slAgentRuntimeProviderDataAck"> I understand that prompts, selected attachments, audio recordings and requested ERP results may be sent to OpenAI for processing. I have reviewed the provider terms and will only submit data permitted by Stockland policy.</label>
						<div class="sl-agent-registry-toolbar">
							<button type="button" class="sl-admin-agent-primary" id="slAgentRuntimeProviderSave">Save multimodal provider</button>
							<button type="button" class="sl-admin-agent-secondary" id="slAgentRuntimeProviderTest" disabled>Test provider connection</button>
						</div>
						<p class="description">Recorded audio uses the Audio Transcriptions API. Live voice uses the Realtime WebRTC call path through the ERP server, keeping the API key server-side. Camera/video controls remain independently gated by the selected provider's declared image and video support.</p>
						<span id="slAgentRuntimeProviderMessage" aria-live="polite"></span>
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
		register_rest_route( self::NS, '/developer/connection', array(
			array( 'methods' => WP_REST_Server::READABLE, 'callback' => array( $this, 'get_developer_connection' ), 'permission_callback' => array( $this, 'admin_permission' ) ),
			array( 'methods' => WP_REST_Server::CREATABLE, 'callback' => array( $this, 'save_developer_connection' ), 'permission_callback' => array( $this, 'admin_permission' ) ),
		) );
		register_rest_route( self::NS, '/developer/connection/test', array( 'methods' => WP_REST_Server::CREATABLE, 'callback' => array( $this, 'test_developer_connection' ), 'permission_callback' => array( $this, 'admin_permission' ) ) );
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
		register_rest_route( self::NS, '/configuration/providers', array(
			array( 'methods' => WP_REST_Server::READABLE, 'callback' => array( $this, 'get_provider_configuration' ), 'permission_callback' => array( $this, 'admin_permission' ) ),
			array( 'methods' => WP_REST_Server::CREATABLE, 'callback' => array( $this, 'save_provider_configuration' ), 'permission_callback' => array( $this, 'admin_permission' ) ),
		) );
		register_rest_route( self::NS, '/configuration/providers/test', array(
			'methods' => WP_REST_Server::CREATABLE,
			'callback' => array( $this, 'test_provider_connection' ),
			'permission_callback' => array( $this, 'admin_permission' ),
		) );
		register_rest_route( self::NS, '/configuration/provider-routes', array(
			array( 'methods' => WP_REST_Server::READABLE, 'callback' => array( $this, 'get_provider_routes' ), 'permission_callback' => array( $this, 'admin_permission' ) ),
			array( 'methods' => WP_REST_Server::CREATABLE, 'callback' => array( $this, 'save_provider_routes' ), 'permission_callback' => array( $this, 'admin_permission' ) ),
		) );
		register_rest_route( self::NS, '/configuration/provider-routes/test', array(
			'methods' => WP_REST_Server::CREATABLE,
			'callback' => array( $this, 'test_provider_route' ),
			'permission_callback' => array( $this, 'admin_permission' ),
		) );
		register_rest_route( self::NS, '/configuration/runtime-provider', array(
			array( 'methods' => WP_REST_Server::READABLE, 'callback' => array( $this, 'get_runtime_provider_configuration' ), 'permission_callback' => array( $this, 'admin_permission' ) ),
			array( 'methods' => WP_REST_Server::CREATABLE, 'callback' => array( $this, 'save_runtime_provider_configuration' ), 'permission_callback' => array( $this, 'admin_permission' ) ),
		) );
		register_rest_route( self::NS, '/configuration/runtime-provider/test', array(
			'methods' => WP_REST_Server::CREATABLE,
			'callback' => array( $this, 'test_runtime_provider_connection' ),
			'permission_callback' => array( $this, 'admin_permission' ),
		) );
		register_rest_route( self::NS, '/developer/callback', array( 'methods' => WP_REST_Server::CREATABLE, 'callback' => array( $this, 'runner_callback' ), 'permission_callback' => '__return_true' ) );
	}

	/** Return provider state without exposing the key or its ciphertext. */
	public function get_provider_configuration() {
		return rest_ensure_response( Stockland_Agent_Provider_Store::public_config() );
	}

	/** Save the Owner's encrypted API key and per-specialist model assignments. */
	public function save_provider_configuration( WP_REST_Request $request ) {
		if ( ! is_ssl() ) {
			return new WP_Error( 'stockland_provider_https_required', 'Provider credentials can only be saved over HTTPS. Open Stockland ERP using its secure HTTPS address and try again.', array( 'status' => 400 ) );
		}
		$body = $request->get_json_params();
		if ( ! is_array( $body ) ) {
			return new WP_Error( 'stockland_provider_settings_invalid', 'Submit a valid provider settings object.', array( 'status' => 400 ) );
		}
		$result = Stockland_Agent_Provider_Store::save( $body, get_current_user_id() );
		return is_wp_error( $result ) ? $result : rest_ensure_response( array(
			'configuration' => $result,
			'message' => 'OpenRouter settings were encrypted and saved on the ERP server. The key is not returned to the browser.',
		) );
	}

	/** Execute a harmless provider connectivity test, without sending Stockland ERP records. */
	public function test_provider_connection( WP_REST_Request $request ) {
		$body = $request->get_json_params();
		$agent_id = sanitize_key( (string) ( is_array( $body ) ? ( $body['agent_id'] ?? 'product-master' ) : 'product-master' ) );
		$allowed_agents = array( 'product-master', 'warehouse-inventory', 'retail-pos', 'procurement-receiving', 'management-intelligence' );
		if ( ! in_array( $agent_id, $allowed_agents, true ) ) {
			return new WP_Error( 'stockland_provider_test_agent_invalid', 'Select one of the five installed Stockland specialists.', array( 'status' => 400 ) );
		}
		$result = Stockland_Agent_Provider_Store::test_connection( $agent_id );
		return is_wp_error( $result ) ? $result : rest_ensure_response( $result );
	}


	/** Return sanitized independent specialist routes. No key or ciphertext leaves the ERP server. */
	public function get_provider_routes() {
		return rest_ensure_response( Stockland_Agent_Route_Store::public_config() );
	}

	/** Save the Owner's complete per-specialist route JSON over HTTPS. */
	public function save_provider_routes( WP_REST_Request $request ) {
		if ( ! is_ssl() ) {
			return new WP_Error( 'stockland_provider_https_required', 'Provider credentials can only be saved over HTTPS.', array( 'status' => 400 ) );
		}
		$body = $request->get_json_params();
		if ( ! is_array( $body ) ) {
			return new WP_Error( 'stockland_routes_payload_invalid', 'Submit a valid five-agent route JSON object.', array( 'status' => 400 ) );
		}
		$result = Stockland_Agent_Route_Store::save( $body, get_current_user_id() );
		return is_wp_error( $result ) ? $result : rest_ensure_response( array(
			'configuration' => $result,
			'message' => 'The five specialist routes were saved. Each API token is encrypted on the ERP server and is never returned to the browser.',
		) );
	}

	/** Verify one Owner-configured provider using a harmless function-calling probe. */
	public function test_provider_route( WP_REST_Request $request ) {
		$body = $request->get_json_params();
		$agent_id = sanitize_key( (string) ( is_array( $body ) ? ( $body['agent_id'] ?? '' ) : '' ) );
		$result = Stockland_Agent_Route_Store::test_connection( $agent_id );
		return is_wp_error( $result ) ? $result : rest_ensure_response( $result );
	}

	/** Return the primary provider configuration without exposing its API key or ciphertext. */
	public function get_runtime_provider_configuration() {
		return rest_ensure_response( Stockland_Agent_Provider_Config::settings_view() );
	}

	/** Save the encrypted primary provider and modality models from the Owner workspace. */
	public function save_runtime_provider_configuration( WP_REST_Request $request ) {
		if ( ! is_ssl() ) {
			return new WP_Error( 'stockland_provider_https_required', 'Provider credentials can only be saved over HTTPS.', array( 'status' => 400 ) );
		}
		$body = $request->get_json_params();
		if ( ! is_array( $body ) ) {
			return new WP_Error( 'stockland_provider_settings_invalid', 'Submit a valid provider configuration object.', array( 'status' => 400 ) );
		}
		if ( empty( $body['data_handling_acknowledged'] ) ) {
			return new WP_Error( 'stockland_provider_data_ack_required', 'Confirm that selected prompts, attachments and requested ERP results may be sent to the external provider.', array( 'status' => 400 ) );
		}
		if ( ! in_array( sanitize_key( (string) ( $body['adapter'] ?? '' ) ), array( 'openai_responses', 'openrouter', 'ollama_local' ), true ) ) {
			return new WP_Error( 'stockland_provider_adapter_invalid', 'Choose an installed Stockland provider adapter.', array( 'status' => 400 ) );
		}
		$result = Stockland_Agent_Provider_Config::save_settings( $body );
		return is_wp_error( $result ) ? $result : rest_ensure_response( array(
			'configuration' => $result,
			'message' => 'Provider settings are saved. API credentials remain encrypted on the ERP server and are never returned to the browser.',
		) );
	}

	/** Test a harmless text request only; no Stockland records or tool results leave the ERP. */
	public function test_runtime_provider_connection() {
		if ( ! Stockland_Agent_Provider_Config::ready() ) {
			return new WP_Error( 'stockland_provider_not_ready', 'Save and enable a provider, model and server credential first.', array( 'status' => 503 ) );
		}
		if ( ! in_array( Stockland_Agent_Provider_Config::adapter_id(), array( 'openai_responses', 'ollama_local' ), true ) ) {
			return new WP_Error( 'stockland_provider_text_test_unsupported', 'Use the selected provider-specific connection test for this adapter.', array( 'status' => 400 ) );
		}
		$payload = array(
			'model' => Stockland_Agent_Provider_Config::model(),
			'input' => array(
				array(
					'role' => 'user',
					'content' => array( array( 'type' => 'input_text', 'text' => 'Reply with STOCKLAND_PROVIDER_CONNECTION_OK.' ) ),
				),
			),
			'store' => false,
			'max_output_tokens' => 32,
		);
		$response = Stockland_Agent_Provider_Config::remote_post(
			Stockland_Agent_Provider_Config::endpoint(),
			array(
				'timeout' => 20,
				'headers' => array_filter(
					array(
						'Authorization' => '' !== (string) Stockland_Agent_Provider_Config::api_key() ? 'Bearer ' . Stockland_Agent_Provider_Config::api_key() : '',
						'Content-Type' => 'application/json',
					)
				),
				'body' => wp_json_encode( $payload ),
			)
		);
		if ( is_wp_error( $response ) ) {
			return new WP_Error( 'stockland_provider_connection_failed', 'The ERP server could not reach the selected model provider.', array( 'status' => 502 ) );
		}
		$status = (int) wp_remote_retrieve_response_code( $response );
		$data = json_decode( wp_remote_retrieve_body( $response ), true );
		if ( $status < 200 || $status >= 300 || ! is_array( $data ) || ( empty( $data['id'] ) && empty( $data['output'] ) ) ) {
			return new WP_Error( 'stockland_provider_connection_rejected', 'The model provider rejected the harmless connection test. Check the endpoint, model and key.', array( 'status' => 502 ) );
		}
		return rest_ensure_response( array(
			'passed' => true,
			'model' => Stockland_Agent_Provider_Config::model(),
			'recorded_audio' => '' !== Stockland_Agent_Provider_Config::transcription_endpoint(),
			'live_voice' => Stockland_Agent_Provider_Config::realtime_ready(),
			'message' => 'The provider accepted a harmless Responses request. Recorded-audio transcription and live voice are separately capability-gated.',
		) );
	}

	public function admin_permission() {
		if ( ! is_user_logged_in() ) {
			return new WP_Error( 'stockland_developer_login_required', 'Sign in to Stockland ERP first.', array( 'status' => 401 ) );
		}
		return $this->can_manage_agent_workbench()
			? true
			: new WP_Error( 'stockland_developer_forbidden', 'The Developer Agent and Agent Configuration Room are restricted to the Stockland Owner.', array( 'status' => 403 ) );
	}

	/** Return only connection state; never return a token, key or encrypted secret. */
	public function get_developer_connection() {
		return rest_ensure_response( $this->developer_connection_state() );
	}

	/** Save the Owner's GitHub connection and synchronize the runner's required Actions secrets. */
	public function save_developer_connection( WP_REST_Request $request ) {
		if ( ! is_ssl() ) {
			return new WP_Error( 'stockland_developer_https_required', 'Connect the Developer Agent over the ERP HTTPS address. Credentials are not accepted over plain HTTP.', array( 'status' => 400 ) );
		}
		$body = $request->get_json_params();
		if ( ! is_array( $body ) ) {
			return new WP_Error( 'stockland_developer_connection_invalid', 'Submit a valid connection settings object.', array( 'status' => 400 ) );
		}
		$provided_token = isset( $body['github_token'] ) ? trim( (string) $body['github_token'] ) : '';
		$token = '' !== $provided_token ? $provided_token : $this->secret_value( 'STOCKLAND_DEVELOPER_GITHUB_TOKEN' );
		if ( '' === $token || strlen( $token ) < 20 || strlen( $token ) > 512 || preg_match( '/\\s/', $token ) ) {
			return new WP_Error( 'stockland_developer_github_token_required', 'Enter a valid repository-scoped GitHub fine-grained access token.', array( 'status' => 400 ) );
		}
		if ( ! class_exists( 'Stockland_Agent_Provider_Store' ) || ! Stockland_Agent_Provider_Store::configured() ) {
			return new WP_Error( 'stockland_developer_provider_required', 'First connect and test the OpenRouter provider in Agent Configuration Room. The Developer Agent reuses that encrypted provider account; it does not need a second AI key.', array( 'status' => 503 ) );
		}
		$provider_key = trim( (string) Stockland_Agent_Provider_Store::api_key() );
		if ( '' === $provider_key ) {
			return new WP_Error( 'stockland_developer_provider_key_missing', 'The saved OpenRouter provider key is not available to the isolated runner. Save and test the provider configuration, then connect again.', array( 'status' => 503 ) );
		}
		$connection = get_option( self::CONNECTION_OPTION, array() );
		$connection = is_array( $connection ) ? $connection : array();
		$model = isset( $body['provider_model'] ) ? trim( sanitize_text_field( (string) $body['provider_model'] ) ) : (string) ( $connection['provider_model'] ?? 'openrouter/free' );
		if ( '' === $model ) { $model = 'openrouter/free'; }
		if ( 'openrouter/free' !== $model && ! preg_match( '~^[a-z0-9][a-z0-9._-]*/[a-z0-9][a-z0-9._-]*:free$~i', $model ) ) {
			return new WP_Error( 'stockland_developer_model_not_free', 'Use openrouter/free or a free model ID ending in :free. Paid developer models are not accepted by this free-tier runner.', array( 'status' => 400 ) );
		}
		$callback_url = rest_url( self::NS . '/developer/callback' );
		$callback_scheme = strtolower( (string) wp_parse_url( $callback_url, PHP_URL_SCHEME ) );
		$callback_host = strtolower( rtrim( (string) wp_parse_url( $callback_url, PHP_URL_HOST ), '.' ) );
		if ( 'https' !== $callback_scheme || '' === $callback_host || ! preg_match( '/^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)(?:\\.(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?))*$/D', $callback_host ) ) {
			return new WP_Error( 'stockland_developer_callback_host_invalid', 'The ERP callback address must resolve to a valid public HTTPS hostname. Check the ERP Site Address and HTTPS proxy configuration.', array( 'status' => 400 ) );
		}
		$callback_secret = $this->secret_value( 'STOCKLAND_DEVELOPER_CALLBACK_SECRET' );
		if ( '' === $callback_secret ) {
			try { $callback_secret = bin2hex( random_bytes( 32 ) ); }
			catch ( Throwable $error ) { return new WP_Error( 'stockland_developer_random_secret_failed', 'The ERP could not securely generate its callback signing secret.', array( 'status' => 500 ) ); }
		}
		$encrypted_token = $this->encrypt_connection_secret( $token );
		$encrypted_callback = $this->encrypt_connection_secret( $callback_secret );
		if ( is_wp_error( $encrypted_token ) ) { return $encrypted_token; }
		if ( is_wp_error( $encrypted_callback ) ) { return $encrypted_callback; }

		$public_key = $this->github_api_request( $token, 'GET', '/actions/secrets/public-key' );
		if ( is_wp_error( $public_key ) ) { return $public_key; }
		if ( 200 !== (int) $public_key['status'] || empty( $public_key['body']['key_id'] ) || empty( $public_key['body']['key'] ) ) {
			return new WP_Error( 'stockland_developer_github_secret_permissions', $this->github_api_error_message( $public_key, 'GitHub did not return its repository secrets public key. Check Secrets read permission for this repository.' ), array( 'status' => 502 ) );
		}
		$decoded_public_key = base64_decode( (string) $public_key['body']['key'], true );
		if ( false === $decoded_public_key || ! function_exists( 'sodium_crypto_box_seal' ) || ! defined( 'SODIUM_CRYPTO_BOX_PUBLICKEYBYTES' ) || SODIUM_CRYPTO_BOX_PUBLICKEYBYTES !== strlen( $decoded_public_key ) ) {
			return new WP_Error( 'stockland_developer_sodium_unavailable', 'The PHP server must provide the standard libsodium sealed-box function to sync GitHub Actions secrets safely. No secret was sent to GitHub.', array( 'status' => 503 ) );
		}
		foreach ( array(
			'STOCKLAND_DEVELOPER_CALLBACK_SECRET' => $callback_secret,
			'STOCKLAND_DEVELOPER_PROVIDER_API_KEY' => $provider_key,
		) as $secret_name => $secret_value ) {
			$sealed = sodium_crypto_box_seal( $secret_value, $decoded_public_key );
			$write = $this->github_api_request( $token, 'PUT', '/actions/secrets/' . rawurlencode( $secret_name ), array(
				'encrypted_value' => base64_encode( $sealed ),
				'key_id' => (string) $public_key['body']['key_id'],
			) );
			if ( is_wp_error( $write ) ) { return $write; }
			if ( ! in_array( (int) $write['status'], array( 201, 204 ), true ) ) {
				return new WP_Error( 'stockland_developer_github_secret_write_failed', $this->github_api_error_message( $write, 'GitHub rejected an encrypted Actions secret. Check Secrets write permission for this repository.' ), array( 'status' => 502 ) );
			}
		}
		$variables = array(
			'STOCKLAND_DEVELOPER_PROVIDER_MODEL' => $model,
			'STOCKLAND_DEVELOPER_PROVIDER_RESPONSES_URL' => 'https://openrouter.ai/api/v1/responses',
			'STOCKLAND_DEVELOPER_PROVIDER_ALLOWED_HOSTS' => 'openrouter.ai',
			'STOCKLAND_DEVELOPER_CALLBACK_ALLOWED_HOSTS' => $callback_host,
		);
		foreach ( $variables as $name => $value ) {
			$write = $this->github_set_repository_variable( $token, $name, $value );
			if ( is_wp_error( $write ) ) { return $write; }
		}
		update_option( self::CONNECTION_OPTION, array(
			'github_token_encrypted' => $encrypted_token,
			'callback_secret_encrypted' => $encrypted_callback,
			'provider_model' => $model,
			'callback_host' => $callback_host,
			'provider_key_fingerprint' => hash( 'sha256', $provider_key ),
			'github_secrets_synced' => true,
			'synced_at' => current_time( 'mysql', true ),
			'synced_by' => get_current_user_id(),
		), false );
		return rest_ensure_response( array(
			'connection' => $this->developer_connection_state(),
			'message' => 'GitHub workflow, encrypted callback secret, OpenRouter runner key and four scoped Actions variables were synchronized successfully. No credential was returned to the browser.',
		) );
	}

	/** Verify that the saved token can read the exact Developer Agent workflow. */
	public function test_developer_connection() {
		$state = $this->developer_connection_state();
		if ( empty( $state['available'] ) ) {
			return new WP_Error( 'stockland_developer_connection_incomplete', (string) $state['message'], array( 'status' => 503 ) );
		}
		$token = $this->secret_value( 'STOCKLAND_DEVELOPER_GITHUB_TOKEN' );
		$workflow = $this->github_api_request( $token, 'GET', '/actions/workflows/developer-agent.yml' );
		if ( is_wp_error( $workflow ) ) { return $workflow; }
		if ( 200 !== (int) $workflow['status'] || 'active' !== (string) ( $workflow['body']['state'] ?? '' ) ) {
			return new WP_Error( 'stockland_developer_workflow_unavailable', $this->github_api_error_message( $workflow, 'The Developer Agent workflow is not active in the connected repository.' ), array( 'status' => 502 ) );
		}
		return rest_ensure_response( array(
			'passed' => true,
			'github_workflow' => 'active',
			'provider_secret_synced' => true,
			'callback_secret_synced' => true,
			'message' => 'GitHub accepted the repository connection and the Developer Agent workflow is active. The OpenRouter key and signed callback secret were synchronized during connection setup.',
		) );
	}

	private function developer_connection_state() {
		$stored = get_option( self::CONNECTION_OPTION, array() );
		$stored = is_array( $stored ) ? $stored : array();
		$token = $this->secret_value( 'STOCKLAND_DEVELOPER_GITHUB_TOKEN' );
		$callback_secret = $this->secret_value( 'STOCKLAND_DEVELOPER_CALLBACK_SECRET' );
		$provider_key = class_exists( 'Stockland_Agent_Provider_Store' ) && Stockland_Agent_Provider_Store::configured()
			? trim( (string) Stockland_Agent_Provider_Store::api_key() )
			: '';
		$host = $this->developer_callback_host();
		$provider_matches = '' !== $provider_key && ! empty( $stored['provider_key_fingerprint'] )
			&& hash_equals( (string) $stored['provider_key_fingerprint'], hash( 'sha256', $provider_key ) );
		$host_matches = '' !== $host && ! empty( $stored['callback_host'] )
			&& hash_equals( (string) $stored['callback_host'], $host );
		$secrets_synced = ! empty( $stored['github_secrets_synced'] ) && $provider_matches && $host_matches;
		$available = '' !== $token && '' !== $callback_secret && '' !== $provider_key && $secrets_synced;
		$message = $available
			? 'Developer Agent is connected to the active GitHub workflow and the saved OpenRouter provider.'
			: ( '' === $token
				? 'Connect a repository-scoped GitHub token below. The ERP will encrypt it and configure the runner directly.'
				: ( '' === $provider_key
					? 'Connect and test the existing OpenRouter provider in Agent Configuration Room, then synchronize the Developer Agent.'
					: ( ! $secrets_synced
						? 'The Developer Agent connection must be synchronized. Select Connect and sync to update the repository secrets and variables.'
						: 'The signed callback configuration is incomplete. Reconnect and synchronize the Developer Agent.' ) ) );
		return array(
			'available' => $available,
			'github_connected' => '' !== $token,
			'provider_connected' => '' !== $provider_key,
			'callback_secret_synced' => $secrets_synced && '' !== $callback_secret,
			'provider_key_synced' => $secrets_synced,
			'provider_model' => (string) ( $stored['provider_model'] ?? 'openrouter/free' ),
			'synced_at' => (string) ( $stored['synced_at'] ?? '' ),
			'repository' => self::REPOSITORY,
			'base_ref' => self::BASE_REF,
			'message' => $message,
		);
	}

	private function developer_callback_host() {
		$url = rest_url( self::NS . '/developer/callback' );
		$scheme = strtolower( (string) wp_parse_url( $url, PHP_URL_SCHEME ) );
		return 'https' === $scheme
			? strtolower( rtrim( (string) wp_parse_url( $url, PHP_URL_HOST ), '.' ) )
			: '';
	}

	private function connection_encryption_key() {
		if ( ! function_exists( 'openssl_encrypt' ) || ! function_exists( 'openssl_decrypt' ) || ! function_exists( 'wp_salt' ) ) { return ''; }
		$material = wp_salt( 'auth' ) . '|' . wp_salt( 'secure_auth' ) . '|' . wp_salt( 'logged_in' );
		return '' === trim( (string) $material ) ? '' : hash_hmac( 'sha256', 'Stockland Developer Agent Connection v1', $material, true );
	}

	private function encrypt_connection_secret( $plain ) {
		$key = $this->connection_encryption_key();
		if ( '' === $key ) { return new WP_Error( 'stockland_developer_encryption_unavailable', 'Server-side encryption is unavailable. Verify the ERP WordPress salts and OpenSSL support.', array( 'status' => 503 ) ); }
		try { $iv = random_bytes( 12 ); }
		catch ( Throwable $error ) { return new WP_Error( 'stockland_developer_encryption_nonce_failed', 'The ERP could not generate a secure encryption nonce.', array( 'status' => 503 ) ); }
		$tag = '';
		$ciphertext = openssl_encrypt( (string) $plain, 'aes-256-gcm', $key, OPENSSL_RAW_DATA, $iv, $tag, 'Stockland Developer Agent Connection v1', 16 );
		if ( false === $ciphertext || 16 !== strlen( $tag ) ) { return new WP_Error( 'stockland_developer_encryption_failed', 'The ERP could not encrypt the Developer Agent credential.', array( 'status' => 500 ) ); }
		return 'v1:' . base64_encode( $iv . $tag . $ciphertext );
	}

	private function decrypt_connection_secret( $stored ) {
		if ( ! is_string( $stored ) || 0 !== strpos( $stored, 'v1:' ) ) { return ''; }
		$key = $this->connection_encryption_key();
		$raw = base64_decode( substr( $stored, 3 ), true );
		if ( '' === $key || false === $raw || strlen( $raw ) < 29 ) { return ''; }
		$plain = openssl_decrypt( substr( $raw, 28 ), 'aes-256-gcm', $key, OPENSSL_RAW_DATA, substr( $raw, 0, 12 ), substr( $raw, 12, 16 ), 'Stockland Developer Agent Connection v1' );
		return is_string( $plain ) ? $plain : '';
	}

	private function github_api_request( $token, $method, $path, $body = null ) {
		$url = 'https://api.github.com/repos/' . self::REPOSITORY . $path;
		$args = array(
			'method' => strtoupper( (string) $method ),
			'timeout' => 25,
			'redirection' => 0,
			'reject_unsafe_urls' => true,
			'headers' => array(
				'Accept' => 'application/vnd.github+json',
				'Authorization' => 'Bearer ' . (string) $token,
				'X-GitHub-Api-Version' => '2022-11-28',
				'Content-Type' => 'application/json',
			),
		);
		if ( null !== $body ) { $args['body'] = wp_json_encode( $body ); }
		$response = wp_safe_remote_request( $url, $args );
		if ( is_wp_error( $response ) ) {
			return new WP_Error( 'stockland_developer_github_unreachable', 'The ERP server could not reach GitHub securely. Check the server HTTPS outbound connection and try again.', array( 'status' => 502 ) );
		}
		$raw = (string) wp_remote_retrieve_body( $response );
		$decoded = '' !== $raw ? json_decode( $raw, true ) : array();
		return array(
			'status' => (int) wp_remote_retrieve_response_code( $response ),
			'body' => is_array( $decoded ) ? $decoded : array(),
		);
	}

	private function github_api_error_message( $result, $fallback ) {
		$detail = is_array( $result ) ? (string) ( $result['body']['message'] ?? '' ) : '';
		$status = is_array( $result ) ? (int) ( $result['status'] ?? 0 ) : 0;
		return '' !== $detail
			? 'GitHub API returned HTTP ' . $status . ': ' . sanitize_text_field( $detail )
			: ( $status > 0 ? 'GitHub API returned HTTP ' . $status . '. ' . $fallback : $fallback );
	}

	private function github_set_repository_variable( $token, $name, $value ) {
		$resource = '/actions/variables/' . rawurlencode( (string) $name );
		$existing = $this->github_api_request( $token, 'GET', $resource );
		if ( is_wp_error( $existing ) ) { return $existing; }
		if ( 200 === (int) $existing['status'] ) {
			$write = $this->github_api_request( $token, 'PATCH', $resource, array( 'name' => $name, 'value' => $value ) );
			$expected = 204;
		} elseif ( 404 === (int) $existing['status'] ) {
			$write = $this->github_api_request( $token, 'POST', '/actions/variables', array( 'name' => $name, 'value' => $value ) );
			$expected = 201;
		} else {
			return new WP_Error( 'stockland_developer_github_variable_read_failed', $this->github_api_error_message( $existing, 'Check Variables read/write permission for this repository.' ), array( 'status' => 502 ) );
		}
		if ( is_wp_error( $write ) ) { return $write; }
		return (int) $write['status'] === $expected
			? true
			: new WP_Error( 'stockland_developer_github_variable_write_failed', $this->github_api_error_message( $write, 'Check Variables write permission for this repository.' ), array( 'status' => 502 ) );
	}

	/** Return aggregate Developer Agent readiness to the authenticated Owner UI. */
	public function developer_status() {
		return rest_ensure_response( array_merge(
			$this->developer_connection_state(),
			array( 'runner' => 'github_actions' )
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
		$connection_state = $this->developer_connection_state();
		$token = $this->secret_value( 'STOCKLAND_DEVELOPER_GITHUB_TOKEN' );
		$callback_secret = $this->secret_value( 'STOCKLAND_DEVELOPER_CALLBACK_SECRET' );
		if ( empty( $connection_state['available'] ) || '' === $token || '' === $callback_secret ) {
			return new WP_Error( 'stockland_developer_runner_not_configured', (string) $connection_state['message'], array( 'status' => 503 ) );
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
			'reject_unsafe_urls' => true,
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
			return $gateway->get_registered_capability_names();
		}
		return array();
	}


	private function secret_value( $name ) {
		if ( defined( $name ) ) { return trim( (string) constant( $name ) ); }
		$value = getenv( $name );
		return false === $value ? '' : trim( (string) $value );
	}
}

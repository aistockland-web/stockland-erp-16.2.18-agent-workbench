(function () {
  'use strict';
  const workbench = document.getElementById('slAdminAgentWorkbench');
  if (!workbench) return;
  const cfg = {
    statusUrl: workbench.dataset.statusUrl || '',
    developerConnectionUrl: workbench.dataset.connectionUrl || '',
    developerConnectionTestUrl: workbench.dataset.connectionTestUrl || '',
    tasksUrl: workbench.dataset.tasksUrl || '',
    configurationUrl: workbench.dataset.configurationUrl || '',
    providerConfigUrl: workbench.dataset.providersUrl || '',
    providerTestUrl: workbench.dataset.providerTestUrl || '',
    providerRoutesUrl: workbench.dataset.providerRoutesUrl || '',
    providerRoutesTestUrl: workbench.dataset.providerRoutesTestUrl || '',
    runtimeProviderUrl: workbench.dataset.runtimeProviderUrl || '',
    runtimeProviderTestUrl: workbench.dataset.runtimeProviderTestUrl || '',
    registryUrl: workbench.dataset.registryUrl || '',
    registryPreviewUrl: workbench.dataset.registryPreviewUrl || '',
    registryRollbackUrl: workbench.dataset.registryRollbackUrl || '',
    observabilityUrl: workbench.dataset.observabilityUrl || '',
    nonce: workbench.dataset.nonce || '',
    repository: workbench.dataset.repository || '',
    baseRef: workbench.dataset.baseRef || ''
  };
  if (!cfg.statusUrl || !cfg.developerConnectionUrl || !cfg.developerConnectionTestUrl || !cfg.tasksUrl || !cfg.configurationUrl || !cfg.nonce) return;
  const FOCUSABLE_SELECTOR = 'a[href],area[href],input:not([type="hidden"]):not([disabled]),select:not([disabled]),textarea:not([disabled]),button:not([disabled]),[contenteditable="true"],[tabindex]:not([tabindex="-1"])';
  let lastFocusedElement = null;
  async function api(url, method, body) {
    const options = { method: method || 'GET', credentials: 'same-origin', headers: { 'X-WP-Nonce': cfg.nonce, 'Accept': 'application/json' } };
    if (body !== undefined) { options.headers['Content-Type'] = 'application/json'; options.body = JSON.stringify(body); }
    const response = await fetch(url, options);
    const raw = await response.text();
    let payload = {};
    if (raw) {
      try { payload = JSON.parse(raw); }
      catch (_error) {
        throw new Error('The ERP returned an unreadable response (HTTP ' + response.status + '). Check the endpoint, sign-in session and server response.');
      }
    }
    if (!response.ok) {
      const message = payload && typeof payload.message === 'string' ? payload.message : 'Request failed (HTTP ' + response.status + ').';
      throw new Error(message);
    }
    if (!payload || typeof payload !== 'object') throw new Error('The ERP returned an invalid response payload.');
    return payload;
  }
  function node(tag, className, value) {
    const item = document.createElement(tag);
    if (className) item.className = className;
    if (value !== undefined) item.textContent = String(value);
    return item;
  }
  function renderTasks(tasks) {
    const host = document.getElementById('slDevTasks');
    if (!host) return;
    host.replaceChildren();
    if (!tasks || !tasks.length) { host.append(node('p', '', 'No development tasks yet.')); return; }
    tasks.forEach(task => {
      const card = node('article', 'sl-agent-task');
      const header = node('div', 'sl-agent-task-header');
      header.append(node('strong', '', task.status || 'unknown'));
      header.append(node('span', 'sl-agent-task-date', task.updated_at || task.created_at || ''));
      card.append(header, node('p', '', task.request || 'Development task'), node('p', 'sl-agent-task-message', task.message || ''));
      if (task.branch) card.append(node('p', '', 'Branch: ' + task.branch));
      if (task.commit) card.append(node('p', '', 'Commit: ' + task.commit));
      if (task.artifact_sha256) card.append(node('code', 'sl-agent-hash', 'SHA-256: ' + task.artifact_sha256));
      if (task.pull_request) {
        const link = node('a', '', 'Open implementation pull request');
        link.href = task.pull_request; link.target = '_blank'; link.rel = 'noopener noreferrer'; card.append(link);
      }
      if (task.workflow_run_url) {
        const runLink = node('a', '', 'Open build run and downloadable upgrade artifact');
        runLink.href = task.workflow_run_url; runLink.target = '_blank'; runLink.rel = 'noopener noreferrer'; card.append(runLink);
      }
      host.append(card);
    });
  }
  async function loadTasks() {
    const host = document.getElementById('slDevTasks');
    if (!host) return;
    try { renderTasks(await api(cfg.tasksUrl)); } catch (error) { host.textContent = error.message; }
  }
  async function refreshDeveloperStatus() {
    const statusHost = document.getElementById('slDevStatus');
    if (!statusHost) return null;
    const status = await api(cfg.statusUrl);
    statusHost.className = 'sl-admin-agent-status ' + (status.available ? 'is-ready' : 'is-blocked');
    statusHost.textContent = status.message + ' Repository: ' + status.repository + ' · Base: ' + status.base_ref;
    const submit = document.getElementById('slDevSubmit');
    if (submit) submit.disabled = !status.available;
    return status;
  }
  async function loadDeveloperConnection() {
    const host = document.getElementById('slDevConnectionStatus');
    if (!host) return null;
    const state = await api(cfg.developerConnectionUrl);
    const connectControl = document.getElementById('slDevConnect');
    if (connectControl) connectControl.dataset.githubConnected = state.github_connected ? '1' : '0';
    const marks = [
      'GitHub ' + (state.github_connected ? 'connected' : 'not connected'),
      'OpenRouter ' + (state.provider_connected ? 'connected' : 'not connected'),
      'Runner secrets ' + (state.provider_key_synced && state.callback_secret_synced ? 'synchronized' : 'not synchronized')
    ];
    host.textContent = marks.join(' · ') + (state.synced_at ? ' · Last sync: ' + state.synced_at + ' UTC' : '') + '. ' + (state.message || '');
    const model = document.getElementById('slDevProviderModel');
    if (model && !model.dataset.edited) model.value = state.provider_model || 'openrouter/free';
    const test = document.getElementById('slDevConnectionTest');
    if (test) test.disabled = !state.available;
    return state;
  }
  async function setupDeveloper() {
    const statusHost = document.getElementById('slDevStatus');
    if (!statusHost) return;
    const connectionMessage = document.getElementById('slDevConnectionMessage');
    const connect = document.getElementById('slDevConnect');
    const testConnection = document.getElementById('slDevConnectionTest');
    const tokenInput = document.getElementById('slDevGitHubToken');
    const modelInput = document.getElementById('slDevProviderModel');
    const taskSubmit = document.getElementById('slDevSubmit');
    if (taskSubmit) taskSubmit.disabled = true;
    if (testConnection) testConnection.disabled = true;
    if (modelInput) modelInput.addEventListener('input', () => { modelInput.dataset.edited = '1'; });
    try {
      await loadDeveloperConnection();
      await refreshDeveloperStatus();
    } catch (error) {
      statusHost.className = 'sl-admin-agent-status is-blocked';
      statusHost.textContent = error.message;
      if (connectionMessage) connectionMessage.textContent = error.message;
    }
    if (connect) connect.addEventListener('click', async function () {
      const githubToken = tokenInput ? tokenInput.value.trim() : '';
      const providerModel = modelInput ? modelInput.value.trim() : 'openrouter/free';
      if (!githubToken && connect.dataset.githubConnected !== '1') {
        if (connectionMessage) connectionMessage.textContent = 'Enter the repository-scoped GitHub token to establish the first connection.';
        return;
      }
      connect.disabled = true;
      if (connectionMessage) connectionMessage.textContent = 'Validating GitHub access, encrypting credentials and synchronizing the isolated runner…';
      try {
        const result = await api(cfg.developerConnectionUrl, 'POST', {
          github_token: githubToken,
          provider_model: providerModel
        });
        if (connectionMessage) connectionMessage.textContent = result.message || 'Developer Agent connection synchronized.';
        if (tokenInput) tokenInput.value = '';
        if (modelInput) delete modelInput.dataset.edited;
        await loadDeveloperConnection();
        await refreshDeveloperStatus();
      } catch (error) {
        if (connectionMessage) connectionMessage.textContent = error.message;
      } finally {
        if (tokenInput) tokenInput.value = '';
        connect.disabled = false;
      }
    });
    if (testConnection) testConnection.addEventListener('click', async function () {
      testConnection.disabled = true;
      if (connectionMessage) connectionMessage.textContent = 'Checking the connected GitHub workflow…';
      try {
        const result = await api(cfg.developerConnectionTestUrl, 'POST', {});
        if (connectionMessage) connectionMessage.textContent = result.message || 'Developer Agent connection test passed.';
        await refreshDeveloperStatus();
      } catch (error) {
        if (connectionMessage) connectionMessage.textContent = error.message;
      } finally {
        testConnection.disabled = false;
      }
    });
    const submit = document.getElementById('slDevSubmit');
    const message = document.getElementById('slDevSubmitStatus');
    if (submit) submit.addEventListener('click', async function () {
      const request = document.getElementById('slDevRequest').value.trim();
      const specification = document.getElementById('slDevSpec').value.trim();
      if (!request) { message.textContent = 'Describe the change first.'; return; }
      submit.disabled = true; message.textContent = 'Dispatching isolated development task…';
      try {
        await api(cfg.tasksUrl, 'POST', { request: request, specification: specification });
        message.textContent = 'Task dispatched. Refresh task history for runner updates.';
        document.getElementById('slDevRequest').value = '';
        await loadTasks();
      } catch (error) { message.textContent = error.message; }
      finally {
        try { const state = await refreshDeveloperStatus(); submit.disabled = !state || !state.available; }
        catch (_error) { submit.disabled = true; }
      }
    });
    const refresh = document.getElementById('slDevRefresh');
    if (refresh) refresh.addEventListener('click', loadTasks);
    await loadTasks();
  }
  function exampleAgent() {
    return {
      id: 'inventory-warehouse',
      name: 'Inventory and Warehouse Agent',
      purpose: 'Assist authorized warehouse roles with SKU lookup, scoped stock visibility and inventory workflow coordination.',
      domain: 'inventory',
      roles: ['warehouse_manager'],
      capabilities: ['stockland_inventory_get_stock', 'stockland_product_search'],
      provider: 'openai_responses',
      action_tier: 'A0',
      enabled: false
    };
  }
  function editableAgent(agent) {
    return {
      id: agent.id, name: agent.name, purpose: agent.purpose, domain: agent.domain,
      roles: agent.roles, capabilities: agent.capabilities, provider: agent.provider,
      action_tier: agent.action_tier, enabled: agent.enabled
    };
  }

  let liveAgentRegistry = null;
  let registryPreview = null;
  let activeWorkbenchView = 'developer';

  function registryElements() {
    return {
      editor: document.getElementById('slAgentRegistryJson'),
      meta: document.getElementById('slAgentRegistryMeta'),
      status: document.getElementById('slAgentRegistryStatus'),
      diff: document.getElementById('slAgentRegistryDiff'),
      preview: document.getElementById('slAgentRegistryPreview'),
      replace: document.getElementById('slAgentRegistryReplace'),
      history: document.getElementById('slAgentRegistryRollbackRevision')
    };
  }

  function renderRegistryHistory(items) {
    const el = registryElements().history;
    if (!el) return;
    el.replaceChildren();
    const placeholder = node('option', '', 'Select a saved revision');
    placeholder.value = '';
    el.appendChild(placeholder);
    (Array.isArray(items) ? items : []).forEach(item => {
      const option = node('option', '', 'Revision ' + item.revision + ' · ' + (item.updated_at_gmt || '') + ' · ' + String(item.sha256 || '').slice(0, 12));
      option.value = String(item.revision);
      el.appendChild(option);
    });
  }

  async function loadAgentRegistry() {
    const ui = registryElements();
    if (!cfg.registryUrl || !ui.editor) return;
    if (ui.meta) ui.meta.textContent = 'Loading current v2 agent registry…';
    try {
      const response = await api(cfg.registryUrl);
      liveAgentRegistry = response.registry;
      registryPreview = null;
      ui.editor.value = JSON.stringify(liveAgentRegistry, null, 2);
      if (ui.meta) ui.meta.textContent = 'Registry v' + liveAgentRegistry.schema_version + ' · revision ' + response.revision + ' · SHA-256 ' + response.sha256 + ' · ' + (liveAgentRegistry.profiles || []).length + ' named profiles. Generic assistant is independent.';
      if (ui.diff) ui.diff.textContent = 'Current registry loaded. Import a replacement JSON and select Validate and preview changes.';
      if (ui.replace) ui.replace.disabled = true;
      renderRegistryHistory(response.history || []);
      if (ui.status) ui.status.textContent = 'Current registry loaded and revision checked against the live server.';
    } catch (error) {
      if (ui.meta) ui.meta.textContent = error.message || 'Registry could not be loaded.';
      if (ui.status) ui.status.textContent = error.message || 'Registry could not be loaded.';
    }
  }

  async function previewAgentRegistry() {
    const ui = registryElements();
    if (!liveAgentRegistry || !ui.editor) {
      if (ui.status) ui.status.textContent = 'Load the current server registry first.';
      return;
    }
    let replacement;
    try { replacement = JSON.parse(ui.editor.value); }
    catch (error) {
      if (ui.status) ui.status.textContent = 'Invalid JSON: ' + error.message;
      return;
    }
    ui.preview.disabled = true;
    ui.replace.disabled = true;
    if (ui.status) ui.status.textContent = 'Server is validating the complete profile set and current ERP capability references…';
    try {
      const result = await api(cfg.registryPreviewUrl, 'POST', {
        expected_revision: Number(liveAgentRegistry.revision || 0),
        registry: replacement
      });
      registryPreview = {
        registry: result.registry,
        expectedRevision: Number(result.current_revision),
        diff: result.diff
      };
      if (ui.diff) ui.diff.textContent = JSON.stringify({
        validation: 'PASS',
        current_revision: result.current_revision,
        next_profile_count: (result.registry.profiles || []).length,
        changes: result.diff
      }, null, 2);
      ui.replace.disabled = false;
      if (ui.status) ui.status.textContent = 'Server-side validation passed. Review the diff before replacing the complete registry.';
    } catch (error) {
      registryPreview = null;
      if (ui.diff) ui.diff.textContent = 'REJECTED\n' + (error.message || 'Registry validation failed.');
      if (ui.status) ui.status.textContent = error.message || 'Registry validation failed.';
    } finally {
      ui.preview.disabled = false;
    }
  }

  async function replaceAgentRegistry() {
    const ui = registryElements();
    if (!registryPreview) {
      if (ui.status) ui.status.textContent = 'Validate and preview the exact JSON before replacement.';
      return;
    }
    const diff = registryPreview.diff || {};
    const changeCount = ['added','updated','removed'].reduce((sum, key) => sum + Number((diff.counts || {})[key] || 0), 0);
    if (!window.confirm('Replace the complete named-agent registry? Added: ' + (diff.counts?.added || 0) + ', updated: ' + (diff.counts?.updated || 0) + ', removed: ' + (diff.counts?.removed || 0) + '. The generic Stockland assistant will remain available.')) return;
    ui.replace.disabled = true;
    if (ui.status) ui.status.textContent = 'Atomically replacing the complete agent registry…';
    try {
      const result = await api(cfg.registryUrl, 'POST', {
        expected_revision: registryPreview.expectedRevision,
        registry: registryPreview.registry
      });
      registryPreview = null;
      if (ui.status) ui.status.textContent = result.message || 'Registry replaced.';
      if (ui.diff) ui.diff.textContent = JSON.stringify({result:'REPLACED',diff:result.diff,revision:result.registry?.revision},null,2);
      await loadAgentRegistry();
      await loadAgents();
    } catch (error) {
      if (ui.status) ui.status.textContent = error.message || 'Registry replacement failed.';
      ui.replace.disabled = false;
      // Stale revision conflict requires reload and fresh preview.
      registryPreview = null;
    }
  }

  function exportAgentRegistry() {
    const ui = registryElements();
    let data;
    try { data = ui.editor && ui.editor.value ? JSON.parse(ui.editor.value) : liveAgentRegistry; }
    catch (error) {
      if (ui.status) ui.status.textContent = 'Cannot export invalid JSON: ' + error.message;
      return;
    }
    if (!data) return;
    const blob = new Blob([JSON.stringify(data, null, 2) + '\\n'], { type: 'application/json' });
    const url = URL.createObjectURL(blob);
    const anchor = node('a', '', 'Download agent registry');
    anchor.href = url;
    anchor.download = 'stockland-operational-agent-registry-v2.json';
    anchor.click();
    URL.revokeObjectURL(url);
  }

  async function rollbackAgentRegistry() {
    const ui = registryElements();
    const target = Number(ui.history && ui.history.value || 0);
    if (!target || !liveAgentRegistry) {
      if (ui.status) ui.status.textContent = 'Select a saved previous revision first.';
      return;
    }
    if (!window.confirm('Restore agent registry revision ' + target + '? This creates a new current revision; audit history is retained.')) return;
    try {
      const result = await api(cfg.registryRollbackUrl, 'POST', {
        target_revision: target,
        expected_revision: Number(liveAgentRegistry.revision || 0)
      });
      if (ui.status) ui.status.textContent = result.message || 'Previous registry revision restored.';
      await loadAgentRegistry();
      await loadAgents();
    } catch (error) {
      if (ui.status) ui.status.textContent = error.message || 'Registry rollback failed.';
    }
  }

  function bindRegistryControls() {
    const ui = registryElements();
    const importButton = document.getElementById('slAgentRegistryImportButton');
    const fileInput = document.getElementById('slAgentRegistryFile');
    const refresh = document.getElementById('slAgentRegistryRefresh');
    const exportButton = document.getElementById('slAgentRegistryExport');
    const rollback = document.getElementById('slAgentRegistryRollback');
    if (refresh) refresh.addEventListener('click', loadAgentRegistry);
    if (ui.preview) ui.preview.addEventListener('click', previewAgentRegistry);
    if (ui.replace) ui.replace.addEventListener('click', replaceAgentRegistry);
    if (exportButton) exportButton.addEventListener('click', exportAgentRegistry);
    if (rollback) rollback.addEventListener('click', rollbackAgentRegistry);
    if (importButton && fileInput) importButton.addEventListener('click', () => fileInput.click());
    if (fileInput && ui.editor) fileInput.addEventListener('change', function () {
      const file = fileInput.files && fileInput.files[0];
      if (!file) return;
      const reader = new FileReader();
      reader.onload = function () {
        ui.editor.value = String(reader.result || '');
        registryPreview = null;
        if (ui.replace) ui.replace.disabled = true;
        if (ui.status) ui.status.textContent = 'JSON imported into the editor. Select Validate and preview changes.';
        if (ui.diff) ui.diff.textContent = 'Imported local JSON. Server-side validation has not yet run.';
      };
      reader.onerror = function () {
        if (ui.status) ui.status.textContent = 'The selected JSON file could not be read.';
      };
      reader.readAsText(file);
      fileInput.value = '';
    });
    loadAgentRegistry();
  }

  let liveProviderConfiguration = null;

  function providerElements() {
    return {
      status: document.getElementById('slAgentProviderStatus'),
      key: document.getElementById('slAgentProviderApiKey'),
      acknowledge: document.getElementById('slAgentProviderDataAck'),
      save: document.getElementById('slAgentProviderSave'),
      test: document.getElementById('slAgentProviderTest'),
      message: document.getElementById('slAgentProviderMessage')
    };
  }

  async function loadProviderConfiguration() {
    const ui = providerElements();
    if (!ui.status || !cfg.providerConfigUrl) return;
    ui.status.textContent = 'Reading encrypted provider status from the ERP server…';
    try {
      const result = await api(cfg.providerConfigUrl);
      liveProviderConfiguration = result;
      const models = result.models || {};
      document.querySelectorAll('[data-agent-model]').forEach(input => {
        const id = input.getAttribute('data-agent-model');
        if (Object.prototype.hasOwnProperty.call(models, id)) input.value = String(models[id]);
      });
      if (ui.acknowledge) ui.acknowledge.checked = !!result.data_handling_acknowledged;
      if (ui.status) {
        ui.status.className = 'sl-agent-provider-status ' + (result.configured ? 'is-ready' : 'is-blocked');
        ui.status.textContent = result.configured
          ? 'Credential saved · OpenRouter specialist settings are stored encrypted on this ERP server. This adapter supports text and ERP tools only. For image, document, spreadsheet, recorded-audio, live-voice and live-camera workflows, select and configure the multimodal OpenAI Responses adapter in Owner AI Provider Settings. “Test all 5 model assignments” checks the OpenRouter connection only; the key is never returned.'
          : 'Not configured · An authorized Owner must save the provider key over HTTPS and confirm the external data-handling notice before live model calls can run.';
      }
      if (ui.test) ui.test.disabled = !result.configured;
      if (ui.message) ui.message.textContent = result.configured ? 'Five independent specialist model assignments are loaded.' : 'The five model fields are ready; the runtime remains safely disabled until a key is saved.';
    } catch (error) {
      if (ui.status) {
        ui.status.className = 'sl-agent-provider-status is-blocked';
        ui.status.textContent = error.message || 'Provider configuration could not be loaded.';
      }
      if (ui.test) ui.test.disabled = true;
    }
  }

  function readSpecialistModels() {
    const models = {};
    document.querySelectorAll('[data-agent-model]').forEach(input => {
      models[input.getAttribute('data-agent-model')] = String(input.value || '').trim();
    });
    return models;
  }

  async function saveProviderConfiguration() {
    const ui = providerElements();
    if (!ui.save || !ui.message) return;
    if (!ui.acknowledge || !ui.acknowledge.checked) {
      ui.message.textContent = 'Confirm the external provider data-handling notice before enabling this connection.';
      return;
    }
    const apiKey = ui.key ? ui.key.value.trim() : '';
    if (!apiKey && !(liveProviderConfiguration && liveProviderConfiguration.api_key_present)) {
      ui.message.textContent = 'Enter the OpenRouter API key first.';
      return;
    }
    ui.save.disabled = true;
    if (ui.test) ui.test.disabled = true;
    ui.message.textContent = 'Encrypting and saving the provider key and five model assignments on the ERP server…';
    try {
      const result = await api(cfg.providerConfigUrl, 'POST', {
        provider: 'openrouter',
        api_key: apiKey,
        models: readSpecialistModels(),
        data_handling_acknowledged: true
      });
      liveProviderConfiguration = result.configuration || null;
      if (ui.key) ui.key.value = '';
      await loadProviderConfiguration();
      if (ui.message) ui.message.textContent = result.message || 'Provider settings saved.';
    } catch (error) {
      if (ui.message) ui.message.textContent = error.message || 'Provider settings could not be saved.';
    } finally {
      ui.save.disabled = false;
    }
  }

  async function testProviderConnection() {
    const ui = providerElements();
    if (!ui.test || !ui.message || !cfg.providerTestUrl) return;
    ui.test.disabled = true;
    ui.message.textContent = 'Testing all five specialist model assignments with harmless prompts from the ERP server. No Stockland ERP records or tool definitions are sent…';
    const specialists = [
      ['product-master', 'Product Master'],
      ['warehouse-inventory', 'Warehouse & Inventory'],
      ['retail-pos', 'Retail & POS'],
      ['procurement-receiving', 'Procurement & Receiving'],
      ['management-intelligence', 'Management Intelligence']
    ];
    const results = [];
    try {
      for (const [agentId, label] of specialists) {
        try {
          const result = await api(cfg.providerTestUrl, 'POST', { agent_id: agentId });
          results.push({
            label,
            passed: !!result.passed,
            model: String(result.model || ''),
            detail: String(result.message || '')
          });
        } catch (error) {
          results.push({ label, passed: false, model: '', detail: error.message || 'Connection test failed.' });
        }
      }
      const passed = results.filter(item => item.passed).length;
      ui.message.textContent = 'LIVE MODEL ASSIGNMENT TESTS · ' + passed + '/5 passed\n' +
        results.map(item => (item.passed ? 'PASS' : 'NOT PASSED') + ' · ' + item.label + (item.model ? ' · ' + item.model : '') + (item.detail ? ' · ' + item.detail : '')).join('\n');
    } finally {
      ui.test.disabled = !(liveProviderConfiguration && liveProviderConfiguration.configured);
    }
  }

  const OPENROUTER_OAUTH_SESSION_KEY = 'stockland.openrouter.oauth.v1';

  function base64Url(bytes) {
    let binary = '';
    bytes.forEach(byte => { binary += String.fromCharCode(byte); });
    return btoa(binary).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/g, '');
  }

  function randomUrlSafe(length) {
    const bytes = new Uint8Array(length);
    window.crypto.getRandomValues(bytes);
    return base64Url(bytes);
  }

  async function connectOpenRouterAccount() {
    const ui = providerElements();
    if (!ui.acknowledge || !ui.acknowledge.checked) {
      if (ui.message) ui.message.textContent = 'Confirm the external provider data-handling notice before connecting an account.';
      return;
    }
    if (!window.crypto || !window.crypto.subtle) {
      if (ui.message) ui.message.textContent = 'Secure browser storage and Web Crypto are required for the protected OpenRouter connection. Open the ERP over HTTPS and try again.';
      return;
    }
    const connectButton = document.getElementById('slAgentProviderConnect');
    if (connectButton) connectButton.disabled = true;
    try {
      const verifier = randomUrlSafe(32);
      const state = randomUrlSafe(32);
      const digest = await window.crypto.subtle.digest('SHA-256', new TextEncoder().encode(verifier));
      const challenge = base64Url(new Uint8Array(digest));
      const returnUrl = new URL(window.location.href);
      returnUrl.searchParams.delete('code');
      returnUrl.searchParams.delete('state');
      returnUrl.searchParams.delete('error');
      returnUrl.searchParams.delete('error_description');
      returnUrl.hash = '';
      window.sessionStorage.setItem(OPENROUTER_OAUTH_SESSION_KEY, JSON.stringify({
        state,
        verifier,
        models: readSpecialistModels(),
        acknowledged: true,
        returnUrl: returnUrl.toString()
      }));
      const callbackUrl = new URL(returnUrl.toString());
      callbackUrl.searchParams.set('state', state);
      const authorizationUrl = new URL('https://openrouter.ai/auth');
      authorizationUrl.searchParams.set('callback_url', callbackUrl.toString());
      authorizationUrl.searchParams.set('code_challenge', challenge);
      authorizationUrl.searchParams.set('code_challenge_method', 'S256');
      if (ui.message) ui.message.textContent = 'Redirecting to OpenRouter for secure account authorization…';
      window.location.assign(authorizationUrl.toString());
    } catch (error) {
      if (connectButton) connectButton.disabled = false;
      if (ui.message) ui.message.textContent = error.message || 'The OpenRouter authorization redirect could not be started.';
    }
  }

  async function completeOpenRouterAccountConnection() {
    const currentUrl = new URL(window.location.href);
    const code = currentUrl.searchParams.get('code');
    const state = currentUrl.searchParams.get('state');
    const providerError = currentUrl.searchParams.get('error');
    const providerErrorDescription = currentUrl.searchParams.get('error_description');
    if (!code && !state && !providerError) return;

    const ui = providerElements();
    let pending = null;
    try {
      pending = JSON.parse(window.sessionStorage.getItem(OPENROUTER_OAUTH_SESSION_KEY) || 'null');
      window.sessionStorage.removeItem(OPENROUTER_OAUTH_SESSION_KEY);
    } catch (_) {
      pending = null;
    }
    ['code', 'state', 'error', 'error_description'].forEach(name => currentUrl.searchParams.delete(name));
    window.history.replaceState({}, document.title, currentUrl.pathname + currentUrl.search + currentUrl.hash);

    if (providerError) {
      if (ui.message) ui.message.textContent = 'OpenRouter authorization was not completed: ' + String(providerErrorDescription || providerError).slice(0, 240);
      return;
    }
    if (!pending || !pending.state || !pending.verifier || !state || state !== pending.state || !code || pending.acknowledged !== true) {
      if (ui.message) ui.message.textContent = 'The OpenRouter return could not be verified. Start the account connection again from this ERP screen.';
      return;
    }

    if (ui.acknowledge) ui.acknowledge.checked = true;
    if (pending.models && typeof pending.models === 'object') {
      document.querySelectorAll('[data-agent-model]').forEach(input => {
        const id = input.getAttribute('data-agent-model');
        if (Object.prototype.hasOwnProperty.call(pending.models, id)) input.value = String(pending.models[id]);
      });
    }
    if (ui.message) ui.message.textContent = 'Exchanging the one-time authorization code with OpenRouter…';
    try {
      const response = await fetch('https://openrouter.ai/api/v1/auth/keys', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        credentials: 'omit',
        redirect: 'error',
        body: JSON.stringify({
          code,
          code_verifier: pending.verifier,
          code_challenge_method: 'S256'
        })
      });
      const payload = await response.json();
      const key = payload && typeof payload.key === 'string' ? payload.key : '';
      if (!response.ok || !key) {
        throw new Error((payload && payload.message) || 'OpenRouter did not return an API key for this authorization.');
      }
      if (ui.key) ui.key.value = key;
      await saveProviderConfiguration();
      if (ui.key) ui.key.value = '';
    } catch (error) {
      if (ui.key) ui.key.value = '';
      if (ui.message) ui.message.textContent = error.message || 'OpenRouter account authorization could not be completed. You can still use the API-key setup link.';
    }
  }

  function setupProviderConfiguration() {
    const ui = providerElements();
    if (!ui.status) return;
    const connectButton = document.getElementById('slAgentProviderConnect');
    if (connectButton) connectButton.addEventListener('click', connectOpenRouterAccount);
    if (ui.save) ui.save.addEventListener('click', saveProviderConfiguration);
    if (ui.test) ui.test.addEventListener('click', testProviderConnection);
    loadProviderConfiguration().then(completeOpenRouterAccountConnection).catch(() => {});
  }


  let runtimeProviderSettings = null;


  const ROUTE_SPECIALISTS = [
    ['product-master', 'Product Master'],
    ['warehouse-inventory', 'Warehouse & Inventory'],
    ['retail-pos', 'Retail & POS'],
    ['procurement-receiving', 'Procurement & Receiving'],
    ['management-intelligence', 'Management Intelligence']
  ];

  function providerRoutesElements() {
    return {
      status: document.getElementById('slAgentProviderRoutesStatus'),
      json: document.getElementById('slAgentProviderRoutesJson'),
      acknowledge: document.getElementById('slAgentProviderRoutesDataAck'),
      template: document.getElementById('slAgentProviderRoutesTemplate'),
      save: document.getElementById('slAgentProviderRoutesSave'),
      test: document.getElementById('slAgentProviderRoutesTest'),
      message: document.getElementById('slAgentProviderRoutesMessage')
    };
  }

  let quickSavedRouteConfig = null;

  function cloudflareRestEndpoint(accountId) {
    const account = String(accountId || '').trim();
    if (!/^[A-Za-z0-9]+$/.test(account)) return '';
    return 'https://api.cloudflare.com/client/v4/accounts/' + encodeURIComponent(account) + '/ai/v1/chat/completions';
  }

  function cloudflareFiveAgentRouteTemplate() {
    const endpoint = cloudflareRestEndpoint('e74b389577416bb02b84ee0027581ce9');
    const routes = {};
    ROUTE_SPECIALISTS.forEach(([id]) => {
      routes[id] = {
        enabled: false,
        protocol: 'openai_chat_completions',
        auth_mode: 'cloudflare_ai_gateway_rest',
        provider: 'cloudflare_ai_gateway',
        gateway_id: 'default',
        label: 'Cloudflare AI Gateway',
        endpoint: endpoint,
        model: '@cf/meta/llama-3.3-70b-instruct-fp8-fast',
        api_key: '',
        function_calling: true
      };
    });
    return { schema_version: '1.0.0', data_handling_acknowledged: false, routes };
  }

  function openaiFiveAgentRouteTemplate() {
    const models = {
      'product-master': 'gpt-6.2-sol',
      'warehouse-inventory': 'gpt-6-luna',
      'retail-pos': 'gpt-6.1-terra',
      'procurement-receiving': 'gpt-6.2-sol',
      'management-intelligence': 'gpt-6.3-astra'
    };
    const routes = {};
    ROUTE_SPECIALISTS.forEach(([id, label]) => {
      routes[id] = {
        enabled: false,
        provider: 'openai_responses',
        protocol: 'openai_responses',
        auth_mode: 'bearer',
        gateway_id: '',
        label: 'OpenAI Responses · ' + label,
        endpoint: 'https://api.openai.com/v1/responses',
        model: models[id],
        api_key: '',
        function_calling: true
      };
    });
    return { schema_version: '1.0.0', data_handling_acknowledged: false, routes };
  }

  function providerRoutesEditorValue(result) {
    const routes = {};
    ROUTE_SPECIALISTS.forEach(([id]) => {
      const current = result && result.routes && result.routes[id] ? result.routes[id] : {};
      routes[id] = {
        enabled: !!current.enabled,
        provider: String(current.provider || 'openai_compatible'),
        protocol: ['openai_chat_completions', 'anthropic_messages', 'openai_responses'].includes(String(current.protocol || '')) ? String(current.protocol) : 'openai_chat_completions',
        auth_mode: ['bearer', 'cloudflare_ai_gateway', 'cloudflare_ai_gateway_rest', 'anthropic'].includes(String(current.auth_mode || '')) ? String(current.auth_mode) : (String(current.protocol || '') === 'anthropic_messages' ? 'anthropic' : 'bearer'),
        gateway_id: String(current.gateway_id || ''),
        label: String(current.label || ''),
        endpoint: String(current.endpoint || ''),
        model: String(current.model || ''),
        api_key: '',
        function_calling: !!current.function_calling
      };
    });
    return { schema_version: '1.0.0', data_handling_acknowledged: !!(result && result.data_handling_acknowledged), routes };
  }

  const QUICK_PRESETS = {
    openai_responses: {
      protocol: 'openai_responses',
      auth_mode: 'bearer',
      provider: 'openai_responses',
      label: 'OpenAI Responses · per-specialist models',
      endpoint: 'https://api.openai.com/v1/responses',
      model: 'gpt-6.2-sol'
    },
    cloudflare_gateway: {
      protocol: 'openai_chat_completions',
      auth_mode: 'cloudflare_ai_gateway_rest',
      provider: 'cloudflare_ai_gateway',
      label: 'Cloudflare AI Gateway',
      model: '@cf/meta/llama-3.3-70b-instruct-fp8-fast'
    },
    stockland_router: {
      protocol: 'openai_chat_completions',
      auth_mode: 'bearer',
      provider: 'cloudflare_workers_ai',
      label: 'Stockland optional Workers AI router',
      endpoint: 'https://stockland-agent-router.aistockland.workers.dev/v1/chat/completions',
      model: '@cf/zai-org/glm-4.7-flash'
    },
    openrouter: {
      protocol: 'openai_chat_completions',
      auth_mode: 'bearer',
      provider: 'openrouter',
      label: 'OpenRouter',
      endpoint: 'https://openrouter.ai/api/v1/chat/completions',
      model: 'openrouter/free'
    },
    anthropic: {
      protocol: 'anthropic_messages',
      auth_mode: 'anthropic',
      provider: 'anthropic',
      label: 'Anthropic Messages',
      endpoint: 'https://api.anthropic.com/v1/messages',
      model: ''
    },
    custom: {
      protocol: 'openai_chat_completions',
      auth_mode: 'bearer',
      provider: 'openai_compatible',
      label: 'Custom OpenAI-compatible provider',
      endpoint: '',
      model: ''
    }
  };

  function quickPresetFromForm() {
    const select = document.getElementById('slAgentQuickProvider');
    const presetId = select ? select.value : 'cloudflare_gateway';
    const base = QUICK_PRESETS[presetId] || QUICK_PRESETS.custom;
    const endpointInput = document.getElementById('slAgentQuickEndpoint');
    const modelInput = document.getElementById('slAgentQuickModel');
    const authInput = document.getElementById('slAgentQuickAuthMode');
    const endpoint = endpointInput ? endpointInput.value.trim() : '';
    const gatewayInput = document.getElementById('slAgentQuickGateway');
    return Object.assign({}, base, {
      endpoint,
      gateway_id: gatewayInput ? gatewayInput.value.trim() : '',
      model: modelInput ? modelInput.value.trim() : '',
      auth_mode: authInput ? authInput.value : base.auth_mode
    });
  }

  function updateQuickProviderFields(resetDefaults) {
    const select = document.getElementById('slAgentQuickProvider');
    const presetId = select ? select.value : 'cloudflare_gateway';
    const preset = QUICK_PRESETS[presetId] || QUICK_PRESETS.custom;
    const cloudFields = document.getElementById('slAgentCloudflareFields');
    const endpoint = document.getElementById('slAgentQuickEndpoint');
    const model = document.getElementById('slAgentQuickModel');
    const auth = document.getElementById('slAgentQuickAuthMode');
    const account = document.getElementById('slAgentQuickAccount');
    const keyInput = document.getElementById('slAgentQuickKey');
    const keyNote = document.getElementById('slAgentQuickKeyNote');
    const usesSharedOpenAIKey = presetId === 'openai_responses';
    if (cloudFields) cloudFields.hidden = presetId !== 'cloudflare_gateway';
    if (auth) auth.value = preset.auth_mode;
    if (keyInput) {
      if (usesSharedOpenAIKey) {
        keyInput.value = '';
        keyInput.disabled = true;
        keyInput.placeholder = 'Uses the shared Owner-encrypted OpenAI credential below';
      } else {
        keyInput.disabled = false;
        keyInput.placeholder = 'Paste the provider token; it is encrypted on this ERP server';
      }
    }
    if (keyNote) {
      keyNote.textContent = usesSharedOpenAIKey
        ? 'This five-model route set reuses the single OpenAI API key saved in the separate Multimodal Provider section below. Configure, enable and test OpenAI Responses there first. The key is not copied into route JSON or returned to the browser.'
        : (presetId === 'cloudflare_gateway'
          ? 'For the current Cloudflare AI Gateway REST API, use an account token with Workers AI Read. The editable gateway name is sent as cf-aig-gateway-id; the default gateway is created automatically on its first authenticated request.'
          : 'Enter the provider API token for this route set. The ERP encrypts saved credentials on the server and never returns the value to the browser.');
    }
    if (resetDefaults) {
      if (model) model.value = preset.model || '';
      if (endpoint) {
        endpoint.dataset.userEdited = '0';
        endpoint.value = presetId === 'cloudflare_gateway'
          ? cloudflareRestEndpoint(account && account.value)
          : (preset.endpoint || '');
      }
    } else if (presetId === 'cloudflare_gateway' && endpoint && endpoint.dataset.userEdited !== '1') {
      endpoint.value = cloudflareRestEndpoint(account && account.value);
    }
  }

  function populateQuickProviderFromSaved(result) {
    if (!result || !result.routes) return;
    const currentRoutes = ROUTE_SPECIALISTS.map(([id]) => result.routes[id] || {});
    if (!currentRoutes.length || !currentRoutes[0].endpoint) return;
    const first = currentRoutes[0];
    const commonProvider = currentRoutes.every(route =>
      String(route.provider || '') === String(first.provider || '') &&
      String(route.protocol || '') === String(first.protocol || '') &&
      String(route.endpoint || '') === String(first.endpoint || '') &&
      String(route.auth_mode || '') === String(first.auth_mode || '')
    );
    if (!commonProvider) return;
    const allModelsSame = currentRoutes.every(route => String(route.model || '') === String(first.model || ''));
    const select = document.getElementById('slAgentQuickProvider');
    const endpoint = document.getElementById('slAgentQuickEndpoint');
    const model = document.getElementById('slAgentQuickModel');
    const auth = document.getElementById('slAgentQuickAuthMode');
    const account = document.getElementById('slAgentQuickAccount');
    const gateway = document.getElementById('slAgentQuickGateway');
    if (!select || !endpoint || !model) return;
    let presetId = 'custom';
    if (first.protocol === 'openai_responses' || first.provider === 'openai_responses') presetId = 'openai_responses';
    else if (first.auth_mode === 'cloudflare_ai_gateway_rest' || first.auth_mode === 'cloudflare_ai_gateway' || first.provider === 'cloudflare_ai_gateway') presetId = 'cloudflare_gateway';
    else if (first.provider === 'cloudflare_workers_ai') presetId = 'stockland_router';
    else if (first.provider === 'openrouter') presetId = 'openrouter';
    else if (first.protocol === 'anthropic_messages' || first.provider === 'anthropic') presetId = 'anthropic';
    select.value = presetId;
    endpoint.value = String(first.endpoint || '');
    endpoint.dataset.userEdited = '1';
    model.value = allModelsSame ? String(first.model || '') : String(QUICK_PRESETS[presetId].model || '');
    if (auth) auth.value = String(first.auth_mode || QUICK_PRESETS[presetId].auth_mode);
    if (presetId === 'cloudflare_gateway') {
      const match = endpoint.value.match(/^https:\/\/api\.cloudflare\.com\/client\/v4\/accounts\/([^/]+)\/ai\/v1\/chat\/completions$/);
      if (match) {
        try { if (account) account.value = decodeURIComponent(match[1]); } catch (_e) {}
      }
      if (gateway) gateway.value = String(first.gateway_id || 'default');
    }
    updateQuickProviderFields(false);
  }

  async function loadProviderRoutes() {
    const ui = providerRoutesElements();
    if (!ui.json || !cfg.providerRoutesUrl) return;
    if (ui.status) ui.status.textContent = 'Reading the five encrypted provider routes from this ERP server…';
    try {
      const result = await api(cfg.providerRoutesUrl);
      quickSavedRouteConfig = result;
      ui.json.value = JSON.stringify(providerRoutesEditorValue(result), null, 2);
      if (ui.acknowledge) ui.acknowledge.checked = !!result.data_handling_acknowledged;
      populateQuickProviderFromSaved(result);
      const readyCount = Number(result.configured_agent_count || 0);
      const credentialedCount = Number(result.credentialed_agent_count || 0);
      if (ui.status) {
        ui.status.className = 'sl-agent-provider-status ' + (readyCount === 5 ? 'is-ready' : readyCount > 0 || credentialedCount > 0 ? 'is-warning' : 'is-blocked');
        ui.status.textContent = readyCount + '/5 specialist routes enabled and ready · ' + credentialedCount + '/5 encrypted credentials saved. API tokens are never sent back to this screen.';
      }
      if (ui.test) ui.test.disabled = credentialedCount === 0;
      if (ui.message) ui.message.textContent = 'Cloudflare AI Gateway is optional and editable. Each specialist route can use its own endpoint and model. Blank advanced API-key fields retain the existing encrypted key.';
    } catch (error) {
      if (ui.status) { ui.status.className = 'sl-agent-provider-status is-blocked'; ui.status.textContent = error.message || 'Provider routes could not be loaded.'; }
      if (ui.test) ui.test.disabled = true;
    }
  }

  async function saveProviderRoutes() {
    const ui = providerRoutesElements();
    if (!ui.save || !ui.json || !ui.message) return;
    if (!ui.acknowledge || !ui.acknowledge.checked) {
      ui.message.textContent = 'Confirm the external provider data-handling notice before saving routes.';
      return;
    }
    let payload;
    try {
      payload = JSON.parse(ui.json.value);
      if (!payload || typeof payload !== 'object' || !payload.routes || typeof payload.routes !== 'object') throw new Error('Expected a schema_version and routes object.');
    } catch (error) {
      ui.message.textContent = 'Invalid provider route JSON: ' + error.message;
      return;
    }
    payload.schema_version = '1.0.0';
    payload.data_handling_acknowledged = true;
    ui.save.disabled = true;
    if (ui.test) ui.test.disabled = true;
    ui.message.textContent = 'Validating five specialist endpoints and encrypting their credentials on the ERP server…';
    try {
      const result = await api(cfg.providerRoutesUrl, 'POST', payload);
      await loadProviderRoutes();
      ui.message.textContent = result.message || 'Independent provider routes saved.';
    } catch (error) {
      ui.message.textContent = error.message || 'Provider routes could not be saved.';
    } finally {
      ui.save.disabled = false;
    }
  }

  async function testProviderRoutes() {
    const ui = providerRoutesElements();
    if (!ui.test || !ui.message || !cfg.providerRoutesTestUrl) return;
    ui.test.disabled = true;
    ui.message.textContent = 'Testing the saved specialist routes with harmless function-calling probes. No Stockland ERP records or business tools are sent…';
    const results = [];
    try {
      for (const [agentId, label] of ROUTE_SPECIALISTS) {
        try {
          const result = await api(cfg.providerRoutesTestUrl, 'POST', { agent_id: agentId });
          results.push({ label, passed: !!result.passed, model: String(result.model || ''), detail: String(result.message || '') });
        } catch (error) {
          results.push({ label, passed: false, model: '', detail: error.message || 'Route test failed.' });
        }
      }
      const passed = results.filter(item => item.passed).length;
      ui.message.textContent = 'LIVE FUNCTION-CALLING ROUTE TESTS · ' + passed + '/5 passed\n' +
        results.map(item => (item.passed ? 'PASS' : 'NOT PASSED') + ' · ' + item.label + (item.model ? ' · ' + item.model : '') + (item.detail ? ' · ' + item.detail : '')).join('\n');
      if (ui.status) {
        ui.status.className = 'sl-agent-provider-status ' + (passed === 5 ? 'is-ready' : 'is-warning');
      }
      await loadProviderRoutes();
    } finally {
      ui.test.disabled = !(quickSavedRouteConfig && Number(quickSavedRouteConfig.credentialed_agent_count || 0) > 0);
    }
  }

    function quickRoutesPayload(preset, model, key, enabledMap, endpoint, gatewayId) {
    const routes = {};
    ROUTE_SPECIALISTS.forEach(([id]) => {
      routes[id] = Object.assign({}, preset, {
        endpoint: endpoint,
        gateway_id: gatewayId || '',
        model: model,
        enabled: enabledMap ? !!enabledMap[id] : false,
        api_key: key,
        function_calling: true
      });
    });
    return { schema_version: '1.0.0', data_handling_acknowledged: true, routes };
  }

  async function quickConnectFiveAgents() {
    const ui = providerRoutesElements();
    const run = document.getElementById('slAgentQuickRun');
    const sel = document.getElementById('slAgentQuickProvider');
    const modelInput = document.getElementById('slAgentQuickModel');
    const keyInput = document.getElementById('slAgentQuickKey');
    const endpointInput = document.getElementById('slAgentQuickEndpoint');
    if (!run || !sel || !modelInput || !keyInput || !endpointInput || !ui.message) return;
    const usesOpenAIResponses = sel.value === 'openai_responses';
    const sharedOpenAIReady = !!(runtimeProviderSettings && runtimeProviderSettings.ready &&
      String(runtimeProviderSettings.adapter_id || '') === 'openai_responses');
    const model = modelInput.value.trim();
    const key = keyInput.value.trim();
    const endpoint = endpointInput.value.trim();
    const routePreset = quickPresetFromForm();
    const gatewayId = String(routePreset.gateway_id || 'default');
    const canRetainKey = usesOpenAIResponses ? sharedOpenAIReady : !!(quickSavedRouteConfig && ROUTE_SPECIALISTS.every(([id]) => {
      const existing = quickSavedRouteConfig.routes && quickSavedRouteConfig.routes[id];
      return existing && existing.api_key_present && existing.provider === routePreset.provider &&
        existing.protocol === routePreset.protocol && existing.endpoint === endpoint && String(existing.gateway_id || '') === String(routePreset.gateway_id || '');
    }));
    if (!ui.acknowledge || !ui.acknowledge.checked) { ui.message.textContent = 'Confirm the provider data-handling approval first.'; return; }
    if (usesOpenAIResponses && !sharedOpenAIReady) {
      ui.message.textContent = 'First configure, enable and test the shared OpenAI Responses provider in the Multimodal Provider section below. Save its server-encrypted OpenAI key and model settings there; the five specialists will reuse that credential.';
      return;
    }
    if (!model) { ui.message.textContent = 'Enter a model ID that supports function calling.'; return; }
    if (!/^https:\/\//i.test(endpoint)) { ui.message.textContent = 'Enter a valid HTTPS provider endpoint.'; return; }
    if (usesOpenAIResponses && endpoint !== 'https://api.openai.com/v1/responses') { ui.message.textContent = 'OpenAI specialist routes must use https://api.openai.com/v1/responses.'; return; }
    if (sel.value === 'cloudflare_gateway' && (!gatewayId || !/^[A-Za-z0-9_-]{1,64}$/.test(gatewayId))) { ui.message.textContent = 'Enter a valid Cloudflare gateway name (1–64 letters, numbers, underscore or hyphen).'; return; }
    if (!usesOpenAIResponses && ((key.length > 0 && (key.length < 16 || /\s/.test(key))) || (!key && !canRetainKey))) {
      ui.message.textContent = 'Paste a single-line provider API token, or keep the same saved provider endpoint to reuse its encrypted token.';
      return;
    }
    run.disabled = true;
    try {
      const authInput = document.getElementById('slAgentQuickAuthMode');
      routePreset.auth_mode = authInput ? authInput.value : routePreset.auth_mode;
      const draftPayload = usesOpenAIResponses
        ? openaiFiveAgentRouteTemplate()
        : quickRoutesPayload(routePreset, model, key, null, endpoint, gatewayId);
      draftPayload.data_handling_acknowledged = true;
      ui.message.textContent = 'Saving five disabled specialist routes. OpenAI uses the shared Owner-encrypted credential and a different model for each specialist…';
      await api(cfg.providerRoutesUrl, 'POST', draftPayload);
      if (keyInput) { keyInput.value = ''; keyInput.type = 'password'; }
      const passed = {};
      const lines = [];
      for (const [id, label] of ROUTE_SPECIALISTS) {
        ui.message.textContent = 'Live function-calling test · ' + label + '…';
        try {
          const result = await api(cfg.providerRoutesTestUrl, 'POST', { agent_id: id });
          passed[id] = !!result.passed;
          lines.push((result.passed ? 'PASS' : 'NOT PASSED') + ' · ' + label + (result.model ? ' · ' + result.model : '') + (result.message ? ' · ' + result.message : ''));
        } catch (error) {
          passed[id] = false;
          lines.push('NOT PASSED · ' + label + ' · ' + (error.message || 'provider test failed'));
        }
      }
      const passedCount = Object.values(passed).filter(Boolean).length;
      ui.message.textContent = 'Applying the test results: only passed specialists will be enabled…';
      if (usesOpenAIResponses) {
        Object.keys(draftPayload.routes).forEach(id => { draftPayload.routes[id].enabled = !!passed[id]; });
        await api(cfg.providerRoutesUrl, 'POST', draftPayload);
      } else {
        await api(cfg.providerRoutesUrl, 'POST', quickRoutesPayload(routePreset, model, '', passed, endpoint, gatewayId));
      }
      await loadProviderRoutes();
      ui.message.textContent = 'PROVIDER SETUP · ' + passedCount + '/5 specialists passed and are enabled\\n' + lines.join('\\n') +
        (passedCount < 5
          ? '\\nRoutes that did not pass remain disabled. Check the model, endpoint, account token permissions and provider quota, then test again.'
          : (usesOpenAIResponses
            ? '\\nAll five specialists passed OpenAI Responses function-calling tests; each active specialist now uses its own selected OpenAI model.'
            : '\\nAll five specialist routes passed their live function-calling tests.'));
    } catch (error) {
      ui.message.textContent = error.message || 'Provider setup could not finish. The ERP remains available.';
    } finally {
      run.disabled = false;
    }
  }

  function setupProviderRoutes() {
    const ui = providerRoutesElements();
    if (!ui.json) return;
    const run = document.getElementById('slAgentQuickRun');
    const provider = document.getElementById('slAgentQuickProvider');
    const endpoint = document.getElementById('slAgentQuickEndpoint');
    const account = document.getElementById('slAgentQuickAccount');
    const gateway = document.getElementById('slAgentQuickGateway');
    if (run) run.addEventListener('click', quickConnectFiveAgents);
    if (provider) provider.addEventListener('change', () => updateQuickProviderFields(true));
    if (account) account.addEventListener('input', () => updateQuickProviderFields(false));
    if (gateway) gateway.addEventListener('input', () => updateQuickProviderFields(false));
    if (endpoint) endpoint.addEventListener('input', () => { endpoint.dataset.userEdited = '1'; });
    if (ui.template) ui.template.addEventListener('click', () => {
      ui.json.value = JSON.stringify(cloudflareFiveAgentRouteTemplate(), null, 2);
      if (ui.message) ui.message.textContent = 'Cloudflare AI Gateway defaults loaded into the Advanced editor. Account ID, gateway, endpoint and model are editable; this provider is optional.';
    });
    const openaiTemplate = document.getElementById('slAgentProviderRoutesOpenAITemplate');
    if (openaiTemplate) openaiTemplate.addEventListener('click', () => {
      ui.json.value = JSON.stringify(openaiFiveAgentRouteTemplate(), null, 2);
      if (ui.message) ui.message.textContent = 'Five independent OpenAI Responses model assignments loaded. The routes reuse the shared OpenAI key saved in the separate multimodal provider section.';
    });
    if (ui.save) ui.save.addEventListener('click', saveProviderRoutes);
    if (ui.test) ui.test.addEventListener('click', testProviderRoutes);
    updateQuickProviderFields(false);
    loadProviderRoutes();
  }

  function runtimeProviderElements() {
    return {
      status: document.getElementById('slAgentRuntimeProviderStatus'),
      key: document.getElementById('slAgentRuntimeProviderApiKey'),
      endpoint: document.getElementById('slAgentRuntimeProviderEndpoint'),
      hosts: document.getElementById('slAgentRuntimeProviderHosts'),
      model: document.getElementById('slAgentRuntimeProviderModel'),
      transcription: document.getElementById('slAgentRuntimeTranscriptionModel'),
      realtime: document.getElementById('slAgentRuntimeRealtimeModel'),
      enabled: document.getElementById('slAgentRuntimeProviderEnabled'),
      acknowledge: document.getElementById('slAgentRuntimeProviderDataAck'),
      save: document.getElementById('slAgentRuntimeProviderSave'),
      test: document.getElementById('slAgentRuntimeProviderTest'),
      message: document.getElementById('slAgentRuntimeProviderMessage')
    };
  }

  function settingValue(settings, key, fallback) {
    const field = settings && settings[key];
    return field && typeof field.value === 'string' && field.value !== '' ? field.value : fallback;
  }

  async function loadRuntimeProviderConfiguration() {
    const ui = runtimeProviderElements();
    if (!ui.status || !cfg.runtimeProviderUrl) return;
    ui.status.textContent = 'Loading encrypted multimodal provider status…';
    try {
      const settings = await api(cfg.runtimeProviderUrl);
      runtimeProviderSettings = settings;
      if (ui.endpoint) ui.endpoint.value = settingValue(settings, 'endpoint', 'https://api.openai.com/v1/responses');
      if (ui.hosts) ui.hosts.value = settingValue(settings, 'allowed_hosts', 'api.openai.com');
      if (ui.model) ui.model.value = settingValue(settings, 'model', 'gpt-6.2-sol');
      if (ui.transcription) ui.transcription.value = settingValue(settings, 'transcription_model', 'gpt-transcribe');
      if (ui.realtime) ui.realtime.value = settingValue(settings, 'realtime_model', 'gpt-realtime-2.1-mini');
      if (ui.enabled) ui.enabled.checked = settingValue(settings, 'enabled', '') === '1' || !!settings.ready;
      if (ui.acknowledge) ui.acknowledge.checked = !!settings.data_handling_acknowledged;
      const activeAdapter = String(settings.adapter_id || settingValue(settings, 'adapter', 'openai_responses'));
      const keyPresent = !!(settings.api_key && settings.api_key.set);
      const ready = !!settings.ready && activeAdapter === 'openai_responses';
      const recordedAudio = !!(settings.modalities && settings.modalities.recorded_audio);
      const liveVoice = !!(settings.modalities && settings.modalities.live_voice);
      ui.status.className = 'sl-agent-provider-status ' + (ready ? 'is-ready' : 'is-blocked');
      ui.status.textContent = 'Active adapter: ' + activeAdapter + ' · API credential: ' + (keyPresent ? 'saved on server' : 'not configured') +
        ' · Recorded audio: ' + (recordedAudio ? 'configured' : 'not ready') +
        ' · Live voice: ' + (liveVoice ? 'configured' : 'not ready') +
        (ready ? ' · The floating inbox will enable only provider-declared modalities.' : ' · Enable and save an OpenAI Responses provider, a model and a server credential to activate audio features.');
      if (ui.test) ui.test.disabled = !ready || !cfg.runtimeProviderTestUrl;
    } catch (error) {
      ui.status.className = 'sl-agent-provider-status is-blocked';
      ui.status.textContent = error.message || 'Multimodal provider settings could not be loaded.';
      if (ui.test) ui.test.disabled = true;
    }
  }

  async function saveRuntimeProviderConfiguration() {
    const ui = runtimeProviderElements();
    if (!ui.save || !ui.message || !cfg.runtimeProviderUrl) return;
    if (!ui.acknowledge || !ui.acknowledge.checked) {
      ui.message.textContent = 'Confirm the provider data-handling notice before enabling external processing.';
      return;
    }
    const key = ui.key ? ui.key.value.trim() : '';
    const keyAlreadySaved = !!(runtimeProviderSettings && runtimeProviderSettings.api_key && runtimeProviderSettings.api_key.set);
    if (ui.enabled && ui.enabled.checked && !key && !keyAlreadySaved) {
      ui.message.textContent = 'Enter the OpenAI API key, or configure it as a server environment secret, before enabling this provider.';
      return;
    }
    const body = {
      adapter: 'openai_responses',
      endpoint: ui.endpoint ? ui.endpoint.value.trim() : '',
      allowed_hosts: ui.hosts ? ui.hosts.value.trim() : 'api.openai.com',
      model: ui.model ? ui.model.value.trim() : '',
      transcription_model: ui.transcription ? ui.transcription.value.trim() : 'gpt-transcribe',
      realtime_model: ui.realtime ? ui.realtime.value.trim() : 'gpt-realtime-2.1',
      enabled: !!(ui.enabled && ui.enabled.checked),
      data_handling_acknowledged: true
    };
    if (key) body.api_key = key;
    ui.save.disabled = true;
    if (ui.test) ui.test.disabled = true;
    ui.message.textContent = 'Encrypting provider credential and saving the Responses, transcription and Realtime model settings on the ERP server…';
    try {
      const result = await api(cfg.runtimeProviderUrl, 'POST', body);
      if (ui.key) ui.key.value = '';
      await loadRuntimeProviderConfiguration();
      ui.message.textContent = (result.message || 'Provider settings saved.') + (result.configuration && result.configuration.ready ? ' The selected provider is ready.' : ' The settings were saved; complete any missing model or credential fields before use.');
    } catch (error) {
      ui.message.textContent = error.message || 'Multimodal provider settings could not be saved.';
    } finally {
      ui.save.disabled = false;
    }
  }

  async function testRuntimeProviderConnection() {
    const ui = runtimeProviderElements();
    if (!ui.test || !ui.message || !cfg.runtimeProviderTestUrl) return;
    ui.test.disabled = true;
    ui.message.textContent = 'Sending a harmless connection prompt from the ERP server. No Stockland business records or tools are included…';
    try {
      const result = await api(cfg.runtimeProviderTestUrl, 'POST', {});
      ui.message.textContent = 'PASS · ' + String(result.model || 'Configured model') +
        ' · Recorded audio: ' + (result.recorded_audio ? 'available' : 'not available') +
        ' · Live voice: ' + (result.live_voice ? 'available' : 'not available') +
        ' · ' + String(result.message || 'Provider connection verified.');
      await loadRuntimeProviderConfiguration();
    } catch (error) {
      ui.message.textContent = error.message || 'Provider connection test did not pass.';
    } finally {
      ui.test.disabled = !(runtimeProviderSettings && runtimeProviderSettings.ready);
    }
  }

  function setupRuntimeProviderConfiguration() {
    const ui = runtimeProviderElements();
    if (!ui.status) return;
    if (ui.save) ui.save.addEventListener('click', saveRuntimeProviderConfiguration);
    if (ui.test) ui.test.addEventListener('click', testRuntimeProviderConnection);
    loadRuntimeProviderConfiguration();
  }

  async function loadAgents() {
    const host = document.getElementById('slAgentList');
    if (!host) return;
    try {
      const result = await api(cfg.configurationUrl);
      host.replaceChildren();
      if (!result.agents || !Object.keys(result.agents).length) host.append(node('p', '', 'No specialist definitions have been saved.'));
      else Object.keys(result.agents).forEach(id => {
        const agent = result.agents[id];
        const card = node('article', 'sl-agent-task');
        card.append(node('strong', '', agent.name + ' · v' + agent.version));
        card.append(node('p', '', agent.purpose));
        card.append(node('p', '', 'Domain: ' + agent.domain + ' · Tier: ' + agent.action_tier + ' · ' + (agent.enabled ? 'Enabled in configuration' : 'Paused')));
        const edit = node('button', 'button', 'Load into editor');
        edit.type = 'button'; edit.addEventListener('click', () => { document.getElementById('slAgentDefinition').value = JSON.stringify(editableAgent(agent), null, 2); });
        card.append(edit); host.append(card);
      });
      host.append(node('p', 'description', 'Registered capability IDs: ' + result.capabilities.join(', ')));
    } catch (error) { host.textContent = error.message; }
  }
  function setupConfiguration() {
    setupProviderConfiguration();
    setupProviderRoutes();
    setupRuntimeProviderConfiguration();
    bindRegistryControls();
    const editor = document.getElementById('slAgentDefinition');
    if (!editor) return;
    editor.value = JSON.stringify(exampleAgent(), null, 2);
    const save = document.getElementById('slAgentSave');
    const status = document.getElementById('slAgentSaveStatus');
    save.addEventListener('click', async function () {
      let definition;
      try { definition = JSON.parse(editor.value); }
      catch (error) { status.textContent = 'Invalid JSON: ' + error.message; return; }
      save.disabled = true; status.textContent = 'Validating capability and permission references…';
      try {
        const result = await api(cfg.configurationUrl, 'POST', definition);
        status.textContent = result.message || 'Agent definition saved.';
        editor.value = JSON.stringify(editableAgent(result.agent), null, 2);
        await loadAgents();
      } catch (error) { status.textContent = error.message; }
      finally { save.disabled = false; }
    });
    document.getElementById('slAgentLoadExample').addEventListener('click', () => { editor.value = JSON.stringify(exampleAgent(), null, 2); });
    document.getElementById('slAgentRefresh').addEventListener('click', loadAgents);
    loadAgents();
  }
  async function loadObservability() {
    const summaryHost = document.getElementById('slAgentObservabilitySummary');
    const eventsHost = document.getElementById('slAgentObservabilityEvents');
    if (!summaryHost || !eventsHost || !cfg.observabilityUrl) return;
    summaryHost.textContent = 'Loading metrics…';
    eventsHost.textContent = 'Loading recent events…';
    try {
      const result = await api(cfg.observabilityUrl);
      summaryHost.replaceChildren();
      const summary = result.summary || {};
      const details = node('p', '', 'Window: ' + Number(summary.window_hours || 24) + ' hours · Retention: ' + Number(summary.retention_days || 90) + ' days · Stored request payloads: ' + (summary.stored_payloads ? 'yes' : 'no'));
      summaryHost.append(details);
      if (!Array.isArray(summary.groups) || !summary.groups.length) {
        summaryHost.append(node('p', '', 'No Agent events in this reporting window.'));
      } else {
        summary.groups.forEach(group => {
          const row = node('article', 'sl-agent-task');
          row.append(
            node('strong', '', String(group.event_type || 'event') + ' · ' + String(group.status || 'status')),
            node('p', '', 'Count: ' + Number(group.count || 0) + ' · Average: ' + Number(group.avg_duration_ms || 0) + ' ms · Maximum: ' + Number(group.max_duration_ms || 0) + ' ms')
          );
          summaryHost.append(row);
        });
      }
      eventsHost.replaceChildren();
      if (!Array.isArray(result.events) || !result.events.length) {
        eventsHost.append(node('p', '', 'No recent events.'));
      } else {
        result.events.forEach(event => {
          const row = node('article', 'sl-agent-task');
          row.append(
            node('strong', '', String(event.event_type || 'event') + ' · ' + String(event.status || 'status')),
            node('p', '', 'When: ' + String(event.created_at_gmt || '') + ' UTC · User ID: ' + Number(event.user_id || 0) + ' · Specialist: ' + String(event.agent_id || 'generic')),
            node('p', '', 'Capability: ' + String(event.capability || 'none') + ' · Duration: ' + Number(event.duration_ms || 0) + ' ms · Error: ' + String(event.error_code || 'none')),
            node('code', 'sl-agent-hash', 'Request: ' + String(event.request_id || ''))
          );
          eventsHost.append(row);
        });
      }
    } catch (error) {
      summaryHost.textContent = error.message || 'Runtime metrics unavailable.';
      eventsHost.textContent = 'The Owner runtime telemetry request was not completed.';
    }
  }

  function setWorkbenchView(view) {
    activeWorkbenchView = String(view || 'developer');
    workbench.querySelectorAll('[data-agent-view]').forEach(section => {
      section.hidden = section.getAttribute('data-agent-view') !== view;
    });
    workbench.querySelectorAll('[data-agent-tab]').forEach(button => {
      const active = button.getAttribute('data-agent-tab') === view;
      button.classList.toggle('active', active);
      button.setAttribute('aria-selected', active ? 'true' : 'false');
    });
    const heading = document.getElementById('slAdminAgentTitle');
    if (heading) heading.textContent = view === 'configuration' ? 'Agent Configuration Room' : (view === 'observability' ? 'Runtime Observability' : 'ERP Developer Agent');
    if (view === 'configuration') {
      loadAgents();
      loadProviderConfiguration();
      loadRuntimeProviderConfiguration();
    }
    else if (view === 'observability') loadObservability();
    else loadTasks();
  }

  function openWorkbench(view, returnFocus) {
    if (workbench.hidden) lastFocusedElement = returnFocus || document.activeElement;
    workbench.hidden = false;
    workbench.setAttribute('aria-hidden', 'false');
    document.body.classList.add('sl-admin-agent-open');
    setWorkbenchView(view || 'developer');
    const close = document.getElementById('slAdminAgentClose');
    if (close) close.focus();
  }

  function closeWorkbench() {
    workbench.hidden = true;
    workbench.setAttribute('aria-hidden', 'true');
    document.body.classList.remove('sl-admin-agent-open');
    const restore = lastFocusedElement;
    lastFocusedElement = null;
    if (restore && typeof restore.focus === 'function' && document.contains(restore)) restore.focus();
  }

  function addProfileLaunchers() {
    const appRoot = document.getElementById('stockland-app');
    const topBar = appRoot && appRoot.querySelector('.sl-top');
    const headerHost = appRoot && (
      appRoot.querySelector('.sl-top-center') ||
      appRoot.querySelector('.sl-user') ||
      topBar
    );
    if (headerHost && !document.getElementById('slOpenAgentConfigurationMain')) {
      const headerButton = node('button', 'sl-agent-room-header-button', 'AI Agents & Configuration');
      headerButton.id = 'slOpenAgentConfigurationMain';
      headerButton.type = 'button';
      headerButton.setAttribute('aria-label', 'Open the Stockland AI Agent Configuration Room');
      headerButton.setAttribute('data-stockland-agent-room-launcher', 'header');
      headerButton.addEventListener('click', () => openWorkbench('configuration', headerButton));
      const userArea = topBar && topBar.querySelector('.sl-user');
      if (headerHost === topBar && userArea) topBar.insertBefore(headerButton, userArea);
      else headerHost.append(headerButton);
    }
    const menu = document.getElementById('slProfileMenu');
    if (!menu) return;
    const launchers = [
      { id: 'slOpenDeveloperAgent', label: 'Developer Agent', view: 'developer' },
      { id: 'slOpenAgentConfiguration', label: 'Agent Configuration Room', view: 'configuration' }
    ];
    launchers.forEach(item => {
      if (document.getElementById(item.id)) return;
      const button = node('button', 'sl-agent-admin-launcher', item.label);
      button.id = item.id;
      button.type = 'button';
      button.setAttribute('role', 'menuitem');
      button.addEventListener('click', function () {
        const trigger = document.getElementById('slProfileBtn') || document.activeElement;
        if (trigger && trigger.setAttribute) trigger.setAttribute('aria-expanded', 'false');
        menu.hidden = true;
        openWorkbench(item.view, trigger);
      });
      const commandButton = menu.querySelector('#slCommandBtn');
      if (commandButton) menu.insertBefore(button, commandButton);
      else menu.append(button);
    });
  }

  function addNavLaunchers() {
    const nav = document.getElementById('sl-nav');
    if (!nav || nav.querySelector('[data-agent-room]')) return;
    const section = node('div', 'sl-nav-section', 'AI AGENTS');
    section.setAttribute('data-agent-room-section', '1');
    nav.append(section);
    [
      { view: 'configuration', label: 'Agent Configuration Room', icon: '⚙' },
      { view: 'developer', label: 'Developer Agent', icon: '</>' },
      { view: 'observability', label: 'Agent Observability', icon: '◔' }
    ].forEach(item => {
      const button = node('button', 'sl-nav-item sl-nav-agent-room', '');
      button.type = 'button';
      button.setAttribute('data-agent-room', item.view);
      button.setAttribute('title', item.label);
      button.setAttribute('aria-label', item.label);
      const icon = node('span', 'sl-nav-icon', item.icon);
      icon.setAttribute('aria-hidden', 'true');
      button.append(icon, node('span', 'sl-nav-text', item.label));
      button.addEventListener('click', event => {
        event.preventDefault();
        event.stopPropagation();
        openWorkbench(item.view, button);
      });
      nav.append(button);
    });
  }

  window.addEventListener('stockland-agent-open-room', event => {
    const view = event && event.detail && event.detail.view ? event.detail.view : 'configuration';
    openWorkbench(view, document.activeElement);
  });

  function setupWorkbenchShell() {
    workbench.querySelectorAll('[data-agent-tab]').forEach(button => {
      button.addEventListener('click', () => setWorkbenchView(button.getAttribute('data-agent-tab')));
    });
    const observabilityRefresh = document.getElementById('slAgentObservabilityRefresh');
    if (observabilityRefresh) observabilityRefresh.addEventListener('click', loadObservability);
    const close = document.getElementById('slAdminAgentClose');
    if (close) close.addEventListener('click', closeWorkbench);
    workbench.addEventListener('click', event => {
      if (event.target === workbench) closeWorkbench();
    });
    document.addEventListener('keydown', event => {
      if (workbench.hidden) return;
      if (event.key === 'Escape') {
        closeWorkbench();
        return;
      }
      if (event.key !== 'Tab') return;
      const focusable = Array.from(workbench.querySelectorAll(FOCUSABLE_SELECTOR)).filter(element =>
        !element.hidden && element.getAttribute('aria-hidden') !== 'true' && element.getClientRects().length > 0
      );
      const dialog = workbench.querySelector('.sl-admin-agent-dialog');
      if (!focusable.length) {
        event.preventDefault();
        if (dialog) dialog.focus();
        return;
      }
      const first = focusable[0];
      const last = focusable[focusable.length - 1];
      if (event.shiftKey && (document.activeElement === first || !workbench.contains(document.activeElement))) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && (document.activeElement === last || !workbench.contains(document.activeElement))) {
        event.preventDefault();
        first.focus();
      }
    });
    addProfileLaunchers();
    addNavLaunchers();
    const observer = new MutationObserver(function () { addProfileLaunchers(); addNavLaunchers(); });
    observer.observe(document.body, { childList: true, subtree: true });
  }

  document.addEventListener('DOMContentLoaded', function () {
    setupDeveloper();
    setupConfiguration();
    setupWorkbenchShell();
    window.setInterval(function () {
      if (!workbench.hidden && activeWorkbenchView === 'developer' && !document.hidden) {
        loadTasks();
      }
    }, 8000);
  });
})();
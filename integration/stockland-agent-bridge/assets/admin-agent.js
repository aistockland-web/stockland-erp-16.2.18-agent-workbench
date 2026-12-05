(function () {
  'use strict';
  const workbench = document.getElementById('slAdminAgentWorkbench');
  if (!workbench) return;
  const cfg = {
    statusUrl: workbench.dataset.statusUrl || '',
    tasksUrl: workbench.dataset.tasksUrl || '',
    configurationUrl: workbench.dataset.configurationUrl || '',
    providerConfigUrl: workbench.dataset.providersUrl || '',
    providerTestUrl: workbench.dataset.providerTestUrl || '',
    providerSettingsUrl: workbench.dataset.providerSettingsUrl || '',
    providerSettingsTestUrl: workbench.dataset.providerSettingsTestUrl || '',
    registryUrl: workbench.dataset.registryUrl || '',
    registryPreviewUrl: workbench.dataset.registryPreviewUrl || '',
    registryRollbackUrl: workbench.dataset.registryRollbackUrl || '',
    observabilityUrl: workbench.dataset.observabilityUrl || '',
    nonce: workbench.dataset.nonce || '',
    repository: workbench.dataset.repository || '',
    baseRef: workbench.dataset.baseRef || ''
  };
  if (!cfg.statusUrl || !cfg.tasksUrl || !cfg.configurationUrl || !cfg.nonce) return;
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
  async function setupDeveloper() {
    const statusHost = document.getElementById('slDevStatus');
    if (!statusHost) return;
    try {
      const status = await api(cfg.statusUrl);
      statusHost.className = 'sl-admin-agent-status ' + (status.available ? 'is-ready' : 'is-blocked');
      statusHost.textContent = status.message + ' Repository: ' + status.repository + ' · Base: ' + status.base_ref;
    } catch (error) {
      statusHost.className = 'sl-admin-agent-status is-blocked'; statusHost.textContent = error.message;
    }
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
      finally { submit.disabled = false; }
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

  function globalProviderElements() {
    return {
      status: document.getElementById('slGlobalProviderStatus'),
      adapter: document.getElementById('slGlobalProviderAdapter'),
      enabled: document.getElementById('slGlobalProviderEnabled'),
      endpoint: document.getElementById('slGlobalProviderEndpoint'),
      model: document.getElementById('slGlobalProviderModel'),
      transcription: document.getElementById('slGlobalProviderTranscription'),
      realtime: document.getElementById('slGlobalProviderRealtime'),
      hosts: document.getElementById('slGlobalProviderHosts'),
      key: document.getElementById('slGlobalProviderKey'),
      save: document.getElementById('slGlobalProviderSave'),
      test: document.getElementById('slGlobalProviderTest'),
      clear: document.getElementById('slGlobalProviderClear'),
      message: document.getElementById('slGlobalProviderMessage')
    };
  }

  let globalProviderSettings = null;
  async function loadGlobalProviderSettings() {
    const ui = globalProviderElements();
    if (!ui.status || !cfg.providerSettingsUrl) return;
    ui.status.textContent = 'Reading encrypted Owner provider settings from the ERP server…';
    try {
      const response = await api(cfg.providerSettingsUrl);
      const view = response.provider || {};
      globalProviderSettings = view;
      ['adapter','enabled','endpoint','model','transcription_model','realtime_model','allowed_hosts'].forEach(function (field) {
        const element = ui[field === 'transcription_model' ? 'transcription' : (field === 'realtime_model' ? 'realtime' : (field === 'allowed_hosts' ? 'hosts' : field))];
        if (!element) return;
        const setting = view[field] || {};
        element.value = field === 'enabled' ? (setting.value === '1' ? '1' : '0') : String(setting.value || '');
        element.disabled = setting.source === 'server';
      });
      if (ui.adapter && Array.isArray(view.adapters)) {
        Array.from(ui.adapter.options).forEach(option => { option.disabled = !view.adapters.includes(option.value); });
      }
      if (ui.key) {
        const key = view.api_key || {};
        ui.key.value = '';
        ui.key.disabled = key.source === 'server';
        ui.key.placeholder = key.source === 'server' ? 'Fixed by server configuration' : (key.set ? 'Saved key ' + key.hint + ' — leave blank to keep' : 'Enter provider API key; encrypted before storage');
      }
      if (ui.clear) ui.clear.disabled = !(view.api_key && view.api_key.source === 'settings' && view.api_key.set);
      if (ui.test) ui.test.disabled = !view.ready;
      ui.status.className = 'sl-agent-provider-status ' + (view.ready ? 'is-ready' : 'is-blocked');
      ui.status.textContent = view.ready
        ? 'Provider configured · ' + String((view.adapter && view.adapter.value) || 'selected adapter') + ' · connection test available.'
        : 'Provider not ready · choose an adapter, endpoint and model, save the encrypted credential, then test the connection.';
      if (ui.message) ui.message.textContent = view.api_key && view.api_key.set ? 'Saved API credential is write-only; only its masked hint is displayed.' : 'No saved in-product provider credential is available.';
    } catch (error) {
      ui.status.className = 'sl-agent-provider-status is-blocked';
      ui.status.textContent = error.message || 'Owner provider settings could not be loaded.';
      if (ui.test) ui.test.disabled = true;
    }
  }

  async function saveGlobalProviderSettings(clearKey) {
    const ui = globalProviderElements();
    if (!ui.save || !ui.message || !cfg.providerSettingsUrl) return;
    const body = { clear_api_key: !!clearKey };
    // Server-defined values are read-only; omit them so the Owner save cannot
    // overwrite encrypted or environment-managed settings with blank UI values.
    if (ui.adapter && !ui.adapter.disabled) body.adapter = ui.adapter.value;
    if (ui.enabled && !ui.enabled.disabled) body.enabled = ui.enabled.value === '1';
    if (ui.endpoint && !ui.endpoint.disabled) body.endpoint = ui.endpoint.value.trim();
    if (ui.model && !ui.model.disabled) body.model = ui.model.value.trim();
    if (ui.transcription && !ui.transcription.disabled) body.transcription_model = ui.transcription.value.trim();
    if (ui.realtime && !ui.realtime.disabled) body.realtime_model = ui.realtime.value.trim();
    if (ui.hosts && !ui.hosts.disabled) body.allowed_hosts = ui.hosts.value.trim();
    const apiKey = ui.key && !ui.key.disabled ? ui.key.value.trim() : '';
    if (apiKey) body.api_key = apiKey;
    ui.save.disabled = true;
    if (ui.test) ui.test.disabled = true;
    ui.message.textContent = 'Saving provider configuration and encrypting any new API key on the ERP server…';
    try {
      const result = await api(cfg.providerSettingsUrl, 'POST', body);
      if (ui.key) ui.key.value = '';
      await loadGlobalProviderSettings();
      ui.message.textContent = result.message || 'Provider settings saved.';
    } catch (error) {
      ui.message.textContent = error.message || 'Provider settings could not be saved.';
    } finally { ui.save.disabled = false; }
  }

  async function testGlobalProviderConnection() {
    const ui = globalProviderElements();
    if (!ui.test || !ui.message || !cfg.providerSettingsTestUrl) return;
    ui.test.disabled = true;
    ui.message.textContent = 'Testing the saved provider endpoint, credential and selected model using a harmless prompt. No Stockland ERP records or tool definitions are sent…';
    try {
      const result = await api(cfg.providerSettingsTestUrl, 'POST', {});
      ui.message.textContent = result.message || 'Saved provider connection test completed.';
      await loadGlobalProviderSettings();
    } catch (error) {
      ui.message.textContent = error.message || 'Provider connection test failed. Review the endpoint, allow-list, model and server-side credential.';
    } finally {
      if (ui.test && globalProviderSettings) ui.test.disabled = !globalProviderSettings.ready;
    }
  }

  function setupGlobalProviderSettings() {
    const ui = globalProviderElements();
    if (!ui.status) return;
    if (ui.save) ui.save.addEventListener('click', function () { saveGlobalProviderSettings(false); });
    if (ui.test) ui.test.addEventListener('click', testGlobalProviderConnection);
    if (ui.clear) ui.clear.addEventListener('click', function () {
      if (window.confirm('Remove the saved encrypted API key? The configured cloud provider will stop working until a new key is saved.')) saveGlobalProviderSettings(true);
    });
    loadGlobalProviderSettings();
  }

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

  function setupProviderConfiguration() {
    const ui = providerElements();
    if (!ui.status) return;
    if (ui.save) ui.save.addEventListener('click', saveProviderConfiguration);
    if (ui.test) ui.test.addEventListener('click', testProviderConnection);
    loadProviderConfiguration();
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
    setupGlobalProviderSettings();
    setupProviderConfiguration();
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
    const headerHost = document.querySelector('#stockland-app .sl-top-center') || document.querySelector('#stockland-app .sl-user');
    if (headerHost && !document.getElementById('slOpenAgentConfigurationMain')) {
      const headerButton = node('button', 'sl-agent-room-header-button', 'AI Agents & Configuration');
      headerButton.id = 'slOpenAgentConfigurationMain';
      headerButton.type = 'button';
      headerButton.setAttribute('aria-label', 'Open the Stockland AI Agent Configuration Room');
      headerButton.addEventListener('click', () => openWorkbench('configuration', headerButton));
      headerHost.append(headerButton);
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
    const observer = new MutationObserver(addProfileLaunchers);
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
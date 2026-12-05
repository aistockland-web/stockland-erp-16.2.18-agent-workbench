(function () {
  'use strict';
  const workbench = document.getElementById('slAdminAgentWorkbench');
  if (!workbench) return;
  const cfg = {
    statusUrl: workbench.dataset.statusUrl || '',
    tasksUrl: workbench.dataset.tasksUrl || '',
    configurationUrl: workbench.dataset.configurationUrl || '',
    registryUrl: workbench.dataset.registryUrl || '',
    registryPreviewUrl: workbench.dataset.registryPreviewUrl || '',
    registryRollbackUrl: workbench.dataset.registryRollbackUrl || '',
    providerUrl: workbench.dataset.providerUrl || '',
    providerTestUrl: workbench.dataset.providerTestUrl || '',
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
    let response;
    try { response = await fetch(url, options); } catch (networkError) { throw new Error('The server could not be reached. Check the connection and try again.'); }
    let payload = null;
    try { payload = await response.json(); } catch (parseError) { payload = null; }
    if (!response.ok) throw new Error((payload && payload.message) || ('Request failed (' + response.status + ')'));
    if (payload === null) throw new Error('The server returned an unreadable response.');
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
    if (view === 'configuration') loadAgents();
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


  function setupProvider() {
    const ids = { adapter: 'slProvAdapter', endpoint: 'slProvEndpoint', model: 'slProvModel', transcription_model: 'slProvTranscription', realtime_model: 'slProvRealtime', enabled: 'slProvEnabled' };
    const el = {}; Object.keys(ids).forEach(function (k) { el[k] = document.getElementById(ids[k]); });
    const key = document.getElementById('slProvKey'), save = document.getElementById('slProvSave'), test = document.getElementById('slProvTest'), clear = document.getElementById('slProvClearKey'), status = document.getElementById('slProvStatus');
    if (!cfg.providerUrl || !el.adapter || !save) return;
    function say(text, bad) { status.textContent = text; status.style.color = bad ? '#b3261e' : ''; }
    function paint(view) {
      el.adapter.textContent = '';
      (view.adapters || []).forEach(function (id) { const o = document.createElement('option'); o.value = id; o.textContent = id; el.adapter.appendChild(o); });
      Object.keys(ids).forEach(function (k) {
        const f = view[k] || {}; const locked = f.source === 'server';
        if (k === 'enabled') { el.enabled.checked = f.value === '1'; } else if (k === 'adapter') { if (f.value) el.adapter.value = f.value; } else { el[k].value = f.value || ''; }
        el[k].disabled = locked; el[k].title = locked ? 'Fixed by server configuration' : '';
      });
      const k = view.api_key || {};
      key.value = ''; key.disabled = k.source === 'server';
      key.placeholder = k.source === 'server' ? 'Fixed by server configuration' : (k.set ? 'Saved key ' + k.hint + ' — leave empty to keep' : 'Paste the provider API key');
      clear.disabled = k.source !== 'settings';
      say(view.ready ? 'Provider settings are configured. Test the saved connection before first use.' : 'Provider is not configured yet: add the endpoint, model and key, then enable it.', false);
    }
    async function load() { try { paint((await api(cfg.providerUrl)).provider); } catch (e) { say(e.message, true); } }
    async function send(extra) {
      const body = { adapter: el.adapter.value, endpoint: el.endpoint.value, model: el.model.value, transcription_model: el.transcription_model.value, realtime_model: el.realtime_model.value, enabled: el.enabled.checked };
      Object.keys(body).forEach(function (k) { if (el[k] && el[k].disabled) delete body[k]; });
      if (key.value && !key.disabled) body.api_key = key.value;
      Object.assign(body, extra || {});
      save.disabled = true; clear.disabled = true; say('Saving…', false);
      try { paint((await api(cfg.providerUrl, 'POST', body)).provider); say('Saved. ' + status.textContent, false); } catch (e) { say(e.message, true); clear.disabled = false; } finally { save.disabled = false; }
    }
    async function testConnection() {
      if (!cfg.providerTestUrl || !test) { say('The provider connection test is not available in this installation.', true); return; }
      test.disabled = true;
      say('Testing the saved endpoint, credential and selected model…', false);
      try {
        const result = await api(cfg.providerTestUrl, 'POST', {});
        say(result.message || 'Provider connection test completed successfully.', false);
      } catch (error) {
        say(error.message || 'The connection test could not be completed. Review the saved endpoint, model and credential.', true);
      } finally { test.disabled = false; }
    }
    if (test) test.addEventListener('click', testConnection);
    save.addEventListener('click', function () { send(); });
    clear.addEventListener('click', function () { if (window.confirm('Remove the saved API key? The assistant stops working until a new key is saved.')) send({ clear_api_key: true }); });
    load();
  }

  document.addEventListener('DOMContentLoaded', function () {
    setupProvider();
    setupDeveloper();
    setupConfiguration();
    setupWorkbenchShell();
    window.setInterval(function () { if (!workbench.hidden && !document.hidden) loadTasks(); }, 8000);
  });
})();
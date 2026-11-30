(function () {
  'use strict';
  const workbench = document.getElementById('slAdminAgentWorkbench');
  if (!workbench) return;
  const cfg = {
    statusUrl: workbench.dataset.statusUrl || '',
    tasksUrl: workbench.dataset.tasksUrl || '',
    configurationUrl: workbench.dataset.configurationUrl || '',
    nonce: workbench.dataset.nonce || '',
    repository: workbench.dataset.repository || '',
    baseRef: workbench.dataset.baseRef || ''
  };
  if (!cfg.statusUrl || !cfg.tasksUrl || !cfg.configurationUrl || !cfg.nonce) return;
  async function api(url, method, body) {
    const options = { method: method || 'GET', credentials: 'same-origin', headers: { 'X-WP-Nonce': cfg.nonce, 'Accept': 'application/json' } };
    if (body !== undefined) { options.headers['Content-Type'] = 'application/json'; options.body = JSON.stringify(body); }
    const response = await fetch(url, options);
    const payload = await response.json();
    if (!response.ok) throw new Error(payload.message || 'Request failed');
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
    if (heading) heading.textContent = view === 'configuration' ? 'Agent Configuration Room' : 'ERP Developer Agent';
    if (view === 'configuration') loadAgents();
    else loadTasks();
  }

  function openWorkbench(view) {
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
        const trigger = document.getElementById('slProfileBtn');
        if (trigger) trigger.setAttribute('aria-expanded', 'false');
        menu.hidden = true;
        openWorkbench(item.view);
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
    const close = document.getElementById('slAdminAgentClose');
    if (close) close.addEventListener('click', closeWorkbench);
    workbench.addEventListener('click', event => {
      if (event.target === workbench) closeWorkbench();
    });
    document.addEventListener('keydown', event => {
      if (event.key === 'Escape' && !workbench.hidden) closeWorkbench();
    });
    addProfileLaunchers();
    const observer = new MutationObserver(addProfileLaunchers);
    observer.observe(document.body, { childList: true, subtree: true });
  }

  document.addEventListener('DOMContentLoaded', function () {
    setupDeveloper();
    setupConfiguration();
    setupWorkbenchShell();
    window.setInterval(loadTasks, 8000);
  });
})();
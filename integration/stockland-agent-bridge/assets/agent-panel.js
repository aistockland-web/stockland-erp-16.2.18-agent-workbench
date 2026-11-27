(function () {
  'use strict';
  const config = window.StocklandAgentConfig;
  if (!config || !config.endpoint || document.getElementById('slAgentLauncher')) return;
  const root = document.createElement('div');
  root.id = 'slAgentRoot';
  root.innerHTML = [
    '<button id="slAgentLauncher" class="sl-agent-launcher" type="button" aria-expanded="false" aria-controls="slAgentPanel">Stockland Agent</button>',
    '<section id="slAgentPanel" class="sl-agent-panel" hidden aria-label="Stockland Agent assistant">',
    '<header class="sl-agent-header"><div><strong>Stockland Agent</strong><small>ERP workflow assistant</small></div><div class="sl-agent-actions"><button id="slAgentNew" type="button">New chat</button><button id="slAgentClose" type="button" aria-label="Close agent">×</button></div></header>',
    '<div id="slAgentStatus" class="sl-agent-status" role="status">Checking availability…</div>',
    '<div id="slAgentMessages" class="sl-agent-messages" aria-live="polite"></div>',
    '<form id="slAgentForm" class="sl-agent-form"><label class="screen-reader-text" for="slAgentInput">Message Stockland Agent</label><textarea id="slAgentInput" rows="2" maxlength="1600" placeholder="Ask about a Stockland workflow…" required></textarea><button id="slAgentSend" type="submit">Send</button></form>',
    '<p class="sl-agent-notice">Agent answers are assistance, not approvals or ERP postings.</p>',
    '</section>'
  ].join('');
  document.body.appendChild(root);
  const launcher = root.querySelector('#slAgentLauncher');
  const panel = root.querySelector('#slAgentPanel');
  const status = root.querySelector('#slAgentStatus');
  const messages = root.querySelector('#slAgentMessages');
  const form = root.querySelector('#slAgentForm');
  const input = root.querySelector('#slAgentInput');
  const send = root.querySelector('#slAgentSend');
  let conversationId = '';

  function addMessage(role, text) {
    const item = document.createElement('div');
    item.className = 'sl-agent-message sl-agent-' + role;
    const label = document.createElement('strong');
    label.textContent = role === 'user' ? 'You' : 'Agent';
    const body = document.createElement('p');
    body.textContent = String(text || '');
    item.append(label, body);
    messages.appendChild(item);
    messages.scrollTop = messages.scrollHeight;
  }
  function openPanel() {
    panel.hidden = false;
    launcher.setAttribute('aria-expanded', 'true');
    input.focus();
  }
  function closePanel() {
    panel.hidden = true;
    launcher.setAttribute('aria-expanded', 'false');
    launcher.focus();
  }
  launcher.addEventListener('click', openPanel);
  root.querySelector('#slAgentClose').addEventListener('click', closePanel);
  root.querySelector('#slAgentNew').addEventListener('click', function () {
    conversationId = '';
    messages.replaceChildren();
    status.textContent = 'New conversation.';
    input.focus();
  });
  fetch(config.status, { credentials: 'same-origin', headers: { 'X-WP-Nonce': config.nonce } })
    .then(r => r.ok ? r.json() : Promise.reject(new Error('status unavailable')))
    .then(data => { status.textContent = data.available ? 'Ready' : 'AI provider not configured'; })
    .catch(() => { status.textContent = 'Agent status unavailable. The regular ERP is unaffected.'; });
  form.addEventListener('submit', async function (event) {
    event.preventDefault();
    const message = input.value.trim();
    if (!message || send.disabled) return;
    addMessage('user', message);
    input.value = '';
    send.disabled = true;
    status.textContent = 'Working…';
    try {
      const response = await fetch(config.endpoint, {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-WP-Nonce': config.nonce },
        body: JSON.stringify({ message, conversation_id: conversationId })
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.message || 'Agent request failed');
      conversationId = payload.conversation_id || conversationId;
      addMessage('assistant', payload.reply || 'No response.');
      status.textContent = 'Ready';
    } catch (error) {
      addMessage('assistant', error.message || 'Agent unavailable. Continue in the regular ERP workflow.');
      status.textContent = 'Request not completed';
    } finally {
      send.disabled = false;
      input.focus();
    }
  });
})();

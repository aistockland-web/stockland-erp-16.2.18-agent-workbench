(function () {
  'use strict';
  const config = window.StocklandAgentConfig;
  if (!config || !config.endpoint || document.getElementById('slAgentLauncher')) return;

  const root = document.createElement('div');
  root.id = 'slAgentRoot';
  root.innerHTML = [
    '<button id="slAgentLauncher" class="sl-agent-launcher" type="button" aria-expanded="false" aria-controls="slAgentPanel">Stockland Agent</button>',
    '<section id="slAgentPanel" class="sl-agent-panel" hidden aria-label="Stockland Agent assistant">',
    '<header class="sl-agent-header"><div><strong>Stockland Agent</strong><small>ERP workflow assistant</small></div><div class="sl-agent-actions"><button id="slAgentDrafts" type="button">My drafts</button><button id="slAgentNew" type="button">New chat</button><button id="slAgentClose" type="button" aria-label="Close agent">×</button></div></header>',
    '<div id="slAgentStatus" class="sl-agent-status" role="status">Checking availability…</div>',
    '<div id="slAgentPosUpload" class="sl-agent-pos-upload" hidden><strong>Daily POS preview</strong><p>Upload a branch POS CSV/XLSX (maximum 8 MB). This creates a preview only; Branch Manager release remains in the ERP.</p><form id="slAgentPosForm"><label for="slAgentBusinessDate">Business date</label><input id="slAgentBusinessDate" name="business_date" type="date" required><label for="slAgentPosFile">Daily POS file</label><input id="slAgentPosFile" name="file" type="file" accept=".csv,.xlsx" required><button id="slAgentPosSubmit" type="submit">Upload and preview</button></form></div>',
    '<div id="slAgentDraftList" class="sl-agent-drafts" hidden></div>',
    '<div id="slAgentMessages" class="sl-agent-messages" aria-live="polite"></div>',
    '<form id="slAgentForm" class="sl-agent-form"><label class="screen-reader-text" for="slAgentInput">Message Stockland Agent</label><textarea id="slAgentInput" rows="2" maxlength="1600" placeholder="Ask about a Stockland workflow…" required></textarea><button id="slAgentSend" type="submit">Send</button></form>',
    '<p class="sl-agent-notice">Agent answers and drafts are assistance, not approvals or ERP postings.</p>',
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
  const posPanel = root.querySelector('#slAgentPosUpload');
  const posForm = root.querySelector('#slAgentPosForm');
  const posSend = root.querySelector('#slAgentPosSubmit');
  const draftsPanel = root.querySelector('#slAgentDraftList');
  let conversationId = '';
  let busy = false;

  function addMessage(role, value) {
    const item = document.createElement('div');
    item.className = 'sl-agent-message sl-agent-' + role;
    const label = document.createElement('strong');
    label.textContent = role === 'user' ? 'You' : 'Agent';
    const body = document.createElement('p');
    body.textContent = String(value || '');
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

  async function sendChat(message, showUser) {
    if (busy) return null;
    busy = true;
    if (showUser) addMessage('user', message);
    send.disabled = true;
    status.textContent = 'Working…';
    try {
      const response = await fetch(config.endpoint, {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-WP-Nonce': config.nonce },
        body: JSON.stringify({ message: message, conversation_id: conversationId })
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.message || 'Agent request failed');
      conversationId = payload.conversation_id || conversationId;
      addMessage('assistant', payload.reply || 'No response.');
      status.textContent = 'Ready';
      return payload;
    } catch (error) {
      addMessage('assistant', error.message || 'Agent unavailable. Continue in the regular ERP workflow.');
      status.textContent = 'Request not completed';
      return null;
    } finally {
      busy = false;
      send.disabled = false;
      input.focus();
    }
  }

  launcher.addEventListener('click', openPanel);
  root.querySelector('#slAgentClose').addEventListener('click', closePanel);
  root.querySelector('#slAgentNew').addEventListener('click', async function () {
    if (conversationId && config.conversations) {
      try {
        await fetch(config.conversations + encodeURIComponent(conversationId), {
          method: 'DELETE',
          credentials: 'same-origin',
          headers: { 'X-WP-Nonce': config.nonce }
        });
      } catch (error) {
        // Local reset is still available if the server is temporarily offline.
      }
    }
    conversationId = '';
    messages.replaceChildren();
    status.textContent = 'New conversation.';
    input.focus();
  });

  root.querySelector('#slAgentDrafts').addEventListener('click', async function () {
    draftsPanel.hidden = false;
    draftsPanel.textContent = 'Loading drafts…';
    try {
      const response = await fetch(config.drafts, { credentials: 'same-origin', headers: { 'X-WP-Nonce': config.nonce } });
      if (!response.ok) throw new Error('Drafts unavailable');
      const drafts = await response.json();
      draftsPanel.replaceChildren();
      if (!Array.isArray(drafts) || !drafts.length) {
        draftsPanel.textContent = 'No saved workflow drafts.';
        return;
      }
      drafts.forEach(function (draft) {
        const card = document.createElement('div');
        card.className = 'sl-agent-draft-card';
        const title = document.createElement('strong');
        title.textContent = String(draft.domain || 'Workflow') + ' · ' + String(draft.status || 'DRAFT');
        const detail = document.createElement('p');
        detail.textContent = String(draft.objective || '');
        const reference = document.createElement('small');
        reference.textContent = String(draft.created_at || '');
        card.append(title, detail, reference);
        draftsPanel.appendChild(card);
      });
    } catch (error) {
      draftsPanel.textContent = error.message;
    }
  });

  form.addEventListener('submit', async function (event) {
    event.preventDefault();
    const message = input.value.trim();
    if (!message || busy) return;
    input.value = '';
    await sendChat(message, true);
  });

  posForm.addEventListener('submit', async function (event) {
    event.preventDefault();
    if (busy || !config.pos_preview) return;
    const fileInput = root.querySelector('#slAgentPosFile');
    if (!fileInput.files || !fileInput.files[0]) return;
    const file = fileInput.files[0];
    if (file.size > 8 * 1024 * 1024) {
      addMessage('assistant', 'The file is larger than the ERP Daily POS limit of 8 MB. Select a smaller CSV/XLSX file.');
      return;
    }
    posSend.disabled = true;
    status.textContent = 'Uploading and validating the Daily POS preview…';
    try {
      const data = new FormData(posForm);
      const response = await fetch(config.pos_preview, {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'X-WP-Nonce': config.nonce },
        body: data
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.message || 'Daily POS preview was not created');
      const jobId = payload.job_id || (payload.job && payload.job.id) || null;
      const resultStatus = payload.status || (payload.job && payload.job.status) || 'PREVIEW_CREATED';
      addMessage('assistant', 'Daily POS preview created. Job #' + String(jobId || 'unknown') + ' · status ' + String(resultStatus) + '. No sales have been released or posted.');
      fileInput.value = '';
      if (jobId) {
        await sendChat('Review Daily POS preview job #' + String(jobId) + '. Explain its current status, row exceptions and reconciliation evidence. Keep this as preview only; do not release or commit.', true);
      } else {
        status.textContent = 'Preview completed. Review the result in the ERP.';
      }
    } catch (error) {
      addMessage('assistant', error.message || 'Daily POS preview failed. No release or posting was attempted.');
      status.textContent = 'Preview not completed';
    } finally {
      posSend.disabled = false;
    }
  });

  const now = new Date();
  const localDate = new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  root.querySelector('#slAgentBusinessDate').value = localDate;

  Promise.all([
    fetch(config.status, { credentials: 'same-origin', headers: { 'X-WP-Nonce': config.nonce } }),
    fetch(config.capabilities, { credentials: 'same-origin', headers: { 'X-WP-Nonce': config.nonce } })
  ]).then(async function (responses) {
    if (!responses[0].ok || !responses[1].ok) throw new Error('Agent status unavailable');
    const state = await responses[0].json();
    const capabilities = await responses[1].json();
    status.textContent = state.available ? 'Ready' : 'AI provider not configured';
    posPanel.hidden = !Array.isArray(capabilities) || !capabilities.some(function (item) {
      return item.name === 'stockland.pos.preview_daily_sales';
    });
  }).catch(function () {
    status.textContent = 'Agent status unavailable. The regular ERP is unaffected.';
    posPanel.hidden = true;
  });
})();

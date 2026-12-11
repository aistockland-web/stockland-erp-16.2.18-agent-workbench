(function () {
  'use strict';

  const config = window.StocklandAgentConfig;
  if (!config || !config.endpoint || !document.body || document.getElementById('slAgentLauncher')) return;

  const brandName = String(config.brand_name || 'Stockland').replace(/[<>&"']/g, '').slice(0, 40) || 'Stockland';
  const root = document.createElement('div');
  root.id = 'slAgentRoot';
  root.innerHTML = [
    '<button id="slAgentLauncher" class="sl-agent-launcher" type="button" aria-expanded="false" aria-controls="slAgentPanel">Stockland Agent</button>',
    '<section id="slAgentPanel" class="sl-agent-panel" hidden role="dialog" aria-modal="false" aria-label="Stockland Agent assistant">',
    '<header class="sl-agent-header"><div class="sl-agent-title"><strong>Stockland Agent</strong><small>ERP workflow assistant</small></div><div class="sl-agent-chrome"><button id="slAgentSetup" type="button" aria-label="Open the Agent Configuration Room" title="Agent configuration" hidden>⚙</button><button id="slAgentExpand" type="button" aria-label="Expand agent window" aria-pressed="false" title="Expand or shrink">⤢</button><button id="slAgentClose" type="button" aria-label="Close agent" title="Close">×</button></div><div class="sl-agent-actions"><label for="slAgentSelect">Specialist <select id="slAgentSelect" aria-label="Choose ERP specialist"></select></label><button id="slAgentHistory" type="button">History</button><button id="slAgentHistoryOlder" type="button" hidden>Load older messages</button><button id="slAgentDrafts" type="button">My drafts</button><button id="slAgentNew" type="button">New chat</button></div></header>',
    '<div id="slAgentStatus" class="sl-agent-status" role="status">Checking availability…</div>',
    '<details class="sl-agent-device-tools">',
    '<summary>Scan item · Create labels</summary>',
    '<div class="sl-agent-device-inner">',
    '<div class="sl-agent-scan-actions"><button id="slAgentCameraStart" type="button">Open camera</button><button id="slAgentCameraStop" type="button" hidden>Stop camera</button></div>',
    '<video id="slAgentCamera" class="sl-agent-camera" muted playsinline hidden></video>',
    '<p id="slAgentScanStatus" class="sl-agent-device-status" role="status">Camera scan is optional. A handheld keyboard scanner or manual code also works.</p>',
    '<form id="slAgentScanForm" class="sl-agent-scan-form"><label for="slAgentScanCode">SKU / barcode / QR code</label><div><input id="slAgentScanCode" name="code" type="text" maxlength="128" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="Scan or enter item code" required><button id="slAgentScanSubmit" type="submit">Resolve</button></div></form>',
    '<div id="slAgentResolvedItem" class="sl-agent-resolved-item" hidden>',
    '<strong id="slAgentItemTitle"></strong><p id="slAgentItemDetail"></p><small id="slAgentItemIdentifiers"></small>',
    '<div class="sl-agent-item-actions"><button id="slAgentAskItem" type="button">Ask Agent about item</button><button id="slAgentPrintLabel" type="button">Print label</button></div>',
    '<div id="slAgentLabelPrintArea" class="sl-agent-label-print-area"><div class="sl-agent-label-copy"><strong id="slAgentLabelName"></strong><small id="slAgentLabelMeta"></small><svg id="slAgentBarcode" role="img" aria-label="Code 128 ERP SKU barcode"></svg><div id="slAgentQr" class="sl-agent-qr" aria-label="ERP SKU QR code"></div><small id="slAgentLabelSku"></small></div></div>',
    '</div></div></details>',
    '<details id="slAgentProductImport" class="sl-agent-pos-upload sl-agent-import-panel" hidden><summary>Product Master import preview</summary><p>Use the native XLSX Product Master parser. This prepares a row-level preview only; it does not create or update products.</p><form id="slAgentProductForm"><label for="slAgentProductFile">Product Master workbook (.xlsx)</label><input id="slAgentProductFile" name="file" type="file" accept=".xlsx" required><button id="slAgentProductSubmit" type="submit">Validate Product Master workbook</button></form></details>',
    '<details id="slAgentPosUpload" class="sl-agent-pos-upload sl-agent-import-panel" hidden><summary>Daily POS file preview</summary><p>Uses the native Daily POS CSV/XLSX staging and reconciliation parser. It does not release or post sales; the assigned Branch Manager remains the final and sole release approver.</p><form id="slAgentPosForm"><label for="slAgentBusinessDate">Business date</label><input id="slAgentBusinessDate" name="business_date" type="date" required><label for="slAgentPOSBranch">Branch location</label><select id="slAgentPOSBranch" name="branch_location_id" required><option value="">Choose authorized branch…</option></select><label for="slAgentPosFile">Daily POS file (.csv / .xlsx)</label><input id="slAgentPosFile" name="file" type="file" accept=".csv,.xlsx" required><button id="slAgentPosSubmit" type="submit">Upload and create preview</button></form></details>',
    '<div id="slAgentDraftList" class="sl-agent-drafts" hidden></div>',
    '<div id="slAgentMediaCapture" class="sl-agent-media-capture" hidden><video id="slAgentMediaPreview" playsinline muted hidden></video><canvas id="slAgentMediaCanvas" hidden></canvas><div id="slAgentMediaStatus" role="status"></div><div class="sl-agent-media-actions"><button id="slAgentTakePhoto" type="button" hidden>Capture photo</button><button id="slAgentRecordAudio" type="button">Record audio</button><button id="slAgentRecordVideo" type="button">Record video</button><button id="slAgentStopRecording" type="button" hidden>Stop recording</button><button id="slAgentStopMedia" type="button" hidden>Stop camera</button></div></div>',
    '<div id="slAgentMessages" class="sl-agent-messages" aria-live="polite"></div>',
    '<div id="slAgentAttachmentTray" class="sl-agent-attachment-tray" aria-live="polite"></div>',
    '<form id="slAgentForm" class="sl-agent-form"><label class="screen-reader-text" for="slAgentInput">Message Stockland Agent</label><input id="slAgentFiles" type="file" multiple accept=".pdf,.doc,.docx,.rtf,.odt,.ppt,.pptx,.txt,.md,.json,.xml,.csv,.tsv,.xls,.xlsx,image/*,audio/*,video/mp4,video/quicktime,video/webm" hidden><div class="sl-agent-composer-row"><div class="sl-agent-composer-tools"><details id="slAgentToolsMenu" class="sl-agent-tools-menu"><summary id="slAgentToolsToggle" aria-label="Add files and media" title="Add files and media">＋</summary><div class="sl-agent-tools-menu-items"><button id="slAgentAttach" class="sl-agent-tool" type="button">Attach files</button><button id="slAgentPhoto" class="sl-agent-tool" type="button">Camera photo</button><button id="slAgentLiveCamera" class="sl-agent-tool" type="button">Live camera stream</button><button id="slAgentAudio" class="sl-agent-tool" type="button">Record audio</button><button id="slAgentVideo" class="sl-agent-tool" type="button">Record video</button><button id="slAgentDeviceCheck" class="sl-agent-tool" type="button">Check this device</button><button id="slAgentOpenTools" class="sl-agent-tool" type="button" aria-controls="slAgentToolsDrawer">ERP tools</button></div></details><button id="slAgentVoiceStart" class="sl-agent-voice-button" type="button" aria-label="Start live voice" title="Start live voice" disabled>🎙</button><button id="slAgentVoiceStop" class="sl-agent-voice-button" type="button" aria-label="Stop live voice" title="Stop live voice" hidden>■</button></div><textarea id="slAgentInput" rows="2" maxlength="8000" placeholder="Ask about a Stockland workflow…" aria-label="Message Stockland Agent"></textarea><button id="slAgentSend" type="submit" aria-label="Send message" title="Send message">➤</button></div></form>',
    '<details id="slAgentMemoryDetails" class="sl-agent-memory"><summary>My saved context · optional personal memory</summary><p>Memory is off until you enable it. Only notes you explicitly save are stored for your ERP account. Saved notes are encrypted at rest and are not shared with other user accounts. Do not save passwords, API keys, tokens, payroll, customer or employee confidential information.</p><label class="sl-agent-memory-toggle"><input id="slAgentMemoryEnabled" type="checkbox"> Let Stockland Agent use my saved notes</label><form id="slAgentMemoryForm"><label for="slAgentMemoryTitle">Note title</label><input id="slAgentMemoryTitle" type="text" maxlength="120" required><label for="slAgentMemoryContent">Note text</label><textarea id="slAgentMemoryContent" rows="3" maxlength="2000" required></textarea><button id="slAgentMemorySave" type="submit">Save this note</button></form><div id="slAgentMemoryList" aria-live="polite"></div><button id="slAgentMemoryClear" type="button">Delete all notes and turn memory off</button><p id="slAgentMemoryStatus" role="status" aria-live="polite"></p></details>',    '<details id="slAgentDocumentsDetails" class="sl-agent-documents"><summary>Private document library</summary><p>Original files are encrypted outside the web root. Only your ERP account and users explicitly granted access by Stockland Owner can search them. Retrieved document text is treated as untrusted source material.</p><form id="slAgentDocumentsForm"><label for="slAgentDocumentFile">Upload a searchable document</label><input id="slAgentDocumentFile" name="document" type="file" accept=".pdf,.docx,.xlsx,.pptx,.odt,.txt,.md,.csv,.tsv,.png,.jpg,.jpeg,.webp" required><button id="slAgentDocumentUpload" type="submit">Upload and index</button></form><form id="slAgentDocumentSearchForm"><label for="slAgentDocumentSearch">Search my documents</label><input id="slAgentDocumentSearch" type="search" maxlength="200" placeholder="Enter a phrase or topic"><button type="submit">Search</button></form><button id="slAgentDocumentRefresh" type="button">Refresh library</button><div id="slAgentDocumentResults" aria-live="polite"></div><div id="slAgentDocumentList" aria-live="polite"></div><p id="slAgentDocumentStatus" role="status" aria-live="polite"></p></details>',
    '<p class="sl-agent-notice">Agent answers and drafts are assistance, not approvals or ERP postings.</p>',
    '</section>'
  ].join('').replace(/Stockland Agent/g, brandName + ' Agent').replace(/ERP workflow/g, brandName + ' workflow');
  document.body.appendChild(root);

  // Plain-permalink sites expose REST as index.php?rest_route=/..., so a query string must be joined with '&'.
  const withQuery = (url, query) => String(url) + (String(url).indexOf('?') === -1 ? '?' : '&') + query;
  const launcher = root.querySelector('#slAgentLauncher');
  const panel = root.querySelector('#slAgentPanel');
  const status = root.querySelector('#slAgentStatus');
  const messages = root.querySelector('#slAgentMessages');
  const form = root.querySelector('#slAgentForm');
  const input = root.querySelector('#slAgentInput');
  const send = root.querySelector('#slAgentSend');
  const attachmentInput = root.querySelector('#slAgentFiles');
  const attachmentTray = root.querySelector('#slAgentAttachmentTray');
  const attachButton = root.querySelector('#slAgentAttach');
  const voiceStartButton = root.querySelector('#slAgentVoiceStart');
  const voiceStopButton = root.querySelector('#slAgentVoiceStop');
  const agentSelect = root.querySelector('#slAgentSelect');
  const posPanel = root.querySelector('#slAgentPosUpload');
  const posForm = root.querySelector('#slAgentPosForm');
  const posSend = root.querySelector('#slAgentPosSubmit');
  const posBranchSelect = root.querySelector('#slAgentPOSBranch');
  const productPanel = root.querySelector('#slAgentProductImport');
  const productForm = root.querySelector('#slAgentProductForm');
  const productSend = root.querySelector('#slAgentProductSubmit');
  const draftsPanel = root.querySelector('#slAgentDraftList');
  const historyButton = root.querySelector('#slAgentHistory');
  const historyOlderButton = root.querySelector('#slAgentHistoryOlder');
  const memoryDetails = root.querySelector('#slAgentMemoryDetails');
  const memoryEnabled = root.querySelector('#slAgentMemoryEnabled');
  const memoryForm = root.querySelector('#slAgentMemoryForm');
  const memoryTitle = root.querySelector('#slAgentMemoryTitle');
  const memoryContent = root.querySelector('#slAgentMemoryContent');
  const memoryList = root.querySelector('#slAgentMemoryList');
  const memoryStatus = root.querySelector('#slAgentMemoryStatus');
  const memoryClear = root.querySelector('#slAgentMemoryClear');
  const documentsForm = root.querySelector('#slAgentDocumentsForm');
  const documentFile = root.querySelector('#slAgentDocumentFile');
  const documentUpload = root.querySelector('#slAgentDocumentUpload');
  const documentSearchForm = root.querySelector('#slAgentDocumentSearchForm');
  const documentSearchInput = root.querySelector('#slAgentDocumentSearch');
  const documentResults = root.querySelector('#slAgentDocumentResults');
  const documentList = root.querySelector('#slAgentDocumentList');
  const documentStatus = root.querySelector('#slAgentDocumentStatus');
  const documentRefresh = root.querySelector('#slAgentDocumentRefresh');
  let historyCursor = 0;
  const mediaPanel = root.querySelector('#slAgentMediaCapture');
  const mediaVideo = root.querySelector('#slAgentMediaPreview');
  const mediaCanvas = root.querySelector('#slAgentMediaCanvas');
  const mediaStatus = root.querySelector('#slAgentMediaStatus');
  const photoButton = root.querySelector('#slAgentPhoto');
  const liveCameraButton = root.querySelector('#slAgentLiveCamera');
  const audioButton = root.querySelector('#slAgentAudio');
  const videoButton = root.querySelector('#slAgentVideo');
  const takePhotoButton = root.querySelector('#slAgentTakePhoto');
  const recordAudioButton = root.querySelector('#slAgentRecordAudio');
  const recordVideoButton = root.querySelector('#slAgentRecordVideo');
  const stopRecordingButton = root.querySelector('#slAgentStopRecording');
  const stopMediaButton = root.querySelector('#slAgentStopMedia');
  let captureStream = null;
  let mediaRecorder = null;
  let mediaChunks = [];
  let mediaRecordingType = '';
  let mediaRecordingBytes = 0;
  const camera = root.querySelector('#slAgentCamera');
  const scanStatus = root.querySelector('#slAgentScanStatus');
  const scanForm = root.querySelector('#slAgentScanForm');
  const scanInput = root.querySelector('#slAgentScanCode');
  const scanButton = root.querySelector('#slAgentScanSubmit');
  const startCameraButton = root.querySelector('#slAgentCameraStart');
  const stopCameraButton = root.querySelector('#slAgentCameraStop');
  const resolvedItem = root.querySelector('#slAgentResolvedItem');
  let conversationId = '';
  let busy = false;
  let cameraStream = null;
  let cameraDetector = null;
  let cameraLoop = 0;
  let cameraBusy = false;
  let currentItem = null;
  let scanBusy = false;
  let activeSkuPicker = null;
  let activeBarcodeInput = null;
  const scannerKeyState = new WeakMap();
  const attachments = [];
  let attachmentPreviewUrls = [];
  let voicePeer = null;
  let voiceStream = null;
  let voiceChannel = null;
  let voiceAudio = null;
  let voiceToolBusy = false;
  let voiceActive = false;
  let liveVoiceAvailable = false;
  let voiceAgentId = '';
  let liveCameraFrameTimer = null;
  let liveCameraFrameGeneration = 0;
  let liveCameraFrameRequested = false;
  let liveCameraFrameSending = false;
  let liveCameraFrameCount = 0;
  let liveCameraFrameCanvas = null;
  const LIVE_CAMERA_FRAME_INTERVAL_MS = 1000;
  const LIVE_CAMERA_FRAME_MAX_FRAMES = 180;

  /* Front-end device check: microphone, camera, recording and barcode support on the device in use. */
  async function runDeviceCheck() {
    const rows = [];
    const add = function (name, ok, note) { rows.push((ok ? 'PASS' : 'FAIL') + ' · ' + name + (note ? ' — ' + note : '')); };
    add('Secure page (HTTPS or localhost)', !!window.isSecureContext, window.isSecureContext ? '' : 'microphone and camera need HTTPS');
    const md = navigator.mediaDevices;
    const probe = async function (name, constraints) {
      if (!md || typeof md.getUserMedia !== 'function') { add(name, false, 'not supported by this browser'); return; }
      try {
        const stream = await md.getUserMedia(constraints);
        const tracks = stream.getTracks();
        const label = tracks[0] && tracks[0].label ? tracks[0].label : 'device found';
        tracks.forEach(function (t) { t.stop(); });
        add(name, true, label);
      } catch (e) {
        add(name, false, e && e.name ? e.name + (e.name === 'NotAllowedError' ? ' (allow it in the browser site settings)' : '') : 'blocked');
      }
    };
    await probe('Microphone', { audio: true });
    await probe('Camera', { video: true });
    add('Audio and video recording', typeof window.MediaRecorder === 'function');
    add('Live voice (speech recognition)', !!(window.SpeechRecognition || window.webkitSpeechRecognition), 'Server-side voice still works without it');
    let barcode = 'BarcodeDetector is not available';
    let barcodeOk = false;
    if ('BarcodeDetector' in window && typeof window.BarcodeDetector.getSupportedFormats === 'function') {
      try { const f = await window.BarcodeDetector.getSupportedFormats(); barcodeOk = f.length > 0; barcode = f.join(', '); } catch (e) { barcode = 'format query failed'; }
    }
    add('Barcode scanning', barcodeOk, barcodeOk ? barcode : 'use "Camera photo" with a clear barcode image instead');
    addMessage('assistant', 'Device check\n' + rows.join('\n') + '\n\nAI provider key: use Test connection in the Owner workspace.');
  }
  document.addEventListener('click', function (e) {
    if (e.target && e.target.closest && e.target.closest('#slAgentDeviceCheck')) {
      const menu = document.querySelector('#slAgentToolsMenu');
      if (menu) menu.open = false;
      runDeviceCheck();
    }
  });

  function addMessage(role, value, details) {
    const item = document.createElement('div');
    item.className = 'sl-agent-message sl-agent-' + role;
    const label = document.createElement('strong');
    label.textContent = role === 'user' ? 'You' : 'Agent';
    const body = document.createElement('p');
    body.textContent = String(value || '');
    item.append(label, body);
    if (details) {
      const meta = document.createElement('small');
      meta.className = 'sl-agent-message-meta';
      meta.textContent = String(details);
      item.appendChild(meta);
    }
    messages.appendChild(item);
    messages.scrollTop = messages.scrollHeight;
  }

  // Keep the ERP top bar (menu, search, user card) clear of the window on phones, measured from the real layout.
  function syncTopClear() {
    const avatar = document.getElementById('slProfileBtn');
    const bottom = avatar ? Math.ceil(avatar.getBoundingClientRect().bottom) : 0;
    panel.style.setProperty('--sl-agent-top-clear', Math.min(Math.max(bottom + 12, 104), 240) + 'px');
  }
  window.addEventListener('resize', syncTopClear);
  function openPanel() {
    syncTopClear();
    panel.hidden = false;
    launcher.setAttribute('aria-expanded', 'true');
    input.focus();
  }
  function closePanel() {
    if (voiceActive) stopLiveVoice();
    if (cameraStream) stopCamera();
    if (mediaRecorder && 'recording' === mediaRecorder.state) stopRecording();
    else if (captureStream) releaseCaptureStream();
    panel.hidden = true;
    const toolsMenu = root.querySelector('#slAgentToolsMenu');
    if (toolsMenu) toolsMenu.open = false;
    if (toolsDrawer && !toolsDrawer.hidden) closeToolsDrawer();
    else root.classList.remove('sl-agent-tools-open');
    // Closing always restores the compact state so a later open cannot inherit a full-screen overlay.
    panel.classList.remove('is-expanded');
    const expand = root.querySelector('#slAgentExpand');
    if (expand) {
      expand.setAttribute('aria-pressed', 'false');
      expand.setAttribute('aria-label', 'Expand agent window');
      expand.textContent = '⤢';
    }
    launcher.setAttribute('aria-expanded', 'false');
    launcher.focus();
  }

  async function sendChat(message, showUser, files) {
    if (busy) return null;
    busy = true;
    const selectedFiles = Array.isArray(files) ? files : [];
    if (showUser) {
      const names = selectedFiles.map(file => file.name).filter(Boolean);
      addMessage('user', String(message || (names.length ? 'Please review these attachments.' : '')), names.length ? names.join(' · ') : '');
    }
    send.disabled = true;
    status.textContent = 'Working…';
    try {
      const body = new FormData();
      body.append('message', String(message || ''));
      body.append('conversation_id', conversationId);
      body.append('agent_id', agentSelect.value || 'stockland_general_runtime');
      selectedFiles.forEach(file => body.append('attachments[]', file, file.name));
      const response = await fetch(config.endpoint, {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'X-WP-Nonce': config.nonce },
        body: body
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.message || 'Agent request failed');
      conversationId = payload.conversation_id || conversationId;
      addMessage('assistant', payload.reply || 'No response.');
      (Array.isArray(payload.tool_events) ? payload.tool_events : []).forEach(function (event) {
        if (event && event.confirmation && event.confirmation.action_id) {
          renderPendingAction(event.confirmation);
        }
      });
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

  function renderPendingAction(action) {
    const card = document.createElement('div');
    card.className = 'sl-agent-confirmation-card';
    const title = document.createElement('strong');
    title.textContent = 'Review required · ' + String(action.action_type || 'ERP action');
    const summary = document.createElement('p');
    summary.textContent = String(action.summary || 'Confirm this ERP operation.');
    const expiry = document.createElement('small');
    expiry.textContent = 'This confirmation expires in 10 minutes. It is tied to your current ERP user and role.';
    const button = document.createElement('button');
    button.type = 'button';
    button.className = 'sl-agent-confirm-action';
    button.textContent = 'Confirm in Stockland';
    const result = document.createElement('div');
    result.className = 'sl-agent-confirm-result';
    button.addEventListener('click', async function () {
      if (button.disabled) return;
      if (!config.action_confirm) {
        result.textContent = 'The ERP confirmation endpoint is not available.';
        return;
      }
      button.disabled = true;
      result.textContent = 'Rechecking your ERP role and current PO state…';
      try {
        const response = await fetch(config.action_confirm, {
          method: 'POST',
          credentials: 'same-origin',
          headers: { 'Content-Type': 'application/json', 'X-WP-Nonce': config.nonce },
          body: JSON.stringify({ action_id: action.action_id })
        });
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.message || 'The ERP did not accept this action.');
        result.textContent = (payload.replayed ? 'Already completed · ' : 'Completed · ') + (payload.summary || action.summary || 'The ERP workflow has been processed.');
        button.textContent = 'Completed';
        addMessage('assistant', result.textContent, 'Stockland ERP confirmed the existing authorized procurement workflow.');
      } catch (error) {
        result.textContent = error.message || 'Confirmation failed. Check the PO in the normal ERP screen before retrying.';
        button.disabled = false;
      }
    });
    card.append(title, summary, expiry, button, result);
    messages.appendChild(card);
    messages.scrollTop = messages.scrollHeight;
  }

  function renderAttachmentTray() {
    attachmentPreviewUrls.forEach(function (url) { URL.revokeObjectURL(url); });
    attachmentPreviewUrls = [];
    attachmentTray.replaceChildren();
    attachments.forEach(function (file, index) {
      const card = document.createElement('div');
      card.className = 'sl-agent-attachment-card';
      const header = document.createElement('div');
      header.className = 'sl-agent-attachment-card-head';
      const label = document.createElement('span');
      label.textContent = String(file.name || 'attachment') + ' · ' + Math.max(1, Math.round(file.size / 1024)) + ' KB';
      const actions = document.createElement('div');
      actions.className = 'sl-agent-attachment-card-actions';
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.textContent = 'Remove';
      remove.setAttribute('aria-label', 'Remove ' + String(file.name || 'attachment'));
      remove.addEventListener('click', function () {
        attachments.splice(index, 1);
        renderAttachmentTray();
      });
      actions.appendChild(remove);
      header.append(label, actions);
      card.appendChild(header);
      if (file.type && (file.type.startsWith('image/') || file.type.startsWith('audio/') || file.type.startsWith('video/'))) {
        const url = URL.createObjectURL(file);
        attachmentPreviewUrls.push(url);
        let preview;
        if (file.type.startsWith('image/')) {
          preview = document.createElement('img');
          preview.alt = 'Preview of ' + String(file.name || 'image attachment');
          preview.loading = 'lazy';
          preview.src = url;
        } else {
          preview = document.createElement(file.type.startsWith('audio/') ? 'audio' : 'video');
          preview.controls = true;
          preview.preload = 'metadata';
          preview.src = url;
          if (preview.tagName === 'VIDEO') preview.playsInline = true;
        }
        preview.className = 'sl-agent-attachment-preview';
        card.appendChild(preview);
      }
      attachmentTray.appendChild(card);
    });
  }

  function attachmentBudget() {
    const limits = config.attachment_limits || {};
    return {
      maxFiles: Math.max(1, Number(limits.max_files || 12)),
      maxFileBytes: Math.max(1024, Number(limits.max_file_bytes || 5 * 1024 * 1024)),
      maxTotalBytes: Math.max(1024, Number(limits.max_total_bytes || 8 * 1024 * 1024))
    };
  }

  function addAttachment(file) {
    if (!file) return false;
    const budget = attachmentBudget();
    if (attachments.length >= budget.maxFiles) {
      addMessage('assistant', 'The current server allows up to ' + budget.maxFiles + ' files per assistant request.');
      return false;
    }
    if (file.size < 1 || file.size > budget.maxFileBytes) {
      addMessage('assistant', 'This file exceeds the current host/provider per-file budget of ' + Math.round(budget.maxFileBytes / 1048576 * 10) / 10 + ' MB.');
      return false;
    }
    const total = attachments.reduce((sum, item) => sum + item.size, 0) + file.size;
    if (total > budget.maxTotalBytes) {
      addMessage('assistant', 'The selected files exceed the current safe request budget of ' + Math.round(budget.maxTotalBytes / 1048576 * 10) / 10 + ' MB. Send the files in separate requests.');
      return false;
    }
    attachments.push(file);
    renderAttachmentTray();
    return true;
  }

  async function sampleVideoFrames(file) {
    const video = document.createElement('video');
    video.preload = 'metadata';
    video.muted = true;
    video.playsInline = true;
    const url = URL.createObjectURL(file);
    try {
      video.src = url;
      await new Promise((resolve, reject) => {
        video.onloadedmetadata = resolve;
        video.onerror = () => reject(new Error('The selected video could not be opened by this browser.'));
      });
      const duration = Number(video.duration);
      if (!Number.isFinite(duration) || duration <= 0) throw new Error('The video duration could not be read.');
      const times = [0, duration * 0.33, duration * 0.66].filter(t => t < duration);
      for (const time of times) {
        if (attachments.length >= attachmentBudget().maxFiles) break;
        video.currentTime = time;
        await new Promise((resolve, reject) => {
          video.onseeked = resolve;
          video.onerror = () => reject(new Error('A video frame could not be sampled.'));
        });
        const canvas = document.createElement('canvas');
        const scale = Math.min(1, 960 / Math.max(video.videoWidth, 1), 640 / Math.max(video.videoHeight, 1));
        canvas.width = Math.max(1, Math.round(video.videoWidth * scale));
        canvas.height = Math.max(1, Math.round(video.videoHeight * scale));
        canvas.getContext('2d').drawImage(video, 0, 0, canvas.width, canvas.height);
        const blob = await new Promise(resolve => canvas.toBlob(resolve, 'image/jpeg', 0.78));
        if (blob) {
          const timestamp = Math.round(time * 1000);
          addAttachment(new File([blob], 'video-frame-' + timestamp + 'ms.jpg', { type: 'image/jpeg' }));
        }
      }
      return times.length;
    } finally {
      URL.revokeObjectURL(url);
      video.removeAttribute('src');
      video.load();
    }
  }

  attachButton.addEventListener('click', function () {
    attachmentInput.click();
  });
  attachmentInput.addEventListener('change', async function () {
    const selected = Array.from(attachmentInput.files || []);
    attachmentInput.value = '';
    for (const file of selected) {
      if (file.type && file.type.startsWith('video/')) {
        if (!addAttachment(file)) continue;
        try {
          await sampleVideoFrames(file);
          addMessage('assistant', 'Video preview is ready. Key frames are attached for visual analysis; a supported audio track is transcribed when the provider is configured.');
        } catch (error) {
          addMessage('assistant', error.message || 'Video frame sampling failed.');
        }
      } else {
        addAttachment(file);
      }
    }
  });

  ['dragenter', 'dragover'].forEach(function (eventName) {
    form.addEventListener(eventName, function (event) {
      event.preventDefault();
      if (event.dataTransfer) event.dataTransfer.dropEffect = 'copy';
      form.classList.add('sl-agent-drop-active');
    });
  });
  ['dragleave', 'drop'].forEach(function (eventName) {
    form.addEventListener(eventName, function (event) {
      event.preventDefault();
      if (eventName === 'drop' && event.dataTransfer && event.dataTransfer.files) {
        Array.from(event.dataTransfer.files).forEach(addAttachment);
      }
      if (eventName === 'drop' || !form.contains(event.relatedTarget)) form.classList.remove('sl-agent-drop-active');
    });
  });

  function stopLiveCameraFrameStream() {
    liveCameraFrameRequested = false;
    liveCameraFrameGeneration += 1;
    if (liveCameraFrameTimer !== null) {
      window.clearTimeout(liveCameraFrameTimer);
      liveCameraFrameTimer = null;
    }
    if ('live' === mediaRecordingType && captureStream && captureStream.active) {
      mediaStatus.textContent = 'Camera preview remains on this device. Start live voice to resume sending camera frames to the Agent.';
    }
  }

  function startLiveCameraFrameStream() {
    if (!voiceActive || !voiceChannel || 'open' !== voiceChannel.readyState || !captureStream || !captureStream.active || 'live' !== mediaRecordingType) {
      liveCameraFrameRequested = false;
      return false;
    }
    liveCameraFrameRequested = true;
    if (liveFrameCameraStreamIsRunning()) return true;
    const generation = ++liveCameraFrameGeneration;
    liveCameraFrameCount = 0;
    try {
      voiceChannel.send(JSON.stringify({
        type: 'conversation.item.create',
        item: {
          type: 'message',
          role: 'user',
          content: [{
            type: 'input_text',
            text: 'The user has started a live camera feed. Incoming images are time-ordered JPEG frames captured approximately once per second. Use them as current visual context when answering the user by voice. Describe only visible evidence and do not assume actions or details outside the frames. The user may stop the camera at any time.'
          }]
        }
      }));
    } catch (error) {
      addMessage('assistant', 'The live camera feed could not connect to the voice session. Stop and restart the camera after reconnecting live voice.');
      return false;
    }

    addMessage('assistant', 'Live camera frames are now streaming to the selected Agent during this voice session. Stop camera to end the feed.');
    mediaStatus.textContent = 'Live camera stream connected to Agent · starting frame feed…';

    const sendNextFrame = async function () {
      liveCameraFrameTimer = null;
      if (generation !== liveCameraFrameGeneration) return;
      if (!voiceActive || !voiceChannel || 'open' !== voiceChannel.readyState || !captureStream || !captureStream.active || 'live' !== mediaRecordingType) {
        stopLiveCameraFrameStream();
        return;
      }
      if (liveCameraFrameSending) {
        liveCameraFrameTimer = window.setTimeout(sendNextFrame, 250);
        return;
      }
      if (voiceChannel.bufferedAmount > 512 * 1024) {
        mediaStatus.textContent = 'Live camera is connected; briefly slowing frames while the voice channel catches up…';
        liveCameraFrameTimer = window.setTimeout(sendNextFrame, 500);
        return;
      }
      if (!mediaVideo.videoWidth || !mediaVideo.videoHeight) {
        liveCameraFrameTimer = window.setTimeout(sendNextFrame, 500);
        return;
      }

      liveCameraFrameSending = true;
      try {
        if (!liveCameraFrameCanvas) liveCameraFrameCanvas = document.createElement('canvas');
        const scale = Math.min(1, 640 / mediaVideo.videoWidth, 360 / mediaVideo.videoHeight);
        liveCameraFrameCanvas.width = Math.max(1, Math.round(mediaVideo.videoWidth * scale));
        liveCameraFrameCanvas.height = Math.max(1, Math.round(mediaVideo.videoHeight * scale));
        const context = liveCameraFrameCanvas.getContext('2d', { alpha: false });
        if (!context) throw new Error('Camera frame canvas is unavailable.');
        context.drawImage(mediaVideo, 0, 0, liveCameraFrameCanvas.width, liveCameraFrameCanvas.height);
        const blob = await new Promise(function (resolve) {
          liveCameraFrameCanvas.toBlob(resolve, 'image/jpeg', 0.55);
        });
        if (!blob) throw new Error('The browser could not encode a camera frame.');
        const imageUrl = await new Promise(function (resolve, reject) {
          const reader = new FileReader();
          reader.onload = function () { resolve(String(reader.result || '')); };
          reader.onerror = function () { reject(new Error('The camera frame could not be read.')); };
          reader.readAsDataURL(blob);
        });
        if (generation !== liveCameraFrameGeneration || !voiceActive || !voiceChannel || 'open' !== voiceChannel.readyState || !captureStream || !captureStream.active || 'live' !== mediaRecordingType) return;
        if (voiceChannel.bufferedAmount > 512 * 1024) return;
        if (liveCameraFrameCount >= LIVE_CAMERA_FRAME_MAX_FRAMES) {
          stopLiveCameraFrameStream();
          mediaStatus.textContent = 'The 3-minute live frame budget is complete. Start the camera stream again to begin a fresh visual segment.';
          addMessage('assistant', 'The live camera segment reached its three-minute safety limit. The camera preview remains local; start a new stream segment to continue.');
          return;
        }
        voiceChannel.send(JSON.stringify({
          type: 'conversation.item.create',
          item: {
            type: 'message',
            role: 'user',
            content: [{
              type: 'input_image',
              image_url: imageUrl
            }]
          }
        }));
        liveCameraFrameCount += 1;
        if (0 === liveCameraFrameCount % 5) {
          mediaStatus.textContent = 'Live camera stream active · ' + liveCameraFrameCount + ' frames sent. Stop camera to end the feed.';
        }
      } catch (error) {
        if (generation === liveCameraFrameGeneration) {
          stopLiveCameraFrameStream();
          addMessage('assistant', error.message || 'Live camera frame streaming stopped. Camera preview and snapshots remain available.');
        }
      } finally {
        liveCameraFrameSending = false;
        if (generation === liveCameraFrameGeneration && voiceActive && voiceChannel && 'open' === voiceChannel.readyState && captureStream && captureStream.active && 'live' === mediaRecordingType) {
          liveCameraFrameTimer = window.setTimeout(sendNextFrame, LIVE_CAMERA_FRAME_INTERVAL_MS);
        } else if (generation !== liveCameraFrameGeneration && liveCameraFrameRequested && voiceActive && voiceChannel && 'open' === voiceChannel.readyState && captureStream && captureStream.active && 'live' === mediaRecordingType) {
          startLiveCameraFrameStream();
        }
      }
    };
    sendNextFrame();
    return true;
  }

  function liveFrameCameraStreamIsRunning() {
    return liveCameraFrameSending || liveCameraFrameTimer !== null;
  }

  function releaseCaptureStream() {
    stopLiveCameraFrameStream();
    if (captureStream) {
      captureStream.getTracks().forEach(track => track.stop());
      captureStream = null;
    }
    mediaVideo.pause();
    mediaVideo.srcObject = null;
    mediaVideo.hidden = true;
    stopMediaButton.hidden = true;
    takePhotoButton.hidden = true;
    takePhotoButton.textContent = 'Capture photo';
    stopRecordingButton.hidden = true;
    recordAudioButton.hidden = false;
    recordVideoButton.hidden = false;
    mediaPanel.hidden = true;
  }

  async function startCapture(mode) {
    if (!navigator.mediaDevices || typeof navigator.mediaDevices.getUserMedia !== 'function') {
      addMessage('assistant', 'This browser does not provide camera/microphone capture. Use the attachment control to upload an existing file.');
      return false;
    }
    if (!window.isSecureContext) {
      addMessage('assistant', 'Camera and microphone capture require HTTPS or localhost. File upload remains available.');
      return false;
    }
    if (captureStream) releaseCaptureStream();
    if (cameraStream) await stopCamera();
    if (voiceActive && 'live' !== mode) await stopLiveVoice();
    const needsVideo = 'photo' === mode || 'live' === mode || 'video' === mode;
    const constraints = needsVideo
      ? { audio: 'video' === mode, video: { facingMode: { ideal: 'environment' }, width: { ideal: 1280 }, height: { ideal: 720 } } }
      : { audio: true, video: false };
    mediaStatus.textContent = 'Requesting explicit ' + (needsVideo ? 'camera' : 'microphone') + ' permission…';
    mediaPanel.hidden = false;
    try {
      captureStream = await navigator.mediaDevices.getUserMedia(constraints);
      if (needsVideo) {
        mediaVideo.srcObject = captureStream;
        mediaVideo.hidden = false;
        await mediaVideo.play();
      }
      stopMediaButton.hidden = false;
      mediaRecordingType = mode;
      if ('photo' === mode || 'live' === mode) {
        takePhotoButton.hidden = false;
        takePhotoButton.textContent = 'Capture snapshot';
        recordAudioButton.hidden = true;
        recordVideoButton.hidden = true;
        mediaStatus.textContent = voiceActive ? 'Live camera preview ready. Connecting visual frames to the selected Agent…' : 'Live camera preview is local to this device. Start live voice to stream frames to the selected Agent, or capture snapshots for a normal chat.';
        if ('live' === mode && voiceActive) startLiveCameraFrameStream();
        return true;
      }
      if (!window.MediaRecorder) {
        releaseCaptureStream();
        addMessage('assistant', 'Media recording is not supported by this browser. You can still upload recorded audio or video files.');
        return false;
      }
      const candidates = 'audio' === mode
        ? ['audio/webm;codecs=opus', 'audio/webm', 'audio/mp4']
        : ['video/webm;codecs=vp9,opus', 'video/webm;codecs=vp8,opus', 'video/webm'];
      const mimeType = candidates.find(type => MediaRecorder.isTypeSupported(type)) || '';
      mediaRecorder = mimeType ? new MediaRecorder(captureStream, { mimeType }) : new MediaRecorder(captureStream);
      mediaChunks = [];
      mediaRecordingBytes = 0;
      mediaRecorder.addEventListener('dataavailable', function (event) {
        if (!event.data || !event.data.size) return;
        mediaRecordingBytes += event.data.size;
        const maxFile = attachmentBudget().maxFileBytes;
        if (mediaRecordingBytes > maxFile) {
          mediaStatus.textContent = 'Recording reached the current host upload budget. Finalizing the recording safely…';
          if (mediaRecorder && mediaRecorder.state === 'recording') mediaRecorder.stop();
          return;
        }
        mediaChunks.push(event.data);
      });
      mediaRecorder.addEventListener('stop', async function () {
        const type = mediaRecorder && mediaRecorder.mimeType ? mediaRecorder.mimeType : ('audio' === mode ? 'audio/webm' : 'video/webm');
        const exceeded = mediaRecordingBytes > attachmentBudget().maxFileBytes;
        const extension = type.indexOf('mp4') >= 0 ? 'mp4' : 'webm';
        const blob = new Blob(mediaChunks, { type: type });
        const file = new File([blob], 'stockland-' + mode + '-' + Date.now() + '.' + extension, { type: type });
        mediaRecorder = null;
        mediaChunks = [];
        releaseCaptureStream();
        if (exceeded || !file.size) {
          addMessage('assistant', 'The recording exceeded this hosting environment’s accepted upload budget and was not attached. Increase the hosting upload/post limits or record a shorter clip.');
          return;
        }
        if (!addAttachment(file)) return;
        if ('video' === mode) {
          try {
            const frames = await sampleVideoFrames(file);
            addMessage('assistant', 'Recorded video attached with ' + frames + ' timestamped frame samples. The backend transcribes the supported audio track and analyses the sampled frames.');
          } catch (error) {
            addMessage('assistant', 'Video attached. Frame sampling could not be completed: ' + (error.message || 'unsupported media'));
          }
        } else {
          addMessage('assistant', 'Audio recording attached. It will be transcribed by the configured provider when you send your message.');
        }
      });
      mediaRecorder.start(1000);
      recordAudioButton.hidden = true;
      recordVideoButton.hidden = true;
      stopRecordingButton.hidden = false;
      mediaStatus.textContent = 'Recording ' + mode + '. Press Stop recording to attach it.';
      return true;
    } catch (error) {
      releaseCaptureStream();
      addMessage('assistant', 'Media permission was denied or the device is unavailable. Use a file upload instead.');
      return false;
    }
  }

  function stopRecording() {
    if (mediaRecorder && 'recording' === mediaRecorder.state) {
      mediaStatus.textContent = 'Finalizing recording…';
      stopRecordingButton.hidden = true;
      mediaRecorder.stop();
      return;
    }
    releaseCaptureStream();
  }

  async function capturePhoto() {
    if (!captureStream || !mediaVideo.videoWidth || !mediaVideo.videoHeight) {
      mediaStatus.textContent = 'The camera is not ready yet.';
      return;
    }
    const scale = Math.min(1, 1920 / mediaVideo.videoWidth, 1440 / mediaVideo.videoHeight);
    mediaCanvas.width = Math.max(1, Math.round(mediaVideo.videoWidth * scale));
    mediaCanvas.height = Math.max(1, Math.round(mediaVideo.videoHeight * scale));
    mediaCanvas.getContext('2d').drawImage(mediaVideo, 0, 0, mediaCanvas.width, mediaCanvas.height);
    const blob = await new Promise(resolve => mediaCanvas.toBlob(resolve, 'image/jpeg', 0.9));
    const keepLiveCamera = 'live' === mediaRecordingType;
    if (!keepLiveCamera) releaseCaptureStream();
    if (!blob) {
      mediaStatus.textContent = 'The browser could not capture a photo from the camera.';
      return;
    }
    const file = new File([blob], 'stockland-camera-' + Date.now() + '.jpg', { type: 'image/jpeg' });
    if (addAttachment(file)) {
      addMessage('assistant', keepLiveCamera ? 'Snapshot added to the attachment tray. Capture another snapshot or stop the live camera.' : 'Camera photo attached. It will be analysed by the selected vision-capable provider after you send your message.');
      if (keepLiveCamera) mediaStatus.textContent = 'Snapshot selected. Live camera remains active; capture another or stop camera.';
    }
  }

  // Capture controls live in the ERP tools drawer. Open it from the plus menu so
  // the active recording/camera session always has visible Stop and Capture controls.
  function launchCapture(mode) {
    openToolsDrawer(false);
    startCapture(mode);
  }
  photoButton.addEventListener('click', function () { launchCapture('photo'); });
  liveCameraButton.addEventListener('click', function () { launchCapture('live'); });
  audioButton.addEventListener('click', function () { launchCapture('audio'); });
  videoButton.addEventListener('click', function () { launchCapture('video'); });
  takePhotoButton.addEventListener('click', capturePhoto);
  recordAudioButton.addEventListener('click', function () { launchCapture('audio'); });
  recordVideoButton.addEventListener('click', function () { launchCapture('video'); });
  stopRecordingButton.addEventListener('click', stopRecording);
  stopMediaButton.addEventListener('click', stopRecording);

  async function stopLiveVoice() {
    stopLiveCameraFrameStream();
    voiceActive = false;
    voiceAgentId = '';
    voiceToolBusy = false;
    if (voiceChannel) {
      try { voiceChannel.close(); } catch (error) { /* already closed */ }
      voiceChannel = null;
    }
    if (voicePeer) {
      try { voicePeer.close(); } catch (error) { /* already closed */ }
      voicePeer = null;
    }
    if (voiceStream) {
      voiceStream.getTracks().forEach(track => track.stop());
      voiceStream = null;
    }
    if (voiceAudio) {
      voiceAudio.pause();
      voiceAudio.srcObject = null;
      voiceAudio.remove();
      voiceAudio = null;
    }
    voiceStartButton.hidden = false;
    voiceStartButton.disabled = !liveVoiceAvailable;
    agentSelect.disabled = agentSelect.options.length < 2;
    voiceStopButton.hidden = true;
    status.textContent = 'Voice session ended. Text chat remains available.';
  }

  /**
   * Fail closed on a Realtime error: release the live camera capture and the
   * microphone peer before presenting the error. A provider error must never
   * leave a capture track active behind an apparently stopped conversation.
   */
  function terminateLiveVoice(message) {
    if (captureStream) releaseCaptureStream();
    stopLiveVoice();
    addMessage('assistant', String(message || 'Realtime voice stopped. Microphone and camera capture have been released.'));
    status.textContent = 'Voice error · microphone and camera stopped';
  }

  async function executeVoiceTool(call) {
    if (!call || !call.name || !call.call_id || voiceToolBusy) return;
    voiceToolBusy = true;
    try {
      const response = await fetch(config.voice_tool, {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-WP-Nonce': config.nonce },
        body: JSON.stringify({
          agent_id: voiceAgentId || 'stockland_general_runtime',
          name: call.name,
          arguments: call.arguments || '{}'
        })
      });
      const payload = await response.json();
      const result = response.ok ? payload : { ok: false, error: payload.message || 'The ERP rejected this voice tool request.' };
      if (result && result.requires_confirmation && result.action_id) {
        renderPendingAction({ action_id: result.action_id, action_type: result.action_type, summary: result.summary, expires_at: result.expires_at });
      }
      if (voiceChannel && voiceChannel.readyState === 'open') {
        voiceChannel.send(JSON.stringify({
          type: 'conversation.item.create',
          item: { type: 'function_call_output', call_id: call.call_id, output: JSON.stringify(result) }
        }));
        voiceChannel.send(JSON.stringify({ type: 'response.create' }));
      }
    } catch (error) {
      if (voiceChannel && voiceChannel.readyState === 'open') {
        voiceChannel.send(JSON.stringify({
          type: 'conversation.item.create',
          item: { type: 'function_call_output', call_id: call.call_id, output: JSON.stringify({ ok: false, error: 'ERP tool request did not complete.' }) }
        }));
        voiceChannel.send(JSON.stringify({ type: 'response.create' }));
      }
      addMessage('assistant', error.message || 'Voice tool could not complete.');
    } finally {
      voiceToolBusy = false;
    }
  }

  function handleVoiceEvent(raw) {
    let event;
    try { event = JSON.parse(raw); } catch (error) { return; }
    if (event.type === 'error') {
      const message = event.error && event.error.message ? event.error.message : 'Realtime session error.';
      terminateLiveVoice(message);
      return;
    }
    if (event.type === 'conversation.item.input_audio_transcription.completed' && event.transcript) {
      addMessage('user', event.transcript, 'Voice transcription');
      return;
    }
    if (event.type === 'response.output_audio_transcript.done' && event.transcript) {
      addMessage('assistant', event.transcript, 'Live voice response');
      return;
    }
    if (event.type === 'response.output_text.done' && event.text) {
      addMessage('assistant', event.text, 'Live voice response');
      return;
    }
    if (event.type === 'response.done') {
      const output = event.response && Array.isArray(event.response.output) ? event.response.output : [];
      const calls = output.filter(item => item && item.type === 'function_call');
      calls.reduce((promise, call) => promise.then(() => executeVoiceTool(call)), Promise.resolve());
    }
  }

  function waitForIceGatheringComplete(peer, timeoutMs) {
    if (!peer || 'complete' === peer.iceGatheringState) return Promise.resolve(true);
    return new Promise(resolve => {
      let finished = false;
      const finish = value => {
        if (finished) return;
        finished = true;
        clearTimeout(timer);
        peer.removeEventListener('icegatheringstatechange', onState);
        resolve(value);
      };
      const onState = () => {
        if ('complete' === peer.iceGatheringState) finish(true);
      };
      const timer = setTimeout(() => finish('complete' === peer.iceGatheringState), timeoutMs || 8000);
      peer.addEventListener('icegatheringstatechange', onState);
    });
  }

  async function startLiveVoice() {
    if (!config.voice_session || !liveVoiceAvailable) {
      addMessage('assistant', 'Live voice is not configured for the selected provider/model. Text chat and recorded audio remain available where enabled.');
      return;
    }
    if (!window.isSecureContext || !navigator.mediaDevices || typeof navigator.mediaDevices.getUserMedia !== 'function') {
      addMessage('assistant', 'Live voice requires HTTPS and microphone permission. File audio and text remain available.');
      return;
    }
    if (!window.RTCPeerConnection) {
      addMessage('assistant', 'This browser does not support WebRTC. Use recorded audio upload or text chat.');
      return;
    }
    const requestedAgentId = agentSelect.value || 'stockland_general_runtime';
    agentSelect.disabled = true;
    voiceStartButton.disabled = true;
    status.textContent = 'Requesting microphone access and preparing a secure WebRTC offer…';
    try {
      voicePeer = new RTCPeerConnection();
      voiceAudio = document.createElement('audio');
      voiceAudio.autoplay = true;
      voiceAudio.playsInline = true;
      voiceAudio.hidden = true;
      document.body.appendChild(voiceAudio);
      voicePeer.ontrack = event => {
        if (event.streams && event.streams[0]) {
          voiceAudio.srcObject = event.streams[0];
          voiceAudio.play().catch(() => addMessage('assistant', 'Voice is connected. Tap the page once if your browser blocks automatic audio playback.'));
        }
      };
      voicePeer.onconnectionstatechange = () => {
        if (voicePeer && 'failed' === voicePeer.connectionState) {
          terminateLiveVoice('The live voice network connection failed. Restart voice or use recorded audio.');
        }
      };
      voiceStream = await navigator.mediaDevices.getUserMedia({ audio: true, video: false });
      voiceStream.getAudioTracks().forEach(track => voicePeer.addTrack(track, voiceStream));
      voiceChannel = voicePeer.createDataChannel('oai-events');
      voiceChannel.addEventListener('message', event => handleVoiceEvent(event.data));
      voiceChannel.addEventListener('open', function () { if (voiceActive && 'live' === mediaRecordingType && captureStream) startLiveCameraFrameStream(); });
      const offer = await voicePeer.createOffer();
      await voicePeer.setLocalDescription(offer);
      const iceReady = await waitForIceGatheringComplete(voicePeer, 8000);
      const localSdp = voicePeer.localDescription && voicePeer.localDescription.sdp ? voicePeer.localDescription.sdp : '';
      if (!iceReady || !localSdp || localSdp.length > 50000) {
        throw new Error('The browser could not finish gathering a valid WebRTC network offer. Check the network and try again.');
      }
      status.textContent = 'Establishing the encrypted voice session through the Stockland ERP server…';
      const answerResponse = await fetch(config.voice_session, {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-WP-Nonce': config.nonce },
        body: JSON.stringify({ agent_id: requestedAgentId, sdp: localSdp })
      });
      const session = await answerResponse.json();
      if (!answerResponse.ok || !session.answer_sdp || String(session.answer_sdp).indexOf('v=') !== 0) {
        throw new Error(session.message || 'The ERP server could not establish the Realtime voice session.');
      }
      voiceAgentId = String(session.agent_id || requestedAgentId);
      await voicePeer.setRemoteDescription({ type: 'answer', sdp: session.answer_sdp });
      voiceActive = true;
      if ('live' === mediaRecordingType && captureStream && voiceChannel && 'open' === voiceChannel.readyState) startLiveCameraFrameStream();
      voiceStartButton.hidden = true;
      voiceStopButton.hidden = false;
      status.textContent = 'Live voice connected. Speak naturally; you can interrupt the assistant.';
      addMessage('assistant', 'Live voice is connected. Your microphone is active; press Stop voice to end the session. The provider API key remains on the ERP server.');
    } catch (error) {
      terminateLiveVoice(error.message || 'Live voice could not connect.');
    }
  }

  voiceStartButton.addEventListener('click', startLiveVoice);
  voiceStopButton.addEventListener('click', stopLiveVoice);

  function normalizeScannedCode(value) {
    return String(value || '').trim().replace(/^(?:STKSKU|SKU):/i, '');
  }

  async function resolveItem(value, source) {
    const code = String(value || '').trim();
    if (!code || scanBusy || !config.item_resolve) return null;
    scanBusy = true;
    scanButton.disabled = true;
    scanStatus.textContent = source === 'camera' ? 'Resolving scanned code in Product Master…' : 'Resolving item…';
    try {
      const response = await fetch(withQuery(config.item_resolve, 'code=' + encodeURIComponent(code)), {
        credentials: 'same-origin',
        headers: { 'X-WP-Nonce': config.nonce }
      });
      const payload = await response.json();
      if (!response.ok) {
        const requestError = new Error(payload.message || 'Item could not be resolved');
        requestError.code = payload.code || '';
        throw requestError;
      }
      renderResolvedItem(payload);
      scanStatus.textContent = 'Exact Product Master match found. No stock or product data was changed.';
      return payload;
    } catch (error) {
      scanStatus.textContent = error.message || 'No exact Product Master match was found.';
      if (activeBarcodeInput) {
        const target = activeBarcodeInput;
        activeBarcodeInput = null;
        if (error.code === 'stockland_agent_item_not_found') {
          target.value = String(value || '').trim();
          target.dispatchEvent(new Event('input', { bubbles: true }));
          target.dispatchEvent(new Event('change', { bubbles: true }));
          addMessage('assistant', 'No existing Product Master item matches this barcode. The barcode is staged in the current new-item draft. The server assigns the SKU only when the Product Master record is saved and duplicate checks pass.');
        } else {
          addMessage('assistant', error.message || 'The Product Master barcode lookup did not complete. No new SKU was generated.');
        }
      }
      if (activeSkuPicker) {
        activeSkuPicker = null;
      }
      if (source === 'camera' || source === 'wedge') addMessage('assistant', scanStatus.textContent);
      return null;
    } finally {
      scanBusy = false;
      scanButton.disabled = false;
    }
  }

  function appendSvgMarkup(host, markup) {
    const doc = new DOMParser().parseFromString(String(markup), 'image/svg+xml');
    const element = doc.documentElement;
    if (!element || element.localName !== 'svg' || doc.querySelector('parsererror')) {
      throw new Error('The label generator returned an invalid SVG.');
    }
    host.replaceChildren(document.importNode(element, true));
  }

  function renderResolvedItem(item) {
    currentItem = item;
    resolvedItem.hidden = false;
    if (activeSkuPicker) {
      const picker = activeSkuPicker;
      activeSkuPicker = null;
      selectResolvedSkuForPicker(picker, item);
    }
    if (activeBarcodeInput) {
      const field = activeBarcodeInput;
      activeBarcodeInput = null;
      field.value = String(item.barcode || item.gtin || scanInput.value || '');
      field.dispatchEvent(new Event('input', { bubbles: true }));
      field.dispatchEvent(new Event('change', { bubbles: true }));
      addMessage('assistant', 'This barcode already belongs to Product Master SKU ' + String(item.sku || '') + '. Do not create a duplicate product.');
    }
    root.querySelector('#slAgentItemTitle').textContent = (item.product_name || 'Product') + ' · ' + (item.sku || '');
    const detail = [item.brand, item.color, item.size, item.product_type].filter(Boolean).join(' · ');
    root.querySelector('#slAgentItemDetail').textContent = detail || 'Product Master item';
    root.querySelector('#slAgentItemIdentifiers').textContent = [
      item.barcode ? 'Barcode: ' + item.barcode : '',
      item.gtin ? 'Verified GTIN: ' + item.gtin : 'No GTIN recorded'
    ].filter(Boolean).join(' · ');

    root.querySelector('#slAgentLabelName').textContent = item.product_name || 'ERP item';
    root.querySelector('#slAgentLabelMeta').textContent = [item.brand, item.color, item.size].filter(Boolean).join(' · ');
    root.querySelector('#slAgentLabelSku').textContent = 'ERP SKU: ' + item.sku;

    const deviceKit = window.StocklandDeviceKit;
    if (!deviceKit || typeof deviceKit.generateBarcode !== 'function' || typeof deviceKit.generateQrSvg !== 'function') {
      scanStatus.textContent = 'Item resolved, but local label libraries are unavailable. Manual item lookup remains available.';
      return;
    }
    try {
      deviceKit.generateBarcode(root.querySelector('#slAgentBarcode'), item.sku);
      appendSvgMarkup(root.querySelector('#slAgentQr'), deviceKit.generateQrSvg('STKSKU:' + item.sku));
      scanStatus.textContent = 'Item resolved. Code 128 and Stockland QR labels are ready to print.';
    } catch (error) {
      scanStatus.textContent = error.message || 'The label could not be generated.';
    }
  }

  function selectResolvedSkuForPicker(picker, item) {
    if (!picker || !item || !item.sku) return;
    const hidden = picker.querySelector('[data-sku-value]');
    const inputField = picker.querySelector('[data-sku-search]');
    const selected = picker.querySelector('[data-sku-selected]');
    const clear = picker.querySelector('[data-sku-clear]');
    if (!hidden || !inputField) return;
    const record = {
      sku: String(item.sku || ''),
      product_name: String(item.product_name || item.sku),
      retail_price: String(item.retail_price || ''),
      unit: String(item.unit || 'PCS'),
      size: String(item.size || ''),
      color: String(item.color || ''),
      product_type: String(item.product_type || 'SIMPLE'),
      brand: String(item.brand || ''),
      barcode: String(item.barcode || ''),
      gtin: String(item.gtin || '')
    };
    hidden.value = record.sku;
    picker.dataset.selectedRecord = JSON.stringify(record);
    inputField.value = record.sku + ' — ' + record.product_name;
    if (selected) {
      selected.hidden = false;
      const skuLabel = selected.querySelector('b');
      if (skuLabel) skuLabel.textContent = record.sku;
    }
    if (clear) clear.hidden = false;
    const results = picker.querySelector('[data-sku-results]');
    if (results) results.hidden = true;
    inputField.setAttribute('aria-expanded', 'false');
    hidden.dispatchEvent(new Event('input', { bubbles: true }));
    hidden.dispatchEvent(new Event('change', { bubbles: true }));
    scanStatus.textContent = 'Exact Product Master SKU ' + record.sku + ' selected in the active ERP field.';
    if (picker.dataset.fieldName === 'cartSku') {
      const addLine = document.getElementById('posCartAddLine');
      if (addLine) {
        addLine.click();
        addMessage('assistant', 'Added ' + record.sku + ' to the POS cart. This scan did not take payment or post the sale.');
      }
    } else {
      addMessage('assistant', 'Selected exact Product Master item ' + record.sku + ' in the active ERP field. Complete the normal ' + String(picker.dataset.fieldName || 'module') + ' workflow.');
    }
  }

  function installSkuPickerControls() {
    document.querySelectorAll('[data-sku-picker]').forEach(function (picker) {
      const control = picker.querySelector('.sl-sku-picker-control');
      if (!control || control.querySelector('[data-sl-agent-sku-scan]')) return;
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'sl-agent-inline-scan';
      button.setAttribute('data-sl-agent-sku-scan', '1');
      button.textContent = 'Scan';
      button.setAttribute('aria-label', 'Scan barcode for ' + String(picker.dataset.fieldName || 'Product Master item'));
      button.addEventListener('click', function () {
        activeSkuPicker = picker;
        activeBarcodeInput = null;
        openPanel();
        startCamera();
      });
      control.appendChild(button);
    });

    document.querySelectorAll('input[name="barcode"]').forEach(function (field) {
      if (field.dataset.slAgentScanBound === '1') return;
      field.dataset.slAgentScanBound = '1';
      const button = document.createElement('button');
      button.type = 'button';
      button.className = 'sl-agent-inline-scan sl-agent-master-scan';
      button.textContent = 'Scan';
      button.setAttribute('aria-label', 'Scan a Product Master barcode');
      button.addEventListener('click', function () {
        activeBarcodeInput = field;
        activeSkuPicker = null;
        openPanel();
        startCamera();
      });
      field.insertAdjacentElement('afterend', button);
    });
  }

  document.addEventListener('keydown', function (event) {
    const field = event.target && event.target.closest ? event.target.closest('[data-sku-search]') : null;
    if (!field) return;
    let state = scannerKeyState.get(field) || { first: 0, last: 0, count: 0 };
    if (event.key && event.key.length === 1 && !event.ctrlKey && !event.altKey && !event.metaKey) {
      const now = performance.now();
      if (!state.last || now - state.last > 140) state = { first: now, last: now, count: 1 };
      else {
        state.last = now;
        state.count += 1;
      }
      scannerKeyState.set(field, state);
      return;
    }
    if (event.key === 'Enter') {
      const now = performance.now();
      const fastScan = state.count >= 5 && now - state.first <= 1200 && now - state.last <= 250;
      scannerKeyState.delete(field);
      if (!fastScan) return;
      const picker = field.closest('[data-sku-picker]');
      const code = String(field.value || '').trim();
      if (!picker || !code) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      activeSkuPicker = picker;
      activeBarcodeInput = null;
      resolveItem(code, 'wedge');
    }
  }, true);

  const skuPickerObserver = new MutationObserver(function () {
    installSkuPickerControls();
  });
  skuPickerObserver.observe(document.body, { childList: true, subtree: true });
  installSkuPickerControls();

  async function stopCamera() {
    if (cameraLoop) cancelAnimationFrame(cameraLoop);
    cameraLoop = 0;
    cameraBusy = false;
    if (cameraStream) {
      cameraStream.getTracks().forEach(track => track.stop());
      cameraStream = null;
    }
    camera.pause();
    camera.srcObject = null;
    camera.hidden = true;
    stopCameraButton.hidden = true;
    startCameraButton.disabled = false;
    scanStatus.textContent = 'Camera stopped. Manual and handheld scanner input remain available.';
  }

  async function scanCameraFrame() {
    if (!cameraStream || cameraBusy || camera.readyState < 2) {
      if (cameraStream) cameraLoop = requestAnimationFrame(scanCameraFrame);
      return;
    }
    cameraBusy = true;
    try {
      let code = '';
      if (cameraDetector) {
        const detections = await cameraDetector.detect(camera);
        if (detections && detections.length) code = detections[0].rawValue || '';
      } else if (window.StocklandDeviceKit && camera.videoWidth && camera.videoHeight) {
        const canvas = root.querySelector('#slAgentCameraCanvas');
        const drawWidth = 480;
        const drawHeight = Math.max(1, Math.round(drawWidth * camera.videoHeight / camera.videoWidth));
        canvas.width = drawWidth;
        canvas.height = Math.min(640, drawHeight);
        const ctx = canvas.getContext('2d', { willReadFrequently: true });
        ctx.drawImage(camera, 0, 0, canvas.width, canvas.height);
        try {
          code = window.StocklandDeviceKit.decodeQrImageData(ctx.getImageData(0, 0, canvas.width, canvas.height)) || '';
        } catch (error) {
          // No QR is present in this frame; continue looking.
        }
      }
      if (code) {
        await stopCamera();
        scanInput.value = code;
        await resolveItem(code, 'camera');
        return;
      }
    } catch (error) {
      scanStatus.textContent = 'Camera scanning paused. Check camera permission or use manual scanner input.';
      await stopCamera();
      return;
    } finally {
      cameraBusy = false;
    }
    if (cameraStream) cameraLoop = requestAnimationFrame(scanCameraFrame);
  }

  async function startCamera() {
    if (!navigator.mediaDevices || typeof navigator.mediaDevices.getUserMedia !== 'function') {
      scanStatus.textContent = 'This browser cannot access a camera. Use a handheld keyboard scanner or enter the code manually.';
      return;
    }
    if (!window.isSecureContext) {
      scanStatus.textContent = 'Camera access requires HTTPS. Use the secure Codespace or ERP address, or enter the code manually.';
      return;
    }
    if (cameraStream) return;
    startCameraButton.disabled = true;
    scanStatus.textContent = 'Requesting camera permission…';
    try {
      cameraStream = await navigator.mediaDevices.getUserMedia({
        audio: false,
        video: { facingMode: { ideal: 'environment' }, width: { ideal: 1280 }, height: { ideal: 720 } }
      });
      camera.srcObject = cameraStream;
      camera.hidden = false;
      await camera.play();

      cameraDetector = null;
      if ('BarcodeDetector' in window && typeof window.BarcodeDetector.getSupportedFormats === 'function') {
        const available = await window.BarcodeDetector.getSupportedFormats();
        const wanted = ['qr_code', 'code_128', 'ean_13', 'ean_8', 'upc_a', 'upc_e'];
        const formats = wanted.filter(item => available.includes(item));
        if (formats.length) cameraDetector = new window.BarcodeDetector({ formats: formats });
      }
      if (cameraDetector) {
        scanStatus.textContent = 'Camera active. Point it at a supported barcode or QR code.';
      } else if (window.StocklandDeviceKit) {
        scanStatus.textContent = 'Camera active. QR scanning fallback is running; use a handheld scanner or manual entry for 1D barcodes.';
      } else {
        scanStatus.textContent = 'Camera decoder unavailable. Use a handheld scanner or manual entry.';
      }
      stopCameraButton.hidden = false;
      cameraLoop = requestAnimationFrame(scanCameraFrame);
    } catch (error) {
      await stopCamera();
      startCameraButton.disabled = false;
      scanStatus.textContent = error.message || 'Camera could not start. Use manual scanner input.';
    }
  }

  launcher.addEventListener('click', openPanel);
  root.querySelector('#slAgentClose').addEventListener('click', closePanel);

  // The plus control is a real disclosure menu. Selecting a tool closes it after its handler starts.
  const toolsMenu = root.querySelector('#slAgentToolsMenu');
  toolsMenu.addEventListener('click', function (event) {
    const action = event.target && event.target.closest ? event.target.closest('button') : null;
    if (action && toolsMenu.contains(action)) window.setTimeout(function () { toolsMenu.open = false; }, 0);
  });

  // Optional ERP utilities live in one on-demand drawer, never in the chat's vertical flow.
  let toolsDrawer = null;
  let openToolsDrawer = function () {};
  let closeToolsDrawer = function () {};
  (function organisePanel() {
    const statusNode = root.querySelector('#slAgentStatus');
    const messagesNode = root.querySelector('#slAgentMessages');
    const formNode = root.querySelector('#slAgentForm');
    if (!statusNode || !messagesNode || !formNode) return;

    toolsDrawer = document.createElement('section');
    toolsDrawer.id = 'slAgentToolsDrawer';
    toolsDrawer.className = 'sl-agent-tools-drawer';
    toolsDrawer.hidden = true;
    toolsDrawer.setAttribute('role', 'region');
    toolsDrawer.setAttribute('aria-label', 'ERP tools and saved information');

    const drawerHeader = document.createElement('div');
    drawerHeader.className = 'sl-agent-tools-drawer-header';
    const drawerTitle = document.createElement('strong');
    drawerTitle.textContent = 'ERP tools';
    const drawerClose = document.createElement('button');
    drawerClose.type = 'button';
    drawerClose.id = 'slAgentToolsClose';
    drawerClose.className = 'sl-agent-tools-drawer-close';
    drawerClose.setAttribute('aria-label', 'Close ERP tools');
    drawerClose.textContent = '×';
    drawerHeader.append(drawerTitle, drawerClose);

    const drawerBody = document.createElement('div');
    drawerBody.className = 'sl-agent-tools-drawer-body';
    toolsDrawer.append(drawerHeader, drawerBody);

    // Move the existing, already-wired controls; IDs, event handlers and REST routes remain unchanged.
    const utilityNodes = root.querySelectorAll(
      '.sl-agent-device-tools, #slAgentProductImport, #slAgentPosUpload, #slAgentDraftList, ' +
      '#slAgentMediaCapture, #slAgentMemoryDetails, #slAgentDocumentsDetails, .sl-agent-notice'
    );
    utilityNodes.forEach(function (node) { drawerBody.appendChild(node); });
    panel.appendChild(toolsDrawer);

    openToolsDrawer = function (focusClose) {
      const toolsMenu = root.querySelector('#slAgentToolsMenu');
      if (toolsMenu) toolsMenu.open = false;
      toolsDrawer.hidden = false;
      root.classList.add('sl-agent-tools-open');
      const launcherButton = root.querySelector('#slAgentOpenTools');
      if (launcherButton) launcherButton.setAttribute('aria-expanded', 'true');
      if (focusClose && drawerClose) drawerClose.focus();
    };
    closeToolsDrawer = function () {
      toolsDrawer.hidden = true;
      root.classList.remove('sl-agent-tools-open');
      const launcherButton = root.querySelector('#slAgentOpenTools');
      if (launcherButton) launcherButton.setAttribute('aria-expanded', 'false');
    };
    drawerClose.addEventListener('click', closeToolsDrawer);
    root.querySelector('#slAgentOpenTools').addEventListener('click', function () {
      openToolsDrawer(true);
    });
  })();

  // A profile dropdown must own the top interaction layer. Keep the assistant session alive,
  // but temporarily make the floating surface non-interactive while the ERP menu is expanded.
  function syncProfileMenuYield() {
    const profileMenu = document.getElementById('slProfileMenu');
    root.classList.toggle('sl-agent-profile-menu-open', !!profileMenu && !profileMenu.hidden);
  }
  const profileMenuObserver = new MutationObserver(syncProfileMenuYield);
  function watchProfileMenu() {
    const profileMenu = document.getElementById('slProfileMenu');
    if (profileMenu) {
      profileMenuObserver.observe(profileMenu, { attributes: true, attributeFilter: ['hidden'] });
      syncProfileMenuYield();
      return true;
    }
    return false;
  }
  if (!watchProfileMenu()) {
    const profileMenuFinder = new MutationObserver(function () {
      if (watchProfileMenu()) profileMenuFinder.disconnect();
    });
    profileMenuFinder.observe(document.body, { childList: true, subtree: true });
  }
  const expandButton = root.querySelector('#slAgentExpand');
  expandButton.addEventListener('click', function () {
    const expanded = panel.classList.toggle('is-expanded');
    expandButton.setAttribute('aria-pressed', expanded ? 'true' : 'false');
    expandButton.setAttribute('aria-label', expanded ? 'Shrink agent window' : 'Expand agent window');
    expandButton.textContent = expanded ? '⤡' : '⤢';
  });
  const setupButton = root.querySelector('#slAgentSetup');
  function openConfigurationRoom() {
    window.dispatchEvent(new CustomEvent('stockland-agent-open-room', { detail: { view: 'configuration' } }));
  }
  function syncSetupButton() { setupButton.hidden = !document.getElementById('slAdminAgentWorkbench'); }
  setupButton.addEventListener('click', openConfigurationRoom);
  syncSetupButton();
  window.addEventListener('load', syncSetupButton);
  window.setTimeout(syncSetupButton, 1500);
  // When the provider is not configured, give the Owner a direct way to fix it instead of a dead end.
  new MutationObserver(function () {
    const last = messages.lastElementChild;
    if (!last || last.querySelector('.sl-agent-fix') || !/not enabled or configured/i.test(last.textContent || '')) return;
    const fix = document.createElement('button');
    fix.type = 'button';
    fix.className = 'sl-agent-fix';
    fix.textContent = document.getElementById('slAdminAgentWorkbench') ? 'Open Agent Configuration Room' : 'Ask the Owner to connect an AI provider';
    fix.addEventListener('click', function () { if (document.getElementById('slAdminAgentWorkbench')) openConfigurationRoom(); });
    last.appendChild(fix);
  }).observe(messages, { childList: true });
  // Compact positioning keeps the ERP user card independently reachable; do not steal its click.
  document.addEventListener('keydown', function (event) {
    if ('Escape' === event.key && !panel.hidden) {
      if (toolsDrawer && !toolsDrawer.hidden) {
        event.preventDefault();
        closeToolsDrawer();
        return;
      }
      const toolsMenu = root.querySelector('#slAgentToolsMenu');
      if (toolsMenu && toolsMenu.open) {
        event.preventDefault();
        toolsMenu.open = false;
        return;
      }
      event.preventDefault();
      closePanel();
    }
  });
  startCameraButton.addEventListener('click', startCamera);
  stopCameraButton.addEventListener('click', stopCamera);
  scanForm.addEventListener('submit', async function (event) {
    event.preventDefault();
    const code = scanInput.value.trim();
    if (code) await resolveItem(code, 'manual');
  });
  root.querySelector('#slAgentAskItem').addEventListener('click', function () {
    if (!currentItem) return;
    const item = currentItem;
    const detail = [item.brand, item.color, item.size].filter(Boolean).join(', ');
    sendChat('Explain this exact Stockland Product Master item and available ERP context: SKU ' + item.sku + ', name ' + item.product_name + ', variant ' + detail + '. Do not guess stock or costs; use authorized tools if needed.', true);
  });
  root.querySelector('#slAgentPrintLabel').addEventListener('click', function () {
    if (!currentItem) return;
    document.body.classList.add('sl-agent-printing');
    window.addEventListener('afterprint', function cleanup() {
      document.body.classList.remove('sl-agent-printing');
      window.removeEventListener('afterprint', cleanup);
    }, { once: true });
    window.print();
    window.setTimeout(function () { document.body.classList.remove('sl-agent-printing'); }, 120000);
  });

  agentSelect.addEventListener('change', function () {
    if (voiceActive) stopLiveVoice();
    conversationId = '';
    messages.replaceChildren();
    status.textContent = 'Switched to ' + (agentSelect.options[agentSelect.selectedIndex]?.textContent || 'the selected specialist') + '. A new specialist-specific conversation will start.';
  });

  root.querySelector('#slAgentNew').addEventListener('click', function () {
    // Return to the composer before starting a clean conversation. The archive
    // remains server-side and can be reopened from History at any time.
    if (toolsDrawer && !toolsDrawer.hidden) closeToolsDrawer();
    draftsPanel.hidden = true;
    conversationId = '';
    historyCursor = 0;
    historyOlderButton.hidden = true;
    messages.replaceChildren();
    status.textContent = 'New conversation.';
    input.focus();
  });

  historyOlderButton.addEventListener('click', async function () {
    if (!conversationId || !historyCursor || historyOlderButton.disabled) return;
    historyOlderButton.disabled = true;
    const oldHeight = messages.scrollHeight;
    const oldTop = messages.scrollTop;
    try {
      const url = withQuery(config.conversation_messages + encodeURIComponent(conversationId) + '/messages', 'before_id=' + encodeURIComponent(historyCursor) + '&per_page=100');
      const response = await fetch(url, { credentials: 'same-origin', headers: { 'X-WP-Nonce': config.nonce } });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.message || 'Older conversation messages could not be loaded.');
      const rows = Array.isArray(payload.messages) ? payload.messages : [];
      rows.slice().reverse().forEach(function (message) {
        const item = document.createElement('div');
        item.className = 'sl-agent-message sl-agent-' + (message.role === 'user' ? 'user' : 'assistant');
        const label = document.createElement('strong');
        label.textContent = message.role === 'user' ? 'You' : 'Agent';
        const body = document.createElement('p');
        body.textContent = String(message.content || '');
        item.append(label, body);
        messages.insertBefore(item, messages.firstChild);
      });
      historyCursor = Number(payload.next_before_id || 0);
      historyOlderButton.hidden = !historyCursor || !rows.length;
      messages.scrollTop = oldTop + (messages.scrollHeight - oldHeight);
      status.textContent = 'Loaded ' + rows.length + ' older messages · conversation archive retained';
    } catch (error) {
      addMessage('assistant', error.message || 'Older messages could not be loaded.');
    } finally {
      historyOlderButton.disabled = false;
    }
  });

  historyButton.addEventListener('click', async function () {
    openToolsDrawer(false);
    draftsPanel.hidden = false;
    draftsPanel.textContent = 'Loading saved conversations…';
    try {
      const response = await fetch(withQuery(config.conversation_list, 'page=1&per_page=50'), {
        credentials: 'same-origin',
        headers: { 'X-WP-Nonce': config.nonce }
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.message || 'Saved conversations are unavailable.');
      draftsPanel.replaceChildren();
      const items = Array.isArray(payload.items) ? payload.items : [];
      if (!items.length) {
        draftsPanel.textContent = 'No saved conversations yet.';
        return;
      }
      items.forEach(function (item) {
        const card = document.createElement('div');
        card.className = 'sl-agent-draft-card sl-agent-history-card';
        const title = document.createElement('strong');
        title.textContent = String(item.title || 'ERP conversation');
        const meta = document.createElement('small');
        meta.textContent = String(item.agent_id || 'general') + ' · ' + String(item.message_count || 0) + ' messages · ' + String(item.updated_at_gmt || '');
        const open = document.createElement('button');
        open.type = 'button';
        open.textContent = 'Open';
        open.addEventListener('click', async function () {
          open.disabled = true;
          try {
            const url = withQuery(config.conversation_messages + encodeURIComponent(item.conversation_id) + '/messages', 'per_page=100');
            const response = await fetch(url, { credentials: 'same-origin', headers: { 'X-WP-Nonce': config.nonce } });
            const payload = await response.json();
            if (!response.ok) throw new Error(payload.message || 'Conversation history could not be loaded.');
            conversationId = String(item.conversation_id);
            messages.replaceChildren();
            (Array.isArray(payload.messages) ? payload.messages : []).forEach(function (message) {
              addMessage(message.role === 'user' ? 'user' : 'assistant', message.content);
            });
            historyCursor = Number(payload.next_before_id || 0);
            historyOlderButton.hidden = !historyCursor;
            status.textContent = 'Opened saved conversation · ' + String(item.message_count || 0) + ' archived messages';
            draftsPanel.hidden = true;
          } catch (error) {
            addMessage('assistant', error.message || 'Conversation history could not be loaded.');
          } finally {
            open.disabled = false;
          }
        });
        const remove = document.createElement('button');
        remove.type = 'button';
        remove.textContent = 'Delete';
        remove.addEventListener('click', async function () {
          if (!window.confirm('Permanently delete this conversation and its messages from your ERP account?')) return;
          remove.disabled = true;
          try {
            const response = await fetch(config.conversations + encodeURIComponent(item.conversation_id), {
              method: 'DELETE',
              credentials: 'same-origin',
              headers: { 'X-WP-Nonce': config.nonce }
            });
            const payload = await response.json();
            if (!response.ok) throw new Error(payload.message || 'Conversation deletion failed.');
            card.remove();
            if (conversationId === item.conversation_id) {
              conversationId = '';
              historyCursor = 0;
              historyOlderButton.hidden = true;
              messages.replaceChildren();
            }
          } catch (error) {
            meta.textContent = error.message || 'Conversation deletion failed.';
            remove.disabled = false;
          }
        });
        card.append(title, meta, open, remove);
        draftsPanel.appendChild(card);
      });
    } catch (error) {
      draftsPanel.textContent = error.message || 'Saved conversations are unavailable.';
    }
  });

  root.querySelector('#slAgentDrafts').addEventListener('click', async function () {
    openToolsDrawer(false);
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

  function renderMemoryItems(items) {
    memoryList.replaceChildren();
    if (!Array.isArray(items) || !items.length) {
      memoryList.textContent = 'No saved notes in this ERP account.';
      return;
    }
    items.forEach(function (item) {
      const card = document.createElement('article');
      card.className = 'sl-agent-memory-item';
      const title = document.createElement('strong');
      title.textContent = String(item.title || 'Saved note');
      const body = document.createElement('p');
      body.textContent = String(item.content || '');
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.textContent = 'Delete note';
      remove.addEventListener('click', async function () {
        remove.disabled = true;
        try {
          const response = await fetch(config.memory + '/' + encodeURIComponent(item.id), {
            method: 'DELETE',
            credentials: 'same-origin',
            headers: { 'X-WP-Nonce': config.nonce }
          });
          const payload = await response.json();
          if (!response.ok) throw new Error(payload.message || 'Could not delete this note.');
          memoryStatus.textContent = 'Saved note deleted.';
          await loadMemory();
        } catch (error) {
          memoryStatus.textContent = error.message || 'Could not delete this note.';
          remove.disabled = false;
        }
      });
      card.append(title, body, remove);
      memoryList.appendChild(card);
    });
  }

  async function loadMemory() {
    if (!config.memory || !memoryDetails) {
      if (memoryDetails) memoryDetails.hidden = true;
      return;
    }
    try {
      const response = await fetch(config.memory, {
        credentials: 'same-origin',
        headers: { 'X-WP-Nonce': config.nonce }
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.message || 'Personal memory is unavailable.');
      memoryEnabled.checked = !!payload.enabled;
      renderMemoryItems(payload.memories);
      memoryStatus.textContent = payload.enabled ? 'Personal memory is enabled for this ERP account.' : 'Personal memory is off. Your notes are not included in assistant context.';
    } catch (error) {
      memoryStatus.textContent = error.message || 'Personal memory is unavailable.';
      memoryEnabled.disabled = true;
      memoryForm.hidden = true;
      memoryClear.hidden = true;
    }
  }

  if (memoryEnabled && config.memory) {
    memoryEnabled.addEventListener('change', async function () {
      memoryEnabled.disabled = true;
      try {
        const response = await fetch(config.memory, {
          method: 'POST',
          credentials: 'same-origin',
          headers: { 'Content-Type': 'application/json', 'X-WP-Nonce': config.nonce },
          body: JSON.stringify({ enabled: memoryEnabled.checked })
        });
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.message || 'Memory setting could not be changed.');
        memoryStatus.textContent = payload.enabled ? 'Personal memory enabled. Only notes you explicitly save will be used.' : 'Personal memory disabled. Saved notes remain in your account but are no longer included in assistant context.';
      } catch (error) {
        memoryEnabled.checked = !memoryEnabled.checked;
        memoryStatus.textContent = error.message || 'Memory setting could not be changed.';
      } finally {
        memoryEnabled.disabled = false;
      }
    });
  }

  if (memoryForm && config.memory) {
    memoryForm.addEventListener('submit', async function (event) {
      event.preventDefault();
      const title = memoryTitle.value.trim();
      const content = memoryContent.value.trim();
      if (!memoryEnabled.checked) {
        memoryStatus.textContent = 'Enable personal memory before saving a note.';
        return;
      }
      if (!title || !content) {
        memoryStatus.textContent = 'Enter both a note title and note text.';
        return;
      }
      const save = root.querySelector('#slAgentMemorySave');
      save.disabled = true;
      memoryStatus.textContent = 'Saving encrypted note…';
      try {
        const response = await fetch(config.memory, {
          method: 'POST',
          credentials: 'same-origin',
          headers: { 'Content-Type': 'application/json', 'X-WP-Nonce': config.nonce },
          body: JSON.stringify({ title: title, content: content })
        });
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.message || 'Note could not be saved.');
        memoryTitle.value = '';
        memoryContent.value = '';
        memoryStatus.textContent = 'Note saved to your private ERP account memory.';
        await loadMemory();
      } catch (error) {
        memoryStatus.textContent = error.message || 'Note could not be saved.';
      } finally {
        save.disabled = false;
      }
    });
  }

  if (memoryClear && config.memory) {
    memoryClear.addEventListener('click', async function () {
      if (!window.confirm('Delete every personal memory note from this ERP account and turn memory off?')) return;
      memoryClear.disabled = true;
      try {
        const response = await fetch(config.memory, {
          method: 'DELETE',
          credentials: 'same-origin',
          headers: { 'X-WP-Nonce': config.nonce }
        });
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.message || 'Personal memory could not be cleared.');
        memoryEnabled.checked = false;
        memoryStatus.textContent = 'All personal notes deleted and memory turned off.';
        renderMemoryItems([]);
      } catch (error) {
        memoryStatus.textContent = error.message || 'Personal memory could not be cleared.';
      } finally {
        memoryClear.disabled = false;
      }
    });
  }


  function renderDocumentList(items) {
    if (!documentList) return;
    documentList.replaceChildren();
    (Array.isArray(items) ? items : []).forEach(function (item) {
      const card = document.createElement('article');
      card.className = 'sl-agent-document-card';
      const name = document.createElement('strong');
      name.textContent = String(item.name || 'Private document');
      const meta = document.createElement('small');
      meta.textContent = String(item.status || 'STORED') + ' · ' + String(item.page_count || 0) + ' pages · ' + String(item.chunk_count || 0) + ' indexed chunks';
      const actions = document.createElement('div');
      actions.className = 'sl-agent-document-actions';
      if (item.download_url) {
        const download = document.createElement('a');
        download.href = String(item.download_url);
        download.textContent = 'Download';
        download.rel = 'nofollow';
        actions.appendChild(download);
      }
      if (item.status !== 'INDEXED' && config.documents) {
        const reindex = document.createElement('button');
        reindex.type = 'button';
        reindex.textContent = 'Retry indexing';
        reindex.addEventListener('click', async function () {
          reindex.disabled = true;
          try {
            const response = await fetch(config.documents + '/' + encodeURIComponent(item.id) + '/reindex', {
              method: 'POST', credentials: 'same-origin', headers: { 'X-WP-Nonce': config.nonce }
            });
            const payload = await response.json();
            if (!response.ok) throw new Error(payload.message || 'Reindex could not be queued.');
            documentStatus.textContent = 'Document indexing was queued again.';
          } catch (error) {
            documentStatus.textContent = error.message || 'Reindex could not be queued.';
            reindex.disabled = false;
          }
        });
        actions.appendChild(reindex);
      }
      if (item.can_share) {
        const shareInput = document.createElement('input');
        shareInput.type = 'number';
        shareInput.min = '1';
        shareInput.step = '1';
        shareInput.placeholder = 'Active ERP user ID';
        shareInput.setAttribute('aria-label', 'Active Stockland ERP user ID to share with');
        const share = document.createElement('button');
        share.type = 'button';
        share.textContent = 'Share';
        share.addEventListener('click', async function () {
          const target = Number(shareInput.value);
          if (!Number.isSafeInteger(target) || target < 1) {
            documentStatus.textContent = 'Enter a valid active Stockland ERP user ID.';
            return;
          }
          share.disabled = true;
          try {
            const response = await fetch(config.documents + '/' + encodeURIComponent(item.id) + '/share', {
              method: 'POST', credentials: 'same-origin',
              headers: { 'Content-Type': 'application/json', 'X-WP-Nonce': config.nonce },
              body: JSON.stringify({ user_id: target })
            });
            const payload = await response.json();
            if (!response.ok) throw new Error(payload.message || 'Document sharing failed.');
            shareInput.value = '';
            documentStatus.textContent = 'Explicit document access granted to the selected active ERP account.';
          } catch (error) {
            documentStatus.textContent = error.message || 'Document sharing failed.';
          } finally {
            share.disabled = false;
          }
        });
        actions.append(shareInput, share);
      }
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.textContent = 'Delete';
      remove.addEventListener('click', async function () {
        if (!window.confirm('Delete this private document and its search index?')) return;
        remove.disabled = true;
        try {
          const response = await fetch(config.documents + '/' + encodeURIComponent(item.id), {
            method: 'DELETE', credentials: 'same-origin', headers: { 'X-WP-Nonce': config.nonce }
          });
          const payload = await response.json();
          if (!response.ok) throw new Error(payload.message || 'Document could not be deleted.');
          documentStatus.textContent = 'Private document deleted.';
          await loadDocuments();
        } catch (error) {
          documentStatus.textContent = error.message || 'Document could not be deleted.';
          remove.disabled = false;
        }
      });
      actions.appendChild(remove);
      card.append(name, meta, actions);
      documentList.appendChild(card);
    });
  }

  async function loadDocuments() {
    if (!config.documents || !documentList) return;
    try {
      const response = await fetch(config.documents, { credentials: 'same-origin', headers: { 'X-WP-Nonce': config.nonce } });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.message || 'Private document library is unavailable.');
      renderDocumentList(payload.documents);
      documentStatus.textContent = 'Private library loaded. INDEXED documents are available for search and grounded Agent answers.';
    } catch (error) {
      documentStatus.textContent = error.message || 'Private document library is unavailable.';
    }
  }

  async function searchDocuments(query) {
    if (!config.document_search || !documentResults) return;
    const term = String(query || '').trim();
    if (term.length < 3) {
      documentResults.textContent = 'Enter at least three characters to search indexed documents.';
      return;
    }
    documentResults.textContent = 'Searching your authorized documents…';
    try {
      const url = withQuery(config.document_search, 'q=' + encodeURIComponent(term) + '&limit=10');
      const response = await fetch(url, { credentials: 'same-origin', headers: { 'X-WP-Nonce': config.nonce } });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.message || 'Document search could not be completed.');
      documentResults.replaceChildren();
      const items = Array.isArray(payload.documents) ? payload.documents : [];
      if (!items.length) {
        documentResults.textContent = 'No matching indexed documents were found in your authorized library.';
        return;
      }
      items.forEach(function (item) {
        const card = document.createElement('article');
        card.className = 'sl-agent-document-result';
        const title = document.createElement('strong');
        title.textContent = String(item.name || 'Document') + ' · page ' + String(item.page || 1);
        const excerpt = document.createElement('p');
        excerpt.textContent = String(item.excerpt || '');
        const cite = document.createElement('small');
        cite.textContent = '[Stockland Document: ' + String(item.name || 'Document') + ', page ' + String(item.page || 1) + ']';
        card.append(title, excerpt, cite);
        documentResults.appendChild(card);
      });
      documentStatus.textContent = 'Results are scoped to documents you own or that Stockland Owner explicitly shared with you.';
    } catch (error) {
      documentResults.textContent = error.message || 'Document search failed.';
    }
  }

  if (documentsForm && config.documents) {
    documentsForm.addEventListener('submit', async function (event) {
      event.preventDefault();
      if (!documentFile.files || !documentFile.files[0]) return;
      documentUpload.disabled = true;
      documentStatus.textContent = 'Encrypting the private file and queuing indexing…';
      try {
        const body = new FormData();
        body.append('document', documentFile.files[0], documentFile.files[0].name);
        const response = await fetch(config.documents, {
          method: 'POST', credentials: 'same-origin', headers: { 'X-WP-Nonce': config.nonce }, body: body
        });
        const payload = await response.json();
        if (!response.ok) throw new Error(payload.message || 'Document upload failed.');
        documentFile.value = '';
        documentStatus.textContent = 'Stored privately. Indexing: ' + String(payload.indexing || 'QUEUED') + (payload.queue_error ? ' · ' + String(payload.queue_error) : '');
        await loadDocuments();
      } catch (error) {
        documentStatus.textContent = error.message || 'Document upload failed.';
      } finally {
        documentUpload.disabled = false;
      }
    });
  }
  if (documentSearchForm) {
    documentSearchForm.addEventListener('submit', function (event) {
      event.preventDefault();
      searchDocuments(documentSearchInput.value);
    });
  }
  if (documentRefresh) documentRefresh.addEventListener('click', loadDocuments);
  if (config.documents) loadDocuments();

  form.addEventListener('submit', async function (event) {
    event.preventDefault();
    const message = input.value.trim();
    if ((!message && !attachments.length) || busy) return;
    input.value = '';
    const sentFiles = attachments.slice();
    const result = await sendChat(message, true, sentFiles);
    if (result) {
      attachments.splice(0, attachments.length);
      renderAttachmentTray();
    }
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
      const response = await fetch(config.daily_sales_preview || config.pos_preview, {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'X-WP-Nonce': config.nonce },
        body: data
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.message || 'Daily POS preview was not created');
      const jobId = payload.job_id || (payload.job && payload.job.id) || null;
      const resultStatus = payload.status || (payload.job && payload.job.status) || 'PREVIEW_CREATED';
      addMessage('assistant', 'Daily POS preview created for the selected branch and business date. Job #' + String(jobId || 'unknown') + ' · status ' + String(resultStatus) + '. The native parser staged/reconciled the uploaded rows. No sales have been released or posted; the assigned Branch Manager must perform the sole final release in the Daily POS screen.');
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

  productForm.addEventListener('submit', async function (event) {
    event.preventDefault();
    if (busy || !config.product_preview) return;
    const fileInput = root.querySelector('#slAgentProductFile');
    if (!fileInput.files || !fileInput.files[0]) return;
    const file = fileInput.files[0];
    if (file.size > 8 * 1024 * 1024) {
      addMessage('assistant', 'The Product Master workbook exceeds the native Stockland 8 MB import limit.');
      return;
    }
    productSend.disabled = true;
    status.textContent = 'Running the native Product Master workbook parser…';
    try {
      const data = new FormData(productForm);
      const response = await fetch(config.product_preview, {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'X-WP-Nonce': config.nonce },
        body: data
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.message || 'Product Master preview failed');
      fileInput.value = '';
      const result = payload.data || payload;
      const summary = result.summary || result.preview || result;
      const count = Number(summary.row_count || summary.total_rows || summary.rows_seen || 0);
      const valid = Number(summary.valid_rows || summary.valid_count || 0);
      const invalid = Number(summary.invalid_rows || summary.error_count || 0);
      addMessage('assistant', 'Product Master preview validated by the native ERP parser. Rows inspected: ' + count + (valid ? ' · valid: ' + valid : '') + (invalid ? ' · exceptions: ' + invalid : '') + '. No Product Master rows were committed. Review the complete preview in the Product Master import screen.');
      status.textContent = 'Product Master preview completed · no commit performed';
    } catch (error) {
      addMessage('assistant', error.message || 'Product Master workbook preview failed. No catalogue changes were made.');
      status.textContent = 'Product Master preview failed';
    } finally {
      productSend.disabled = false;
    }
  });

  loadMemory();

  const now = new Date();
  const localDate = new Date(now.getTime() - now.getTimezoneOffset() * 60000).toISOString().slice(0, 10);
  root.querySelector('#slAgentBusinessDate').value = localDate;

  Promise.all([
    fetch(config.status, { credentials: 'same-origin', headers: { 'X-WP-Nonce': config.nonce } }),
    fetch(config.capabilities, { credentials: 'same-origin', headers: { 'X-WP-Nonce': config.nonce } }),
    fetch(config.agents, { credentials: 'same-origin', headers: { 'X-WP-Nonce': config.nonce } }),
    fetch(config.import_context, { credentials: 'same-origin', headers: { 'X-WP-Nonce': config.nonce } })
  ]).then(async function (responses) {
    if (!responses[0].ok || !responses[1].ok || !responses[2].ok || !responses[3].ok) throw new Error('Agent status, specialist or import context unavailable');
    const state = await responses[0].json();
    const capabilities = await responses[1].json();
    const registry = await responses[2].json();
    const importContext = await responses[3].json();
    agentSelect.replaceChildren();
    (Array.isArray(registry.agents) ? registry.agents : []).forEach(function (agent) {
      const option = document.createElement('option');
      option.value = String(agent.id || '');
      option.textContent = String(agent.name || agent.id || 'ERP specialist');
      agentSelect.appendChild(option);
    });
    if (registry.selected_agent_id) agentSelect.value = registry.selected_agent_id;
    agentSelect.disabled = agentSelect.options.length < 2;
    liveVoiceAvailable = !!state.available && !!state.modalities && !!state.modalities.live_voice;
    voiceStartButton.disabled = !liveVoiceAvailable;
    if (liveCameraButton) liveCameraButton.disabled = !state.available || !state.modalities || !state.modalities.live_camera_frames;
    if (liveCameraButton && liveCameraButton.disabled) liveCameraButton.title = 'Live camera streaming requires a configured Realtime image-capable provider; camera photos remain available.';
    if (photoButton) photoButton.disabled = !state.available || !state.modalities || !state.modalities.image;
    if (audioButton) audioButton.disabled = !state.available || !state.modalities || !state.modalities.recorded_audio;
    if (videoButton) videoButton.disabled = !state.available || !state.modalities || !state.modalities.recorded_video_frames;
    if (attachButton) attachButton.disabled = !state.available;
    if (photoButton && photoButton.disabled) photoButton.title = 'The configured provider does not currently declare image input.';
    if (audioButton && audioButton.disabled) audioButton.title = 'The configured provider does not currently declare recorded-audio transcription.';
    if (videoButton && videoButton.disabled) videoButton.title = 'The configured provider does not currently declare video frame/audio analysis.';
    if (!agentSelect.options.length) {
      status.textContent = 'No specialist is available for your ERP role.';
    } else {
      status.textContent = state.available ? 'Ready' : 'AI provider not configured';
    }
    productPanel.hidden = !config.product_preview || !importContext.can_product_master_preview;
    posPanel.hidden = !config.daily_sales_preview && !config.pos_preview || !importContext.can_daily_pos_preview;
    posBranchSelect.replaceChildren();
    const branchPlaceholder = document.createElement('option');
    branchPlaceholder.value = '';
    branchPlaceholder.textContent = 'Choose authorized branch…';
    posBranchSelect.appendChild(branchPlaceholder);
    (Array.isArray(importContext.locations) ? importContext.locations : []).forEach(function (location) {
      const option = document.createElement('option');
      option.value = String(location.id);
      option.textContent = String(location.name) + (location.code ? ' · ' + String(location.code) : '');
      posBranchSelect.appendChild(option);
    });
    if (importContext.default_location_id) posBranchSelect.value = String(importContext.default_location_id);
    if (!posBranchSelect.options.length || posBranchSelect.options.length === 1) {
      posPanel.hidden = true;
    }
  }).catch(function () {
    status.textContent = 'Agent status unavailable. The regular ERP is unaffected.';
    agentSelect.replaceChildren();
    posPanel.hidden = true;
    productPanel.hidden = true;
  });

  const canvas = document.createElement('canvas');
  canvas.id = 'slAgentCameraCanvas';
  canvas.hidden = true;
  root.querySelector('.sl-agent-device-inner').appendChild(canvas);
  window.addEventListener('pagehide', function () {
    stopCamera();
    releaseCaptureStream();
    if (mediaRecorder && mediaRecorder.state === 'recording') mediaRecorder.stop();
    if (voiceActive) stopLiveVoice();
  });
})();

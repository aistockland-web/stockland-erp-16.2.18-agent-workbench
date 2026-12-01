(function () {
  'use strict';

  const config = window.StocklandAgentConfig;
  if (!config || !config.endpoint || !document.body || document.getElementById('slAgentLauncher')) return;

  const root = document.createElement('div');
  root.id = 'slAgentRoot';
  root.innerHTML = [
    '<button id="slAgentLauncher" class="sl-agent-launcher" type="button" aria-expanded="false" aria-controls="slAgentPanel">Stockland Agent</button>',
    '<section id="slAgentPanel" class="sl-agent-panel" hidden aria-label="Stockland Agent assistant">',
    '<header class="sl-agent-header"><div><strong>Stockland Agent</strong><small>ERP workflow assistant</small></div><div class="sl-agent-actions"><label for="slAgentSelect">Specialist <select id="slAgentSelect" aria-label="Choose Stockland specialist"></select></label><button id="slAgentDrafts" type="button">My drafts</button><button id="slAgentNew" type="button">New chat</button><button id="slAgentClose" type="button" aria-label="Close agent">×</button></div></header>',
    '<div id="slAgentStatus" class="sl-agent-status" role="status">Checking availability…</div>',
    '<details class="sl-agent-device-tools" open>',
    '<summary>Scan item · Create labels</summary>',
    '<div class="sl-agent-device-inner">',
    '<div class="sl-agent-scan-actions"><button id="slAgentCameraStart" type="button">Open camera</button><button id="slAgentCameraStop" type="button" hidden>Stop camera</button></div>',
    '<video id="slAgentCamera" class="sl-agent-camera" muted playsinline hidden></video>',
    '<p id="slAgentScanStatus" class="sl-agent-device-status" role="status">Camera scan is optional. A handheld keyboard scanner or manual code also works.</p>',
    '<form id="slAgentScanForm" class="sl-agent-scan-form"><label for="slAgentScanCode">SKU / barcode / QR code</label><div><input id="slAgentScanCode" name="code" type="text" maxlength="128" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="Scan or enter item code" required><button id="slAgentScanSubmit" type="submit">Resolve</button></div></form>',
    '<div id="slAgentResolvedItem" class="sl-agent-resolved-item" hidden>',
    '<strong id="slAgentItemTitle"></strong><p id="slAgentItemDetail"></p><small id="slAgentItemIdentifiers"></small>',
    '<div class="sl-agent-item-actions"><button id="slAgentAskItem" type="button">Ask Agent about item</button><button id="slAgentPrintLabel" type="button">Print label</button></div>',
    '<div id="slAgentLabelPrintArea" class="sl-agent-label-print-area"><div class="sl-agent-label-copy"><strong id="slAgentLabelName"></strong><small id="slAgentLabelMeta"></small><svg id="slAgentBarcode" role="img" aria-label="Code 128 Stockland SKU barcode"></svg><div id="slAgentQr" class="sl-agent-qr" aria-label="Stockland SKU QR code"></div><small id="slAgentLabelSku"></small></div></div>',
    '</div></div></details>',
    '<div id="slAgentPosUpload" class="sl-agent-pos-upload" hidden><strong>Daily POS preview</strong><p>Upload a branch POS CSV/XLSX (maximum 8 MB). This creates a preview only; Branch Manager release remains in the ERP.</p><form id="slAgentPosForm"><label for="slAgentBusinessDate">Business date</label><input id="slAgentBusinessDate" name="business_date" type="date" required><label for="slAgentPosFile">Daily POS file</label><input id="slAgentPosFile" name="file" type="file" accept=".csv,.xlsx" required><button id="slAgentPosSubmit" type="submit">Upload and preview</button></form></div>',
    '<div id="slAgentDraftList" class="sl-agent-drafts" hidden></div>',
    '<div id="slAgentMessages" class="sl-agent-messages" aria-live="polite"></div>',
    '<div class="sl-agent-composer-tools"><button id="slAgentAttach" type="button">＋ Attach file</button><button id="slAgentPhoto" type="button">▧ Photo / camera</button><button id="slAgentAudio" type="button">♫ Audio</button><button id="slAgentVideo" type="button">▣ Video</button><button id="slAgentVoice" type="button" aria-pressed="false">🎙 Start voice</button></div>',
    '<input id="slAgentAnyFiles" class="sl-agent-hidden-input" type="file" hidden multiple accept=".pdf,.doc,.docx,.xls,.xlsx,.csv,.tsv,.txt,.ppt,.pptx,.jpg,.jpeg,.png,.webp,.mp3,.m4a,.wav,.ogg,.flac,.mp4,.webm,.mov">',
    '<input id="slAgentPhotoFile" class="sl-agent-hidden-input" type="file" hidden accept="image/*" capture="environment">',
    '<input id="slAgentAudioFile" class="sl-agent-hidden-input" type="file" hidden accept="audio/*">',
    '<input id="slAgentVideoFile" class="sl-agent-hidden-input" type="file" hidden accept="video/mp4,video/webm,video/quicktime">',
    '<div id="slAgentAttachmentList" class="sl-agent-attachment-list" aria-live="polite"></div>',
    '<div id="slAgentVoiceStatus" class="sl-agent-voice-status" role="status" hidden></div>',
    '<form id="slAgentForm" class="sl-agent-form"><label class="screen-reader-text" for="slAgentInput">Message Stockland Agent</label><textarea id="slAgentInput" rows="2" maxlength="1600" placeholder="Ask about a Stockland workflow…"></textarea><button id="slAgentSend" type="submit">Send</button></form>',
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
  const agentSelect = root.querySelector('#slAgentSelect');
  const posPanel = root.querySelector('#slAgentPosUpload');
  const posForm = root.querySelector('#slAgentPosForm');
  const posSend = root.querySelector('#slAgentPosSubmit');
  const draftsPanel = root.querySelector('#slAgentDraftList');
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
  let selectedAttachments = [];
  let realtimePeer = null;
  let realtimeChannel = null;
  let realtimeStream = null;
  let realtimeActive = false;
  let realtimeConnecting = false;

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

  async function sendChat(message, showUser, files) {
    const outgoing = Array.isArray(files) ? files : [];
    if (busy || (!String(message || '').trim() && !outgoing.length)) return null;
    busy = true;
    if (showUser) {
      const label = outgoing.length ? String(message || 'Please review the attached files.') + '\\n' + outgoing.map(file => file.name).join(', ') : message;
      addMessage('user', label);
    }
    send.disabled = true;
    status.textContent = outgoing.length ? 'Inspecting secure attachments…' : 'Working…';
    try {
      let options;
      if (outgoing.length) {
        const data = new FormData();
        data.append('message', String(message || ''));
        data.append('conversation_id', conversationId);
        data.append('agent_id', agentSelect.value);
        outgoing.forEach(function (file) { data.append('files[]', file, file.name); });
        options = {
          method: 'POST',
          credentials: 'same-origin',
          headers: { 'X-WP-Nonce': config.nonce },
          body: data
        };
      } else {
        options = {
          method: 'POST',
          credentials: 'same-origin',
          headers: { 'Content-Type': 'application/json', 'X-WP-Nonce': config.nonce },
          body: JSON.stringify({ message: message, conversation_id: conversationId, agent_id: agentSelect.value })
        };
      }
      const response = await fetch(config.endpoint, options);
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.message || 'Agent request failed');
      conversationId = payload.conversation_id || conversationId;
      addMessage('assistant', payload.reply || 'No response.');
      if (Array.isArray(payload.attachment_results) && payload.attachment_results.length) {
        addMessage('assistant', 'Attachment processing: ' + payload.attachment_results.map(item => item.name + ' — ' + item.status).join('; '));
      }
      status.textContent = 'Ready · ' + String(payload.provider || 'configured provider');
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
      const response = await fetch(config.item_resolve + '?code=' + encodeURIComponent(code), {
        credentials: 'same-origin',
        headers: { 'X-WP-Nonce': config.nonce }
      });
      const payload = await response.json();
      if (!response.ok) throw new Error(payload.message || 'Item could not be resolved');
      renderResolvedItem(payload);
      scanStatus.textContent = 'Exact Product Master match found. No stock or product data was changed.';
      return payload;
    } catch (error) {
      scanStatus.textContent = error.message || 'No exact Product Master match was found.';
      if (source === 'camera') addMessage('assistant', scanStatus.textContent);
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
    root.querySelector('#slAgentItemTitle').textContent = (item.product_name || 'Product') + ' · ' + (item.sku || '');
    const detail = [item.brand, item.color, item.size, item.product_type].filter(Boolean).join(' · ');
    root.querySelector('#slAgentItemDetail').textContent = detail || 'Product Master item';
    root.querySelector('#slAgentItemIdentifiers').textContent = [
      item.barcode ? 'Barcode: ' + item.barcode : '',
      item.gtin ? 'Verified GTIN: ' + item.gtin : 'No GTIN recorded'
    ].filter(Boolean).join(' · ');

    root.querySelector('#slAgentLabelName').textContent = item.product_name || 'Stockland item';
    root.querySelector('#slAgentLabelMeta').textContent = [item.brand, item.color, item.size].filter(Boolean).join(' · ');
    root.querySelector('#slAgentLabelSku').textContent = 'Stockland SKU: ' + item.sku;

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
    conversationId = '';
    messages.replaceChildren();
    status.textContent = 'Switched to ' + (agentSelect.options[agentSelect.selectedIndex]?.textContent || 'the selected specialist') + '. A new specialist-specific conversation will start.';
  });

  root.querySelector('#slAgentNew').addEventListener('click', async function () {
    if (conversationId && config.conversations) {
      try {
        await fetch(config.conversations + encodeURIComponent(conversationId) + '?agent_id=' + encodeURIComponent(agentSelect.value), {
          method: 'DELETE',
          credentials: 'same-origin',
          headers: { 'X-WP-Nonce': config.nonce }
        });
      } catch (error) {
        // The local reset remains available if the server is temporarily offline.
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
    if ((!message && !selectedAttachments.length) || busy) return;
    const outgoing = await expandVideoAttachments(selectedAttachments);
    input.value = '';
    selectedAttachments = [];
    renderAttachmentList();
    await sendChat(message, true, outgoing);
  });

  const attachmentList = root.querySelector('#slAgentAttachmentList');
  const anyFiles = root.querySelector('#slAgentAnyFiles');
  const photoFile = root.querySelector('#slAgentPhotoFile');
  const audioFile = root.querySelector('#slAgentAudioFile');
  const videoFile = root.querySelector('#slAgentVideoFile');
  const voiceButton = root.querySelector('#slAgentVoice');
  const voiceStatus = root.querySelector('#slAgentVoiceStatus');

  function renderAttachmentList() {
    attachmentList.replaceChildren();
    selectedAttachments.forEach(function (file, index) {
      const row = document.createElement('span');
      row.className = 'sl-agent-attachment-chip';
      const label = document.createElement('span');
      label.textContent = file.name + ' · ' + Math.ceil(file.size / 1024) + ' KB';
      const remove = document.createElement('button');
      remove.type = 'button';
      remove.textContent = '×';
      remove.setAttribute('aria-label', 'Remove ' + file.name);
      remove.addEventListener('click', function () {
        selectedAttachments.splice(index, 1);
        renderAttachmentList();
      });
      row.append(label, remove);
      attachmentList.appendChild(row);
    });
    attachmentList.hidden = !selectedAttachments.length;
  }

  function addSelectedFiles(files) {
    Array.from(files || []).forEach(function (file) {
      if (selectedAttachments.length >= 5) {
        addMessage('assistant', 'The assistant accepts up to five attachments per request.');
        return;
      }
      if (file.size > 10 * 1024 * 1024) {
        addMessage('assistant', file.name + ' exceeds the 10 MB per-file limit. Use the dedicated ERP importer for larger business files.');
        return;
      }
      selectedAttachments.push(file);
    });
    renderAttachmentList();
  }

  root.querySelector('#slAgentAttach').addEventListener('click', function () { anyFiles.click(); });
  root.querySelector('#slAgentPhoto').addEventListener('click', function () { photoFile.click(); });
  root.querySelector('#slAgentAudio').addEventListener('click', function () { audioFile.click(); });
  root.querySelector('#slAgentVideo').addEventListener('click', function () { videoFile.click(); });
  anyFiles.addEventListener('change', function () { addSelectedFiles(anyFiles.files); anyFiles.value = ''; });
  photoFile.addEventListener('change', function () { addSelectedFiles(photoFile.files); photoFile.value = ''; });
  audioFile.addEventListener('change', function () { addSelectedFiles(audioFile.files); audioFile.value = ''; });
  videoFile.addEventListener('change', function () { addSelectedFiles(videoFile.files); videoFile.value = ''; });

  async function expandVideoAttachments(files) {
    const result = [];
    for (const file of files) {
      result.push(file);
      if (!/^video\\//i.test(file.type) && !/\\.(mp4|webm|mov)$/i.test(file.name)) continue;
      try {
        const frames = await sampleVideoFrames(file, 3);
        frames.forEach(function (frame) { result.push(frame); });
      } catch (error) {
        addMessage('assistant', 'Could not sample video frames from ' + file.name + '. The original video will still be sent for supported audio transcription.');
      }
      if (result.length > 5) {
        return result.slice(0, 5);
      }
    }
    return result.slice(0, 5);
  }

  function sampleVideoFrames(file, count) {
    return new Promise(function (resolve, reject) {
      const url = URL.createObjectURL(file);
      const video = document.createElement('video');
      video.muted = true;
      video.playsInline = true;
      video.preload = 'metadata';
      const frames = [];
      let index = 0;
      video.onerror = function () { URL.revokeObjectURL(url); reject(new Error('Video metadata unavailable')); };
      video.onloadedmetadata = async function () {
        if (!Number.isFinite(video.duration) || video.duration <= 0) {
          URL.revokeObjectURL(url);
          reject(new Error('Invalid video duration'));
          return;
        }
        const canvas = document.createElement('canvas');
        const maxWidth = 1280;
        const ratio = Math.min(1, maxWidth / (video.videoWidth || maxWidth));
        canvas.width = Math.max(1, Math.round(video.videoWidth * ratio));
        canvas.height = Math.max(1, Math.round(video.videoHeight * ratio));
        const positions = Array.from({ length: count }, (_, i) => Math.min(video.duration - 0.05, video.duration * ((i + 1) / (count + 1))));
        async function captureNext() {
          if (index >= positions.length) {
            URL.revokeObjectURL(url);
            resolve(frames);
            return;
          }
          video.currentTime = positions[index];
        }
        video.onseeked = function () {
          const context = canvas.getContext('2d');
          context.drawImage(video, 0, 0, canvas.width, canvas.height);
          canvas.toBlob(function (blob) {
            if (!blob) {
              URL.revokeObjectURL(url);
              reject(new Error('Frame extraction failed'));
              return;
            }
            const stamp = positions[index].toFixed(2).replace('.', '_');
            frames.push(new File([blob], file.name.replace(/\\.[^.]+$/, '') + '-frame-' + stamp + '.jpg', { type: 'image/jpeg' }));
            index += 1;
            captureNext();
          }, 'image/jpeg', 0.78);
        };
        captureNext();
      };
      video.src = url;
    });
  }

  function voiceEvent(event) {
    let message;
    try { message = JSON.parse(event.data); } catch (error) { return; }
    if (message.type === 'response.output_text.delta' || message.type === 'response.audio_transcript.delta' || message.type === 'response.output_audio_transcript.delta') {
      if (!voiceStatus.dataset.responseOpen) {
        voiceStatus.dataset.responseOpen = '1';
        addMessage('assistant', '');
      }
      const last = messages.lastElementChild;
      if (last) {
        const paragraph = last.querySelector('p');
        if (paragraph) paragraph.textContent += String(message.delta || '');
      }
    }
    if (message.type === 'response.output_item.done' && message.item && message.item.type === 'function_call') {
      executeRealtimeTool(message.item);
    }
    if (message.type === 'response.done') {
      delete voiceStatus.dataset.responseOpen;
      status.textContent = 'Voice session active';
    }
    if (message.type === 'error') {
      voiceStatus.textContent = (message.error && message.error.message) || 'Voice session reported an error.';
    }
  }

  async function executeRealtimeTool(item) {
    if (!realtimeChannel || realtimeChannel.readyState !== 'open') return;
    try {
      const args = JSON.parse(item.arguments || '{}');
      const response = await fetch(config.realtime_tool, {
        method: 'POST',
        credentials: 'same-origin',
        headers: { 'Content-Type': 'application/json', 'X-WP-Nonce': config.nonce },
        body: JSON.stringify({ name: item.name, arguments: args })
      });
      const payload = await response.json();
      const output = JSON.stringify(payload.result || payload);
      realtimeChannel.send(JSON.stringify({
        type: 'conversation.item.create',
        item: { type: 'function_call_output', call_id: item.call_id, output: output }
      }));
      realtimeChannel.send(JSON.stringify({ type: 'response.create' }));
    } catch (error) {
      realtimeChannel.send(JSON.stringify({
        type: 'conversation.item.create',
        item: { type: 'function_call_output', call_id: item.call_id, output: JSON.stringify({ ok: false, error: 'tool_validation_failed' }) }
      }));
      realtimeChannel.send(JSON.stringify({ type: 'response.create' }));
    }
  }

  async function stopRealtimeVoice() {
    if (realtimeChannel) {
      try { realtimeChannel.close(); } catch (error) {}
      realtimeChannel = null;
    }
    if (realtimePeer) {
      try { realtimePeer.close(); } catch (error) {}
      realtimePeer = null;
    }
    if (realtimeStream) {
      realtimeStream.getTracks().forEach(track => track.stop());
      realtimeStream = null;
    }
    realtimeActive = false;
    realtimeConnecting = false;
    voiceButton.textContent = '🎙 Start voice';
    voiceButton.setAttribute('aria-pressed', 'false');
    voiceStatus.hidden = true;
    status.textContent = 'Ready';
  }

  async function startRealtimeVoice() {
    if (!config.voice_session || !window.RTCPeerConnection || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      throw new Error('Live voice is not supported by this browser or provider. Text and recorded audio remain available.');
    }
    if (!window.isSecureContext) {
      throw new Error('Microphone voice sessions require HTTPS or localhost.');
    }
    const media = await navigator.mediaDevices.getUserMedia({ audio: true });
    realtimeStream = media;
    const response = await fetch(config.voice_session, {
      method: 'POST',
      credentials: 'same-origin',
      headers: { 'X-WP-Nonce': config.nonce }
    });
    const session = await response.json();
    if (!response.ok) throw new Error(session.message || 'Could not create a secure voice session.');
    if (!session.client_secret || !session.connect_url) throw new Error('Provider returned an invalid short-lived voice session.');
    realtimePeer = new RTCPeerConnection();
    media.getTracks().forEach(track => realtimePeer.addTrack(track, media));
    realtimePeer.ontrack = function (event) {
      let audio = root.querySelector('#slAgentRemoteAudio');
      if (!audio) {
        audio = document.createElement('audio');
        audio.id = 'slAgentRemoteAudio';
        audio.autoplay = true;
        root.appendChild(audio);
      }
      audio.srcObject = event.streams[0];
    };
    realtimeChannel = realtimePeer.createDataChannel('oai-events');
    realtimeChannel.onmessage = voiceEvent;
    const offer = await realtimePeer.createOffer();
    await realtimePeer.setLocalDescription(offer);
    const sdpResponse = await fetch(session.connect_url, {
      method: 'POST',
      headers: { 'Authorization': 'Bearer ' + session.client_secret, 'Content-Type': 'application/sdp' },
      body: offer.sdp
    });
    if (!sdpResponse.ok) throw new Error('Provider rejected the WebRTC voice offer (' + sdpResponse.status + ').');
    const answer = await sdpResponse.text();
    await realtimePeer.setRemoteDescription({ type: 'answer', sdp: answer });
    realtimeActive = true;
    voiceButton.textContent = '■ Stop voice';
    voiceButton.setAttribute('aria-pressed', 'true');
    voiceStatus.hidden = false;
    voiceStatus.textContent = 'Microphone connected. Speak naturally; click Stop voice to end the session.';
    status.textContent = 'Live voice connected · ' + String(session.model || session.provider);
  }

  voiceButton.addEventListener('click', async function () {
    if (realtimeActive || realtimeConnecting) {
      await stopRealtimeVoice();
      return;
    }
    realtimeConnecting = true;
    voiceButton.disabled = true;
    voiceStatus.hidden = false;
    voiceStatus.textContent = 'Requesting microphone and secure provider session…';
    try {
      await startRealtimeVoice();
    } catch (error) {
      await stopRealtimeVoice();
      voiceStatus.hidden = false;
      voiceStatus.textContent = error.message || 'Could not start live voice.';
      addMessage('assistant', voiceStatus.textContent);
    } finally {
      voiceButton.disabled = false;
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
    fetch(config.capabilities, { credentials: 'same-origin', headers: { 'X-WP-Nonce': config.nonce } }),
    fetch(config.agents, { credentials: 'same-origin', headers: { 'X-WP-Nonce': config.nonce } })
  ]).then(async function (responses) {
    if (!responses[0].ok || !responses[1].ok || !responses[2].ok) throw new Error('Agent status or specialist list unavailable');
    const state = await responses[0].json();
    const capabilities = await responses[1].json();
    const registry = await responses[2].json();
    agentSelect.replaceChildren();
    (Array.isArray(registry.agents) ? registry.agents : []).forEach(function (agent) {
      const option = document.createElement('option');
      option.value = String(agent.id || '');
      option.textContent = String(agent.name || agent.id || 'Stockland specialist');
      agentSelect.appendChild(option);
    });
    if (registry.selected_agent_id) agentSelect.value = registry.selected_agent_id;
    agentSelect.disabled = agentSelect.options.length < 2;
    if (!agentSelect.options.length) {
      status.textContent = 'No specialist is available for your Stockland role.';
    } else {
      status.textContent = state.available ? 'Ready' : 'AI provider not configured';
    }
    posPanel.hidden = !Array.isArray(capabilities) || !capabilities.some(function (item) {
      return item.name === 'stockland_pos_preview_daily_sales';
    });
  }).catch(function () {
    status.textContent = 'Agent status unavailable. The regular ERP is unaffected.';
    agentSelect.replaceChildren();
    posPanel.hidden = true;
  });

  const canvas = document.createElement('canvas');
  canvas.id = 'slAgentCameraCanvas';
  canvas.hidden = true;
  root.querySelector('.sl-agent-device-inner').appendChild(canvas);
  window.addEventListener('pagehide', stopCamera);
})();

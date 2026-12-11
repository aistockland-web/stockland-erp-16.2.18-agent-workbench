'use strict';
/*
 * Browser E2E for the floating Stockland assistant in the standalone ERP document.
 * The provider is a loopback Responses API mock; no external AI account is used.
 */
const http = require('http');
const fs = require('fs');
const path = require('path');
const os = require('os');
const { chromium } = require('playwright');

const BASE = process.env.STOCKLAND_QA_HTTP_BASE_URL || 'http://127.0.0.1:8080';
const USER = process.env.STOCKLAND_QA_USER || 'stockland_qa_owner';
const PASS = process.env.STOCKLAND_QA_PASS || 'Stockland-Disposable-QA-Only-16.2.18';
const MOCK_PORT = Number(process.env.STOCKLAND_QA_MOCK_PORT || 11434);
const OUT = process.env.STOCKLAND_QA_EVIDENCE_DIR
  ? path.join(path.resolve(process.env.STOCKLAND_QA_EVIDENCE_DIR), 'agent-assistant')
  : fs.mkdtempSync(path.join(os.tmpdir(), 'stockland-browser-e2e-'));
fs.mkdirSync(OUT, { recursive: true });

const providerRequests = [];
const mock = http.createServer((req, res) => {
  let body = '';
  req.on('data', chunk => {
    body += chunk;
    if (body.length > 20 * 1024 * 1024) req.destroy();
  });
  req.on('end', () => {
    providerRequests.push({ url: req.url, body });
    res.writeHead(200, { 'content-type': 'application/json', 'cache-control': 'no-store' });
    res.end(JSON.stringify({
      id: 'resp_qa_' + providerRequests.length,
      status: 'completed',
      output: [{
        type: 'message',
        role: 'assistant',
        content: [{ type: 'output_text', text: 'QA-MOCK-REPLY #' + providerRequests.length }]
      }]
    }));
  });
});

const results = [];
let activePage = null;
async function step(name, fn) {
  try {
    await fn();
    results.push({ name, ok: true });
    console.log('PASS: ' + name);
    return true;
  } catch (error) {
    const detail = String(error.message || error).split('\n').slice(0, 12).join(' | ');
    results.push({ name, ok: false, err: detail });
    console.log('FAIL: ' + name + ' :: ' + detail);
    if (activePage) {
      await activePage.evaluate(() => {
        const clickVisible = id => { const el = document.getElementById(id); if (el && !el.hidden) el.click(); };
        try { clickVisible('slAgentVoiceStop'); } catch (_) {}
        try { clickVisible('slAgentStopRecording'); } catch (_) {}
        try { clickVisible('slAgentStopMedia'); } catch (_) {}
        try { clickVisible('slAgentToolsClose'); } catch (_) {}
        const menu = document.getElementById('slAgentToolsMenu');
        if (menu) menu.open = false;
      }).catch(() => {});
    }
    return false;
  }
}
const waitForAssistantReply = async (page) => {
  const before = await page.locator('#slAgentMessages .sl-agent-assistant').count();
  await page.waitForFunction(
    count => document.querySelectorAll('#slAgentMessages .sl-agent-assistant').length > count,
    before,
    { timeout: 30000 }
  );
};
const sendMessage = async (page, value) => {
  await page.fill('#slAgentInput', value);
  await page.click('#slAgentSend');
  await waitForAssistantReply(page);
};

const closeToolsDrawerIfOpen = async (page) => {
  const drawer = page.locator('#slAgentToolsDrawer');
  if (await drawer.isVisible()) {
    await page.click('#slAgentToolsClose');
    await page.waitForSelector('#slAgentToolsDrawer', { state: 'hidden', timeout: 5000 });
  }
  const menu = page.locator('#slAgentToolsMenu');
  if (await menu.evaluate(element => element.open)) await page.click('#slAgentToolsToggle');
};
const openToolsMenu = async (page) => {
  await closeToolsDrawerIfOpen(page);
  const menu = page.locator('#slAgentToolsMenu');
  if (!(await menu.evaluate(element => element.open))) await page.click('#slAgentToolsToggle');
  await page.waitForSelector('#slAgentToolsMenu[open] .sl-agent-tools-menu-items', { state: 'visible', timeout: 5000 });
};
const openToolsDrawer = async (page) => {
  await closeToolsDrawerIfOpen(page);
  await openToolsMenu(page);
  await page.click('#slAgentOpenTools');
  await page.waitForSelector('#slAgentToolsDrawer:not([hidden])', { state: 'visible', timeout: 5000 });
};
const waitForMediaTools = async (page) => {
  await page.waitForFunction(() => {
    const drawer = document.querySelector('#slAgentToolsDrawer');
    const media = document.querySelector('#slAgentMediaCapture');
    return !!drawer && !drawer.hidden && !!media && !media.hidden && drawer.contains(media);
  }, null, { timeout: 5000 });
};

(async () => {
  const fixtures = path.join(OUT, 'fixtures');
  fs.mkdirSync(fixtures, { recursive: true, mode: 0o700 });
  const csv = path.join(fixtures, 'qa-products.csv');
  fs.writeFileSync(csv, 'sku,name,price\nQA-1,QA Test Item,10\n', { mode: 0o600 });
  const png = path.join(fixtures, 'qa.png');
  fs.writeFileSync(
    png,
    Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVQIHWP4z8DwHwAFgAI/ScL7WQAAAABJRU5ErkJggg==', 'base64'),
    { mode: 0o600 }
  );

  await new Promise((resolve, reject) => {
    mock.once('error', reject);
    mock.listen(MOCK_PORT, '127.0.0.1', resolve);
  });

  const browser = await chromium.launch({
    args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream']
  });
  try {
    const context = await browser.newContext({
      viewport: { width: 1280, height: 800 },
      permissions: ['microphone', 'camera']
    });
    const page = await context.newPage();
    activePage = page;
    let voiceSessionRequestSeen = false;
    await page.route(/stockland-agent\/v1\/voice\/session/, async route => {
      const request = route.request().postDataJSON();
      if (!request || typeof request.sdp !== 'string' || !request.sdp.startsWith('v=')) {
        return route.fulfill({ status: 400, contentType: 'application/json', body: JSON.stringify({ message: 'QA voice request did not contain browser SDP.' }) });
      }
      try {
        const answerSdp = await page.evaluate(async offerSdp => {
          const remote = new RTCPeerConnection();
          window.__stocklandQaRealtimeMessages = [];
          remote.addEventListener('datachannel', event => {
            window.__stocklandQaRealtimeDataChannel = event.channel;
            event.channel.addEventListener('message', message => {
              try { window.__stocklandQaRealtimeMessages.push(JSON.parse(message.data)); } catch (_) {}
            });
          });
          const audioContext = new AudioContext();
          await audioContext.resume();
          const oscillator = audioContext.createOscillator();
          const gain = audioContext.createGain();
          const output = audioContext.createMediaStreamDestination();
          gain.gain.value = 0;
          oscillator.connect(gain);
          gain.connect(output);
          oscillator.start();
          remote.addTrack(output.stream.getAudioTracks()[0], output.stream);
          await remote.setRemoteDescription({ type: 'offer', sdp: offerSdp });
          const answer = await remote.createAnswer();
          await remote.setLocalDescription(answer);
          if (remote.iceGatheringState !== 'complete') {
            await new Promise(resolve => {
              const timer = setTimeout(resolve, 8000);
              remote.addEventListener('icegatheringstatechange', () => {
                if (remote.iceGatheringState === 'complete') { clearTimeout(timer); resolve(); }
              });
            });
          }
          window.__stocklandQaRealtimePeer = remote;
          window.__stocklandQaRealtimeAudioContext = audioContext;
          window.__stocklandQaRealtimeOscillator = oscillator;
          return remote.localDescription && remote.localDescription.sdp ? remote.localDescription.sdp : '';
        }, request.sdp);
        if (!answerSdp.startsWith('v=')) throw new Error('QA peer did not produce a valid SDP answer.');
        voiceSessionRequestSeen = true;
        return route.fulfill({
          status: 200,
          contentType: 'application/json',
          body: JSON.stringify({ agent_id: request.agent_id, model: 'qa-realtime', answer_sdp: answerSdp })
        });
      } catch (error) {
        return route.fulfill({ status: 502, contentType: 'application/json', body: JSON.stringify({ message: 'QA WebRTC peer could not answer: ' + String(error.message || error) }) });
      }
    });
    const pageErrors = [];
    const chatRequests = [];
    page.on('pageerror', error => pageErrors.push(String(error) + ' @ ' + String(error.stack || '').split('\n').slice(1, 3).join(' ; ')));
    page.on('response', async response => {
      if (/stockland-agent\/v1|stockland\/v16\/(app|items)/.test(response.url()) && !/\/(status|drafts)\b/.test(response.url())) {
        let text = '';
        try { text = (await response.text()).replace(/\s+/g, ' ').slice(0, 220); } catch (_) { text = '(unreadable)'; }
        console.log('  [rest ' + response.status() + '] ' + response.request().method() + ' ' + response.url().replace(/^https?:\/\/[^/]+/, '').slice(0, 90) + ' :: ' + text);
      }
    });
    page.on('request', request => {
      if (request.method() === 'POST' && /stockland-agent\/v1\/chat/.test(request.url())) {
        chatRequests.push(request.postData() || '');
      }
    });
    page.on('dialog', dialog => dialog.accept());

    const loginOk = await step('Owner signs in through the standalone ERP login', async () => {
      await page.goto(BASE + '/?stockland_erp=1', { waitUntil: 'domcontentloaded' });
      await page.locator('.sl-login-form input[name="log"]').waitFor({ state: 'visible', timeout: 15000 });
      if (await page.locator('#slAgentLauncher').count()) throw new Error('assistant launcher must not render before authentication');
      await page.fill('.sl-login-form input[name="log"]', USER);
      await page.fill('.sl-login-form input[name="pwd"]', PASS);
      await Promise.all([
        page.waitForNavigation({ waitUntil: 'domcontentloaded', timeout: 30000 }),
        page.locator('.sl-login-form button[name="stockland_login"]').click()
      ]);
      await page.waitForFunction(
        () => !!(window.StocklandAgentConfig && window.StocklandAgentConfig.endpoint && document.querySelector('#slAgentLauncher')),
        null,
        { timeout: 20000 }
      );
    });
    if (!loginOk) throw new Error('Browser E2E stopped because authentication or standalone assistant mounting failed.');

    await step('Owner Agent Configuration Room opens from the ERP header and exposes five replaceable free-model assignments', async () => {
      const launcher = page.locator('#slOpenAgentConfigurationMain');
      await launcher.waitFor({ state: 'visible', timeout: 15000 });
      await launcher.click();
      await page.waitForFunction(() => {
        const room = document.querySelector('#slAdminAgentWorkbench');
        return !!room && !room.hidden;
      }, null, { timeout: 10000 });
      await page.click('#slAdminAgentWorkbench [data-agent-tab="configuration"]');
      await page.waitForFunction(() => {
        const view = document.querySelector('#slAdminAgentWorkbench [data-agent-view="configuration"]');
        return !!view && !view.hidden;
      }, null, { timeout: 10000 });
      const room = await page.evaluate(() => ({
        providerCard: !!document.querySelector('#slAdminAgentWorkbench #slAgentProviderConfig'),
        modelAssignments: Array.from(document.querySelectorAll('#slAdminAgentWorkbench [data-agent-model]')).map(input => ({ id: input.dataset.agentModel, value: input.value })),
        replaceRegistry: !!document.querySelector('#slAdminAgentWorkbench #slAgentRegistryReplace'),
        importRegistry: !!document.querySelector('#slAdminAgentWorkbench #slAgentRegistryImportButton')
      }));
      const expected = ['product-master','warehouse-inventory','retail-pos','procurement-receiving','management-intelligence'];
      if (!room.providerCard || room.modelAssignments.length !== 5 || expected.some(id => !room.modelAssignments.some(model => model.id === id))) {
        throw new Error('Agent Configuration Room did not expose all five per-agent free-model assignments: ' + JSON.stringify(room));
      }
      if (room.modelAssignments.some(model => model.value !== 'openrouter/free')) {
        throw new Error('The five replaceable agents do not start from the free model router: ' + JSON.stringify(room.modelAssignments));
      }
      if (!room.replaceRegistry || !room.importRegistry) throw new Error('The Codex-replaceable registry import/replace controls are missing.');
      await page.click('#slAdminAgentWorkbench [data-agent-tab="developer"]');
      await page.waitForFunction(() => {
        const view = document.querySelector('#slAdminAgentWorkbench [data-agent-view="developer"]');
        return !!view && !view.hidden;
      }, null, { timeout: 10000 });
      const developerConnection = await page.evaluate(async () => {
        const workbench = document.querySelector('#slAdminAgentWorkbench');
        const view = workbench && workbench.querySelector('[data-agent-view="developer"]');
        const token = document.getElementById('slDevGitHubToken');
        const connect = document.getElementById('slDevConnect');
        const test = document.getElementById('slDevConnectionTest');
        const connectionStatus = document.getElementById('slDevConnectionStatus');
        const submit = document.getElementById('slDevSubmit');
        if (!workbench || !workbench.dataset.connectionUrl || !workbench.dataset.nonce) {
          throw new Error('The ERP did not publish its authenticated Developer Agent connection route.');
        }
        const response = await fetch(workbench.dataset.connectionUrl, {
          method: 'GET',
          credentials: 'same-origin',
          headers: { 'X-WP-Nonce': workbench.dataset.nonce, Accept: 'application/json' }
        });
        const payload = await response.json();
        const forbidden = [
          'github_token', 'api_key', 'callback_secret',
          'github_token_encrypted', 'callback_secret_encrypted'
        ].filter(key => Object.prototype.hasOwnProperty.call(payload, key));
        return {
          viewVisible: !!view && !view.hidden,
          tokenFieldIsPassword: !!token && token.type === 'password',
          tokenFieldEmpty: !!token && token.value === '',
          connectButton: !!connect,
          testButton: !!test,
          taskButton: !!submit,
          statusVisible: !!connectionStatus && connectionStatus.textContent.length > 0,
          routeStatus: response.status,
          hasAvailability: typeof payload.available === 'boolean',
          hasSeparateConnectionStates:
            typeof payload.github_connected === 'boolean' &&
            typeof payload.provider_connected === 'boolean' &&
            typeof payload.provider_key_synced === 'boolean' &&
            typeof payload.callback_secret_synced === 'boolean',
          forbiddenResponseFields: forbidden
        };
      });
      if (
        !developerConnection.viewVisible ||
        !developerConnection.tokenFieldIsPassword ||
        !developerConnection.tokenFieldEmpty ||
        !developerConnection.connectButton ||
        !developerConnection.testButton ||
        !developerConnection.taskButton ||
        !developerConnection.statusVisible ||
        developerConnection.routeStatus !== 200 ||
        !developerConnection.hasAvailability ||
        !developerConnection.hasSeparateConnectionStates ||
        developerConnection.forbiddenResponseFields.length
      ) {
        throw new Error('The in-product Developer Agent connection screen or protected connection-state route is incomplete: ' + JSON.stringify(developerConnection));
      }
      await page.click('#slAdminAgentClose');
      await page.waitForFunction(() => document.querySelector('#slAdminAgentWorkbench')?.hidden === true, null, { timeout: 10000 });
    });

    await step('All four ERP themes recolor full workspace surfaces and persist the selected theme', async () => {
      await page.click('#slProfileBtn');
      await page.waitForSelector('#slProfileMenu #slThemeBtn', { state: 'visible', timeout: 10000 });
      await page.click('#slProfileMenu #slThemeBtn');
      const pickerStarted = page.waitForSelector('#slThemePicker', { state: 'visible', timeout: 10000 });
      await pickerStarted;
      try {
      await page.evaluate(() => {
        const app = document.querySelector('#stockland-app');
        if (!app) throw new Error('Standalone ERP app root is missing.');
        const fixture = document.createElement('div');
        fixture.id = 'stockland-theme-e2e-fixture';
        fixture.innerHTML = '<div class="sl-sidebar"></div><div class="sl-main"></div><div class="sl-card"></div><div class="sl-block-head"></div><table class="sl-table"><tbody><tr><td>odd</td></tr><tr><td id="stockland-theme-even-cell">even</td></tr></tbody></table><div class="sl-field"><input id="stockland-theme-field" value="theme"></div><section id="hrPage"><section class="sl-hrlc-section" id="stockland-theme-hr"></section></section>';
        fixture.style.cssText = 'position:fixed;left:-10000px;top:0;width:600px;height:auto;pointer-events:none;z-index:-1';
        // Base controls fade backgrounds over 150 ms; measure the settled palette, not a mid-transition frame.
        const settle = document.createElement('style');
        settle.textContent = '#stockland-theme-e2e-fixture,#stockland-theme-e2e-fixture *{transition:none!important}';
        fixture.appendChild(settle);
        app.appendChild(fixture);
        const overlay = document.createElement('div');
        overlay.id = 'stockland-theme-dialog-fixture';
        overlay.className = 'sl-overlay';
        overlay.style.cssText = 'position:fixed;left:-10000px;top:0;width:400px;height:400px';
        overlay.innerHTML = '<section class="sl-drawer" id="stockland-theme-drawer"></section>';
        document.body.appendChild(overlay);
        // The picker was already opened through the real profile-menu interaction above.
      });
      await page.waitForSelector('#slThemePicker [data-sl-theme-choice="orange"]', { state: 'visible', timeout: 10000 });
      const expected = {
        sapphire: { canvas: '#edf2fa', sidebar: '#10234a', paper: '#ffffff', panelSoft: '#edf3fd', field: '#ffffff', surfaceSoft: '#edf3fd', panel: '#fbfdff', accent: '#295ff3' },
        orange: { canvas: '#f7efe7', sidebar: '#431407', paper: '#fffdf9', panelSoft: '#f8ebdf', field: '#fffefd', surfaceSoft: '#f8ebdf', panel: '#fffaf5', accent: '#df741b' },
        purple: { canvas: '#f1edf8', sidebar: '#24143c', paper: '#fffefe', panelSoft: '#f2edff', field: '#ffffff', surfaceSoft: '#f2edff', panel: '#fdfaff', accent: '#8053d7' },
        leaf: { canvas: '#edf5ef', sidebar: '#0c2818', paper: '#fcfffd', panelSoft: '#eaf7ef', field: '#ffffff', surfaceSoft: '#eaf7ef', panel: '#f7fcf8', accent: '#25834d' }
      };
      const toRgb = hex => {
        const value = hex.replace('#','');
        return 'rgb(' + [0,2,4].map(i => parseInt(value.slice(i,i+2),16)).join(', ') + ')';
      };
      for (const palette of ['sapphire','orange','purple','leaf']) {
        await page.click('#slThemePicker [data-sl-theme-choice="' + palette + '"]');
        const measured = await page.evaluate(() => {
          const q = selector => getComputedStyle(document.querySelector(selector));
          const root = getComputedStyle(document.documentElement);
          const css = name => root.getPropertyValue(name).trim();
          return {
            themeStylesheetLoaded: Array.from(document.styleSheets).some(sheet => sheet.href && sheet.href.includes('stockland-theme-overrides.css')),
            theme: document.documentElement.getAttribute('data-sl-theme'),
            saved: localStorage.getItem('stockland_erp_theme'),
            canvas: q('#stockland-app .sl-main').backgroundColor,
            sidebar: q('#stockland-theme-e2e-fixture .sl-sidebar').backgroundColor,
            paper: q('#stockland-theme-e2e-fixture .sl-card').backgroundColor,
            panelSoft: q('#stockland-theme-e2e-fixture .sl-block-head').backgroundColor,
            surfaceSoft: q('#stockland-theme-even-cell').backgroundColor,
            field: q('#stockland-theme-field').backgroundColor,
            panel: q('#stockland-theme-drawer').backgroundColor,
            hr: q('#stockland-theme-hr').backgroundColor,
            accent: css('--sl-cobalt')
          };
        });
        const target = expected[palette];
        const checks = {
          themeStylesheetLoaded: true,
          theme: palette,
          saved: palette,
          canvas: toRgb(target.canvas),
          sidebar: toRgb(target.sidebar),
          paper: toRgb(target.paper),
          panelSoft: toRgb(target.panelSoft),
          surfaceSoft: toRgb(target.surfaceSoft),
          field: toRgb(target.field),
          panel: toRgb(target.panel),
          hr: toRgb(target.paper),
          accent: target.accent
        };
        for (const [key, value] of Object.entries(checks)) {
          if (measured[key] !== value) throw new Error(palette + ' did not apply ' + key + ' across the ERP workspace. Expected ' + value + ', received ' + measured[key]);
        }
      }
      await page.click('#slThemePicker [data-sl-theme-choice="sapphire"]');
      } finally {
        // A failed palette assertion must not leave the modal covering every later browser check.
        await page.evaluate(() => {
          document.getElementById('slThemePicker')?.remove();
          document.getElementById('stockland-theme-e2e-fixture')?.remove();
          document.getElementById('stockland-theme-dialog-fixture')?.remove();
          document.documentElement.setAttribute('data-sl-theme', 'sapphire');
          document.body.setAttribute('data-sl-theme', 'sapphire');
          try { localStorage.setItem('stockland_erp_theme', 'sapphire'); } catch (_error) {}
          document.querySelectorAll('meta[name="theme-color"]').forEach(meta => meta.setAttribute('content', '#295ff3'));
        });
      }
    });

    await step('Floating launcher opens the injected assistant panel', async () => {
      try {
        await page.click('#slAgentLauncher', { timeout: 8000 });
      } catch (clickError) {
        const diag = await page.evaluate(() => {
          const el = document.querySelector('#slAgentLauncher');
          if (!el) return 'launcher missing';
          const r = el.getBoundingClientRect();
          const cs = getComputedStyle(el);
          const chain = [];
          for (let n = el; n && chain.length < 8; n = n.parentElement) {
            const s = getComputedStyle(n);
            chain.push(n.tagName + '#' + n.id + '.' + String(n.className).slice(0, 30) + ' disp=' + s.display + ' vis=' + s.visibility + ' op=' + s.opacity + ' pos=' + s.position + ' hidden=' + n.hidden);
          }
          const top = document.elementFromPoint(Math.max(0, r.x + r.width / 2), Math.max(0, r.y + r.height / 2));
          const samples = [];
          return new Promise(resolve => {
            let k = 0;
            const tick = () => {
              const q = document.querySelector('#slAgentLauncher').getBoundingClientRect();
              samples.push([Math.round(q.x), Math.round(q.y), Math.round(q.width), Math.round(q.height), innerWidth, document.documentElement.clientWidth, document.documentElement.scrollHeight]);
              if (++k < 12) setTimeout(tick, 120); else resolve('samples=' + JSON.stringify(samples) + ' ' + diagBase);
            };
            const diagBase = JSON.stringify({ rect: [r.x, r.y, r.width, r.height], disp: cs.display, vis: cs.visibility, pos: cs.position, anim: cs.animationName, trans: cs.transitionDuration, top: top && (top.tagName + '#' + top.id + '.' + String(top.className).slice(0, 60) + ' z=' + getComputedStyle(top).zIndex + ' pos=' + getComputedStyle(top).position + ' html=' + top.outerHTML.slice(0, 160)), cssLoaded: !!document.querySelector('#stockland-agent-panel-css'), vp: [innerWidth, innerHeight], chain });
            tick();
          });
        });
        await page.screenshot({ path: path.join(OUT, 'launcher-not-clickable.png') });
        throw new Error('launcher not clickable: ' + diag);
      }
      await page.waitForSelector('#slAgentPanel', { state: 'visible', timeout: 10000 });
      const assets = await page.evaluate(() => ({
        style: !!document.querySelector('#stockland-agent-panel-css'),
        device: Array.from(document.scripts).some(script => /stockland-device-kit\.min\.js/.test(script.src)),
        panel: Array.from(document.scripts).some(script => /agent-panel\.js/.test(script.src))
      }));
      if (!assets.style || !assets.device || !assets.panel) throw new Error('one or more assistant assets are missing from standalone ERP markup');
      await page.screenshot({ path: path.join(OUT, 'panel-open.png') });
    });

    await step('Assistant provider connection and chat response work', async () => {
      await page.waitForFunction(() => document.querySelector('#slAgentSelect')?.options.length >= 5, null, { timeout: 20000 });
      const before = providerRequests.length;
      await sendMessage(page, 'Hello assistant, QA ping');
      if (providerRequests.length <= before) throw new Error('chat did not reach the loopback provider');
      const renderedMessages = await page.locator('#slAgentMessages').innerText();
      if (!renderedMessages.includes('QA-MOCK-REPLY')) throw new Error('mock response was not rendered');
    });

    await step('Owner provider connection test reaches the configured provider', async () => {
      const before = providerRequests.length;
      const result = await page.evaluate(async () => {
        const url = window.StocklandAgentConfig.endpoint.replace('/chat', '/configuration/runtime-provider/test');
        const r = await fetch(url, { method: 'POST', credentials: 'same-origin', headers: { 'X-WP-Nonce': window.StocklandApp.nonce, 'Content-Type': 'application/json' }, body: '{}' });
        return { status: r.status, body: await r.json().catch(() => ({})) };
      });
      if (result.status !== 200 || result.body.passed !== true) throw new Error('connection test failed: ' + result.status + ' ' + JSON.stringify(result.body).slice(0, 200));
      if (providerRequests.length <= before) throw new Error('connection test never reached the provider');
    });

    await step('All five specialist agents can receive a safe read-only activity', async () => {
      const agentIds = await page.locator('#slAgentSelect option').evaluateAll(options => options.map(option => option.value).filter(Boolean));
      const requiredAgents = [
        'product-master',
        'warehouse-inventory',
        'retail-pos',
        'procurement-receiving',
        'management-intelligence'
      ];
      const missingAgents = requiredAgents.filter(agentId => !agentIds.includes(agentId));
      if (missingAgents.length) throw new Error('Owner inbox did not expose all five required specialist agents: ' + missingAgents.join(', '));
      for (const agentId of requiredAgents) {
        await page.selectOption('#slAgentSelect', agentId);
        const before = providerRequests.length;
        await sendMessage(page, 'QA activity check for this specialist. Summarise current ERP workflow guidance without changing data.');
        if (providerRequests.length <= before) throw new Error('specialist did not reach the provider: ' + agentId);
      }
    });

    await step('Document attachments are forwarded through the configured Responses provider', async () => {
      const beforeProvider = providerRequests.length;
      const beforeChat = chatRequests.length;
      await page.setInputFiles('#slAgentFiles', csv);
      await page.waitForFunction(() => document.querySelector('#slAgentAttachmentTray')?.innerText.includes('qa-products.csv'), null, { timeout: 10000 });
      await sendMessage(page, 'Review the attached QA product fixture; do not import or change any records.');
      if (chatRequests.length <= beforeChat) throw new Error('the ERP chat request did not include the document attachment');
      if (!chatRequests[chatRequests.length - 1].includes('qa-products.csv')) throw new Error('the ERP chat request did not include the fixture filename');
      if (providerRequests.length <= beforeProvider) throw new Error('the configured Responses provider did not receive the document turn');
      if (!(await page.locator('#slAgentMessages').innerText()).includes('QA-MOCK-REPLY')) {
        throw new Error('the document response was not rendered in the floating inbox');
      }
      await page.getByRole('button', { name: 'Remove qa-products.csv' }).click().catch(() => {});
    });

    await step('Recorded audio is captured, uploaded, transcribed and sent to the model', async () => {
      const audioButton = page.locator('#slAgentAudio');
      await openToolsMenu(page);
      if (await audioButton.isDisabled()) throw new Error('recorded-audio control is disabled despite the configured transcription provider');
      const beforeProvider = providerRequests.length;
      const beforeChat = chatRequests.length;
      await audioButton.click();
      await waitForMediaTools(page);
      await page.waitForSelector('#slAgentStopRecording', { state: 'visible', timeout: 12000 });
      await page.waitForTimeout(1400);
      await page.click('#slAgentStopRecording');
      await page.waitForFunction(() => /stockland-audio-/.test(document.querySelector('#slAgentAttachmentTray')?.innerText || ''), null, { timeout: 15000 });
      await closeToolsDrawerIfOpen(page);
      await sendMessage(page, 'Transcribe this recorded QA audio and answer with its transcript.');
      if (chatRequests.length <= beforeChat || !/stockland-audio-/.test(chatRequests[chatRequests.length - 1])) {
        throw new Error('recorded audio file was not included in the authenticated ERP chat upload');
      }
      if (providerRequests.length <= beforeProvider) throw new Error('recorded audio did not complete server transcription and reach the Responses provider');
      const latestBody = providerRequests[providerRequests.length - 1].body;
      if (!latestBody.includes('QA_AUDIO_TRANSCRIPT')) throw new Error('the server transcript was not included in the downstream model request');
      if (!(await page.locator('#slAgentMessages').innerText()).includes('QA-MOCK-REPLY')) {
        throw new Error('the recorded-audio reply was not rendered in the floating inbox');
      }
    });

    await step('Image file attachment is accepted and forwarded', async () => {
      const before = providerRequests.length;
      await page.setInputFiles('#slAgentFiles', png);
      await page.waitForFunction(() => /qa\.png/.test(document.querySelector('#slAgentAttachmentTray')?.innerText || ''), null, { timeout: 10000 });
      await sendMessage(page, 'Describe the attached QA image.');
      if (providerRequests.length <= before) throw new Error('image attachment turn did not reach the provider');
    });

    await step('Camera snapshot capture attaches a new image', async () => {
      const photo = page.locator('#slAgentPhoto');
      await openToolsMenu(page);
      if (await photo.isDisabled()) throw new Error('configured QA vision capability did not enable camera photo');
      await photo.click();
      await waitForMediaTools(page);
      await page.waitForSelector('#slAgentTakePhoto', { state: 'visible', timeout: 15000 });
      await page.waitForFunction(() => {
        const video = document.querySelector('#slAgentMediaPreview');
        return !!video && video.readyState >= 2 && video.videoWidth > 0 && video.videoHeight > 0;
      }, null, { timeout: 15000 });
      await page.click('#slAgentTakePhoto');
      await page.waitForFunction(
        () => /stockland-camera-/.test(document.querySelector('#slAgentAttachmentTray')?.innerText || ''),
        null,
        { timeout: 15000 }
      );
      await closeToolsDrawerIfOpen(page);
    });

    await step('Recorded audio and live voice controls reflect configured provider capabilities', async () => {
      const controls = await page.evaluate(() => ({
        audio: document.querySelector('#slAgentAudio')?.disabled,
        liveVoice: document.querySelector('#slAgentVoiceStart')?.disabled
      }));
      if (controls.audio !== false || controls.liveVoice !== false) {
        throw new Error('the configured OpenAI provider did not enable its recorded-audio and live-voice capabilities');
      }
    });

    await step('Live voice completes a browser WebRTC handshake without exposing a provider key', async () => {
      await page.evaluate(() => {
        const devices = navigator.mediaDevices;
        const original = devices.getUserMedia.bind(devices);
        window.__stocklandQaCaptureStreams = [];
        Object.defineProperty(devices, 'getUserMedia', {
          configurable: true,
          writable: true,
          value: async function (constraints) {
            const stream = await original(constraints);
            window.__stocklandQaCaptureStreams.push(stream);
            return stream;
          }
        });
      });
      if (await page.locator('#slAgentVoiceStart').isDisabled()) throw new Error('live voice is disabled in the configured Owner provider settings');
      await page.click('#slAgentVoiceStart');
      await page.waitForFunction(
        () => /Live voice connected/i.test(document.querySelector('#slAgentStatus')?.textContent || ''),
        null,
        { timeout: 25000 }
      );
      if (!voiceSessionRequestSeen) throw new Error('floating inbox did not request an ERP-mediated voice session');
      const audioTracks = await page.evaluate(() => {
        const audio = Array.from(document.querySelectorAll('audio')).find(node => node.autoplay);
        return audio && audio.srcObject ? audio.srcObject.getAudioTracks().length : 0;
      });
      if (audioTracks < 1) throw new Error('the remote WebRTC audio track did not reach the floating inbox');

      const liveCamera = page.locator('#slAgentLiveCamera');
      await openToolsMenu(page);
      if (await liveCamera.isDisabled()) {
        throw new Error('the configured Realtime image-capable model did not enable live camera frame streaming');
      }
      await liveCamera.click();
      await waitForMediaTools(page);
      await page.waitForFunction(() => {
        const video = document.querySelector('#slAgentMediaPreview');
        return !!video && video.readyState >= 2 && video.videoWidth > 0 && video.videoHeight > 0;
      }, null, { timeout: 15000 });
      const jpegFrameCount = () => page.evaluate(() => (window.__stocklandQaRealtimeMessages || []).filter(message => {
        const content = message && message.item && Array.isArray(message.item.content) ? message.item.content : [];
        return content.some(part => part && part.type === 'input_image' && typeof part.image_url === 'string' && part.image_url.startsWith('data:image/jpeg;base64,'));
      }).length);
      await page.waitForFunction(() => {
        const messages = window.__stocklandQaRealtimeMessages || [];
        const frames = messages.flatMap(message => {
          const content = message && message.item && Array.isArray(message.item.content) ? message.item.content : [];
          return content.filter(part => part && part.type === 'input_image' && typeof part.image_url === 'string' && part.image_url.startsWith('data:image/jpeg;base64,'));
        });
        return frames.length >= 3;
      }, null, { timeout: 25000 });
      const cameraFrames = await jpegFrameCount();
      if (cameraFrames < 3) throw new Error('the live camera did not deliver at least three sequential JPEG frames over the authenticated Realtime data channel');
      await page.click('#slAgentStopMedia');
      await page.waitForFunction(() => document.querySelector('#slAgentMediaCapture')?.hidden === true, null, { timeout: 10000 });
      const stoppedFrameCount = await jpegFrameCount();
      await page.waitForTimeout(1500);
      const finalFrameCount = await jpegFrameCount();
      if (finalFrameCount !== stoppedFrameCount) {
        throw new Error('live camera continued transmitting after the Owner stopped the camera: ' + stoppedFrameCount + ' → ' + finalFrameCount);
      }
      await page.click('#slAgentVoiceStop');
      await page.waitForFunction(() => document.querySelector('#slAgentVoiceStop')?.hidden === true, null, { timeout: 10000 });
      await page.evaluate(() => {
        if (window.__stocklandQaRealtimeOscillator) window.__stocklandQaRealtimeOscillator.stop();
        if (window.__stocklandQaRealtimePeer) window.__stocklandQaRealtimePeer.close();
        if (window.__stocklandQaRealtimeAudioContext) window.__stocklandQaRealtimeAudioContext.close();
      });
      await closeToolsDrawerIfOpen(page);

      // Exercise a second session with both microphone and camera active, then
      // inject a provider error and require every capture track to be released.
      await page.click('#slAgentVoiceStart');
      await page.waitForFunction(
        () => /Live voice connected/i.test(document.querySelector('#slAgentStatus')?.textContent || ''),
        null,
        { timeout: 25000 }
      );
      await openToolsMenu(page);
      await page.locator('#slAgentLiveCamera').click();
      await page.waitForFunction(() => {
        const video = document.querySelector('#slAgentMediaPreview');
        return !!video && video.readyState >= 2 && video.videoWidth > 0 && video.videoHeight > 0;
      }, null, { timeout: 15000 });
      await page.waitForFunction(() => {
        const streams = window.__stocklandQaCaptureStreams || [];
        const tracks = streams.flatMap(stream => stream.getTracks());
        return tracks.some(track => track.kind === 'audio' && track.readyState === 'live') &&
          tracks.some(track => track.kind === 'video' && track.readyState === 'live');
      }, null, { timeout: 10000 });
      await page.waitForFunction(
        () => window.__stocklandQaRealtimeDataChannel && window.__stocklandQaRealtimeDataChannel.readyState === 'open',
        null,
        { timeout: 15000 }
      );
      await page.evaluate(() => {
        window.__stocklandQaRealtimeDataChannel.send(JSON.stringify({
          type: 'error',
          error: { message: 'QA forced Realtime provider error.' }
        }));
      });
      await page.waitForFunction(() => {
        const streams = window.__stocklandQaCaptureStreams || [];
        const tracks = streams.flatMap(stream => stream.getTracks());
        const hadAudio = tracks.some(track => track.kind === 'audio');
        const hadVideo = tracks.some(track => track.kind === 'video');
        return hadAudio && hadVideo &&
          tracks.every(track => track.readyState === 'ended') &&
          document.querySelector('#slAgentVoiceStop')?.hidden === true &&
          document.querySelector('#slAgentVoiceStart')?.hidden === false &&
          document.querySelector('#slAgentMediaCapture')?.hidden === true &&
          /Voice error/.test(document.querySelector('#slAgentStatus')?.textContent || '');
      }, null, { timeout: 15000 });
    });

    await step('Product Master import preview is collapsible and does not cover barcode lookup', async () => {
      await openToolsDrawer(page);
      await page.evaluate(() => { const tools = document.querySelector('.sl-agent-device-tools'); if (tools) tools.open = true; });
      const importPanel = page.locator('#slAgentProductImport');
      if (await importPanel.isVisible()) {
        const summary = importPanel.locator('summary');
        await summary.click();
        if (!await importPanel.evaluate(element => element.open)) throw new Error('Product Master preview did not expand');
        await summary.click();
        if (await importPanel.evaluate(element => element.open)) throw new Error('Product Master preview did not collapse');
        const hitTest = await page.evaluate(() => {
          const scan = document.querySelector('#slAgentScanSubmit');
          const summary = document.querySelector('#slAgentProductImport > summary');
          if (!scan || !summary) return { overlap: true, target: '' };
          const a = scan.getBoundingClientRect();
          const b = summary.getBoundingClientRect();
          const overlap = a.left < b.right && a.right > b.left && a.top < b.bottom && a.bottom > b.top;
          const target = document.elementFromPoint(a.left + a.width / 2, a.top + a.height / 2);
          return { overlap, targetInsideResolve: !!target && (target === scan || scan.contains(target)), target: target ? (target.id || target.tagName.toLowerCase()) : 'none' };
        });
        if (hitTest.overlap || !hitTest.targetInsideResolve) {
          throw new Error('Collapsed Product Master preview overlaps or intercepts barcode Resolve: ' + JSON.stringify(hitTest));
        }
      }
    });

    await step('Barcode / SKU lookup returns an ERP result without a client error', async () => {
      await openToolsDrawer(page);
      await page.evaluate(() => { const tools = document.querySelector('.sl-agent-device-tools'); if (tools) tools.open = true; });
      await page.fill('#slAgentScanCode', 'QA-NO-SUCH-SKU');
      await page.click('#slAgentScanSubmit');
      await page.waitForFunction(
        () => {
          const status = document.querySelector('#slAgentScanStatus');
          return status && status.textContent.trim().length > 0;
        },
        null,
        { timeout: 15000 }
      );
    });

    await step('Personal memory can be enabled, saved and listed', async () => {
      await openToolsDrawer(page);
      await page.evaluate(() => { const details = document.querySelector('#slAgentMemoryDetails'); if (details) details.open = true; });
      const toggle = page.locator('#slAgentMemoryEnabled');
      if (!(await toggle.isChecked())) {
        await toggle.check();
        await page.waitForFunction(() => /enabled/i.test(document.querySelector('#slAgentMemoryStatus')?.textContent || ''), null, { timeout: 15000 });
      }
      await page.fill('#slAgentMemoryTitle', 'QA memory');
      await page.fill('#slAgentMemoryContent', 'This note belongs only to the disposable QA owner account.');
      await page.click('#slAgentMemorySave');
      await page.waitForFunction(
        () => document.querySelector('#slAgentMemoryList')?.innerText.includes('QA memory'),
        null,
        { timeout: 15000 }
      );
    });

    await step('Private document library accepts and lists a file', async () => {
      await openToolsDrawer(page);
      await page.evaluate(() => { const details = document.querySelector('#slAgentDocumentsDetails'); if (details) details.open = true; });
      await page.setInputFiles('#slAgentDocumentFile', csv);
      await page.click('#slAgentDocumentUpload');
      await page.waitForFunction(
        () => /qa-products/i.test(document.querySelector('#slAgentDocumentList')?.innerText || ''),
        null,
        { timeout: 25000 }
      );
    });

    await step('Saved conversations can be opened and restored', async () => {
      await page.click('#slAgentHistory');
      await page.waitForSelector('#slAgentDraftList .sl-agent-history-card', { state: 'visible', timeout: 15000 });
      const first = page.locator('#slAgentDraftList .sl-agent-history-card').first();
      if (!(await first.count())) throw new Error('conversation history returned no saved items');
      await first.getByRole('button', { name: 'Open' }).click();
      await page.waitForFunction(
        () => /QA-MOCK-REPLY/.test(document.querySelector('#slAgentMessages')?.innerText || ''),
        null,
        { timeout: 15000 }
      );
    });

    await step('New conversation starts without deleting archived history', async () => {
      await page.click('#slAgentNew');
      const messages = await page.locator('#slAgentMessages .sl-agent-message').count();
      if (messages !== 0) throw new Error('new conversation did not clear the active view');
      await page.waitForFunction(
        () => {
          const drawer = document.querySelector('#slAgentToolsDrawer');
          const drafts = document.querySelector('#slAgentDraftList');
          return !!drawer && drawer.hidden && !!drafts && drafts.hidden;
        },
        null,
        { timeout: 5000 }
      );
      await page.click('#slAgentHistory');
      await page.waitForFunction(
        () => {
          const drawer = document.querySelector('#slAgentToolsDrawer');
          const drafts = document.querySelector('#slAgentDraftList');
          const card = drafts && drafts.querySelector('.sl-agent-history-card');
          if (!drawer || drawer.hidden || !drafts || drafts.hidden || !card) return false;
          const rect = card.getBoundingClientRect();
          const style = window.getComputedStyle(card);
          return rect.width > 0 && rect.height > 0 && style.display !== 'none' && style.visibility === 'visible';
        },
        null,
        { timeout: 15000 }
      );
    });

    await step('Floating inbox fits a narrow phone viewport with every control reachable', async () => {
      // Start from a clean panel; prior document/memory checks intentionally used the tools drawer.
      await closeToolsDrawerIfOpen(page);
      // The optional barcode/device tray must not consume the chat viewport by default.
      await page.evaluate(() => {
        const tools = document.querySelector('.sl-agent-device-tools');
        if (tools) tools.open = false;
      });
      await page.setViewportSize({ width: 390, height: 780 });
      const box = await page.locator('#slAgentPanel').boundingBox();
      if (!box || box.width > 392 || box.x < -1 || box.x + box.width > 391 || box.y < 0 || box.y + box.height > 781) {
        throw new Error('panel is outside the 390x780 viewport: ' + JSON.stringify(box));
      }
      const reach = await page.evaluate(() => {
        const ids = ['slAgentClose', 'slAgentExpand', 'slAgentSelect', 'slAgentHistory', 'slAgentNew', 'slAgentToolsToggle', 'slAgentVoiceStart', 'slAgentInput', 'slAgentSend'];
        const bad = [];
        for (const id of ids) {
          const el = document.getElementById(id);
          if (!el) { bad.push(id + ':missing'); continue; }
          const r = el.getBoundingClientRect();
          if (r.width < 8 || r.height < 8 || r.top < 0 || r.bottom > innerHeight + 1) { bad.push(id + ':' + JSON.stringify([r.top, r.bottom, r.width, r.height])); continue; }
          const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
          if (!hit || !(hit === el || el.contains(hit) || (el.closest('label') && el.closest('label').contains(hit)))) bad.push(id + ':covered-by-' + (hit ? (hit.id || hit.tagName) : 'none'));
        }
        return bad;
      });
      if (reach.length) throw new Error('controls unreachable on a phone: ' + reach.join(', '));
      await page.click('#slAgentToolsToggle');
      await page.waitForSelector('#slAgentToolsMenu[open] #slAgentAttach', { state: 'visible', timeout: 5000 });
      const menuOptions = await page.locator('#slAgentToolsMenu[open] .sl-agent-tools-menu-items button').count();
      if (menuOptions !== 7) throw new Error('plus menu must expose five media actions, the device check and the ERP tools drawer; found ' + menuOptions);
      if (!(await page.locator('#slAgentDeviceCheck').count())) throw new Error('plus menu is missing Check this device');
      await page.click('#slAgentOpenTools');
      await page.waitForSelector('#slAgentToolsDrawer:not([hidden])', { state: 'visible', timeout: 5000 });
      await page.click('#slAgentToolsClose');
      await page.waitForSelector('#slAgentToolsDrawer', { state: 'hidden', timeout: 5000 });
      await page.click('#slAgentExpand');
      const expanded = await page.locator('#slAgentPanel').boundingBox();
      if (!expanded || expanded.width < 389 || expanded.height < 770) throw new Error('expand did not fill the phone screen: ' + JSON.stringify(expanded));
      await page.click('#slAgentExpand');
      await page.screenshot({ path: path.join(OUT, 'panel-phone.png') });
    });

    await step('Closing and reopening the assistant resets tool menu state; Escape closes the menu first', async () => {
      await page.setViewportSize({ width: 390, height: 780 });
      await page.click('#slAgentLauncher');
      await page.waitForSelector('#slAgentPanel:visible', { timeout: 5000 });

      await page.click('#slAgentToolsToggle');
      await page.waitForSelector('#slAgentToolsMenu[open]', { timeout: 5000 });
      await page.click('#slAgentClose');
      await page.click('#slAgentLauncher');
      let state = await page.evaluate(() => ({
        menuOpen: !!document.getElementById('slAgentToolsMenu')?.open,
        drawerVisible: !document.getElementById('slAgentToolsDrawer')?.hidden,
        drawerExpanded: document.getElementById('slAgentOpenTools')?.getAttribute('aria-expanded')
      }));
      if (state.menuOpen || state.drawerVisible || state.drawerExpanded === 'true') {
        throw new Error('reopening the assistant inherited stale plus-menu or tools-drawer state: ' + JSON.stringify(state));
      }

      await page.click('#slAgentToolsToggle');
      await page.keyboard.press('Escape');
      state = await page.evaluate(() => ({
        panelVisible: !document.getElementById('slAgentPanel').hidden,
        menuOpen: !!document.getElementById('slAgentToolsMenu')?.open
      }));
      if (!state.panelVisible || state.menuOpen) {
        throw new Error('Escape should close the plus menu before closing the assistant: ' + JSON.stringify(state));
      }

      await page.click('#slAgentToolsToggle');
      await page.click('#slAgentOpenTools');
      await page.waitForSelector('#slAgentToolsDrawer:not([hidden])', { timeout: 5000 });
      await page.click('#slAgentClose');
      await page.click('#slAgentLauncher');
      state = await page.evaluate(() => ({
        drawerVisible: !document.getElementById('slAgentToolsDrawer')?.hidden,
        drawerExpanded: document.getElementById('slAgentOpenTools')?.getAttribute('aria-expanded')
      }));
      if (state.drawerVisible || state.drawerExpanded === 'true') {
        throw new Error('reopening the assistant inherited a stale ERP tools drawer state: ' + JSON.stringify(state));
      }
      await page.click('#slAgentClose');
    });

    await step('Owner opens the Agent Configuration Room from the ERP sidebar and from the panel gear', async () => {
      // Reset the preceding mobile expand test before testing independent launch paths.
      if (await page.locator('#slAgentPanel').isVisible()) {
        await page.click('#slAgentClose');
        await page.waitForSelector('#slAgentPanel', { state: 'hidden', timeout: 5000 });
      }
      await page.setViewportSize({ width: 1280, height: 900 });
      await page.waitForSelector('#sl-nav [data-agent-room="configuration"]', { timeout: 15000 });
      await page.click('#sl-nav [data-agent-room="configuration"]');
      await page.waitForSelector('#slAdminAgentWorkbench:not([hidden]) [data-agent-view="configuration"]:not([hidden])', { timeout: 10000 });
      await page.waitForSelector('#slAgentProviderRoutesJson', { state: 'visible', timeout: 10000 });
      const routeIds = ['product-master', 'warehouse-inventory', 'retail-pos', 'procurement-receiving', 'management-intelligence'];
      const routeCopyFixture = { schema_version: '1.0.0', data_handling_acknowledged: true, routes: {} };
      for (const routeId of routeIds) routeCopyFixture.routes[routeId] = { enabled: false, api_key: 'synthetic-copy-test-' + routeId };
      await page.locator('#slAgentProviderRoutesJson').fill(JSON.stringify(routeCopyFixture));
      await page.evaluate(() => {
        window.__stocklandCopiedRoutesJson = '';
        Object.defineProperty(window, 'isSecureContext', { configurable: true, value: true });
        Object.defineProperty(navigator, 'clipboard', {
          configurable: true,
          value: { writeText: async value => { window.__stocklandCopiedRoutesJson = String(value); } }
        });
      });
      await page.click('#slAgentProviderRoutesCopy');
      await page.waitForFunction(() => !!window.__stocklandCopiedRoutesJson, null, { timeout: 5000 });
      const copiedRoutes = await page.evaluate(() => ({
        payload: JSON.parse(window.__stocklandCopiedRoutesJson),
        editor: document.getElementById('slAgentProviderRoutesJson')?.value || ''
      }));
      if (copiedRoutes.payload.data_handling_acknowledged !== false) {
        throw new Error('provider-route JSON export retained external-data approval from the source installation');
      }
      for (const routeId of routeIds) {
        if (copiedRoutes.payload.routes?.[routeId]?.api_key !== '') {
          throw new Error('provider-route JSON export leaked an API-key field for ' + routeId);
        }
        if (!copiedRoutes.editor.includes('synthetic-copy-test-' + routeId)) {
          throw new Error('copy export altered the original in-editor route values for ' + routeId);
        }
      }
      const hiddenLauncher = await page.evaluate(() => getComputedStyle(document.getElementById('slAgentLauncher')).display);
      if (hiddenLauncher !== 'none') throw new Error('floating launcher still covers the open Configuration Room');
      await page.click('#slAdminAgentClose');
      await page.click('#slAgentLauncher');
      await page.waitForSelector('#slAgentSetup:not([hidden])', { timeout: 10000 });
      await page.click('#slAgentSetup');
      await page.waitForSelector('#slAdminAgentWorkbench:not([hidden]) [data-agent-view="configuration"]:not([hidden])', { timeout: 10000 });
      await page.click('#slAdminAgentClose');
      await page.click('#slAgentClose');
      await page.waitForSelector('#slAgentPanel', { state: 'hidden', timeout: 5000 });
    });

    await step('User card menu opens on a phone and every item responds', async () => {
      await page.setViewportSize({ width: 390, height: 780 });
      await page.click('#slAgentLauncher');
      await page.waitForSelector('#slAgentPanel:visible', { timeout: 5000 });
      const clearance = await page.evaluate(() => {
        const profile = document.getElementById('slProfileBtn');
        const panel = document.getElementById('slAgentPanel');
        return { profileBottom: profile ? profile.getBoundingClientRect().bottom : -1, panelTop: panel ? panel.getBoundingClientRect().top : -1 };
      });
      if (clearance.profileBottom < 0 || clearance.panelTop < clearance.profileBottom + 4) {
        throw new Error('the open assistant overlaps the ERP user card: ' + JSON.stringify(clearance));
      }
      await page.click('#slProfileBtn');
      await page.waitForSelector('#slProfileMenu:not([hidden])', { timeout: 5000 });
      const menuWithAssistantOpen = await page.evaluate(() => ({
        menuVisible: !document.getElementById('slProfileMenu').hidden,
        assistantVisible: !document.getElementById('slAgentPanel').hidden,
        assistantYielded: getComputedStyle(document.getElementById('slAgentPanel')).visibility === 'hidden'
      }));
      if (!menuWithAssistantOpen.menuVisible || !menuWithAssistantOpen.assistantVisible || !menuWithAssistantOpen.assistantYielded) {
        throw new Error('the profile menu must temporarily own the interaction layer while preserving the assistant session');
      }
      await page.click('#slProfileBtn');
      await page.waitForFunction(() => document.getElementById('slProfileMenu')?.hidden === true, null, { timeout: 5000 });
      const views = await page.evaluate(() => { const m = document.getElementById('slProfileMenu'); return m ? Array.from(m.querySelectorAll('[data-profile-view]')).map(b => b.getAttribute('data-profile-view')) : null; });
      if (!views) throw new Error('profile menu is missing');
      for (const view of views) {
        await page.click('#slProfileBtn');
        await page.waitForSelector('#slProfileMenu:not([hidden])', { timeout: 5000 });
        const inside = await page.evaluate(() => { const r = document.getElementById('slProfileMenu').getBoundingClientRect(); return r.left >= -1 && r.right <= innerWidth + 1 && r.top >= 0; });
        if (!inside) throw new Error('profile menu is clipped outside the phone viewport');
        await page.click('#slProfileMenu [data-profile-view="' + view + '"]');
        await page.waitForSelector('#slProfileMenu', { state: 'hidden', timeout: 5000 });
        const filled = await page.evaluate(() => (document.getElementById('sl-content') || document.body).innerText.trim().length > 20);
        if (!filled) throw new Error('profile menu item "' + view + '" left the screen empty');
      }
      await page.click('#slAgentClose');
      await page.waitForSelector('#slAgentPanel', { state: 'hidden', timeout: 5000 });
    });

    await step('No uncaught browser JavaScript errors', async () => {
      if (pageErrors.length) throw new Error(pageErrors.slice(0, 5).join(' | '));
    });

    const failed = results.filter(result => !result.ok);
    fs.writeFileSync(path.join(OUT, 'results.json'), JSON.stringify(results, null, 2), { mode: 0o600 });
    console.log('\n' + (results.length - failed.length) + '/' + results.length + ' browser checks passed');
    if (failed.length) process.exitCode = 1;
  } finally {
    await browser.close();
    mock.close();
  }
})().catch(error => {
  try { fs.writeFileSync(path.join(OUT, 'fatal-error.txt'), String(error && (error.stack || error) || 'Unknown browser E2E failure') + '\n', { mode: 0o600 }); } catch (_) { /* preserve the original test failure */ }
  console.error(error);
  process.exitCode = 2;
});

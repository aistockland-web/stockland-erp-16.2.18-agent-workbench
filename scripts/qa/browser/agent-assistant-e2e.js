'use strict';
/*
 * Browser E2E for the floating Stockland assistant on a disposable WordPress site.
 * A loopback mock "Responses API" stands in for the AI provider, so no external service is used.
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
const OUT = process.env.STOCKLAND_QA_BROWSER_OUT || fs.mkdtempSync(path.join(os.tmpdir(), 'stockland-browser-e2e-'));
fs.mkdirSync(OUT, { recursive: true, mode: 0o700 });

const requests = [];
const mock = http.createServer((req, res) => {
  let body = '';
  req.on('data', (c) => (body += c));
  req.on('end', () => {
    requests.push({ url: req.url, body });
    res.setHeader('content-type', 'application/json');
    res.end(JSON.stringify({
      id: 'resp_qa', status: 'completed',
      output: [{ type: 'message', role: 'assistant', content: [{ type: 'output_text', text: 'QA-MOCK-REPLY #' + requests.length }] }],
      output_text: 'QA-MOCK-REPLY #' + requests.length,
    }));
  });
});

const results = [];
async function step(name, fn) {
  try { await fn(); results.push({ name, ok: true }); console.log('PASS: ' + name); }
  catch (e) { results.push({ name, ok: false, err: String(e.message || e).split('\n')[0] }); console.log('FAIL: ' + name + ' :: ' + String(e.message || e).split('\n')[0]); }
}
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

(async () => {
  await new Promise((r) => mock.listen(MOCK_PORT, '127.0.0.1', r));
  const fixtures = path.join(OUT, 'fixtures');
  fs.mkdirSync(fixtures, { recursive: true, mode: 0o700 });
  const csv = path.join(fixtures, 'qa-products.csv');
  fs.writeFileSync(csv, 'sku,name,price\nQA-1,QA Test Item,10\n', { mode: 0o600 });
  const png = path.join(fixtures, 'qa.png');
  fs.writeFileSync(png, Buffer.from('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg==', 'base64'), { mode: 0o600 });

  const browser = await chromium.launch({ args: ['--use-fake-ui-for-media-stream', '--use-fake-device-for-media-stream'] });
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 800 }, permissions: ['microphone', 'camera'] });
  const page = await ctx.newPage();
  const pageErrors = [];
  page.on('pageerror', (e) => pageErrors.push(String(e) + ' @ ' + String(e.stack || '').split('\n').slice(1, 3).join(' ; ')));
  page.on('console', (m) => { if (m.type() === 'error') console.log('  [console.error] ' + m.text().slice(0, 300)); });
  page.on('requestfailed', (r) => console.log('  [requestfailed] ' + r.url().slice(0, 200)));
  page.on('response', (r) => { if (r.status() >= 400) console.log('  [http ' + r.status() + '] ' + r.url().slice(0, 200)); });
  page.on('dialog', (d) => d.accept());

  await step('Owner signs in to the ERP', async () => {
    await page.goto(BASE + '/?stockland_erp=1', { waitUntil: 'domcontentloaded' });
    await page.fill('input[name="log"]', USER);
    await page.fill('input[name="pwd"]', PASS);
    await Promise.all([page.waitForLoadState('domcontentloaded'), page.click('.sl-login-card button[type="submit"], .sl-login-card input[type="submit"]')]);
    try { await page.waitForSelector('#slAgentLauncher', { timeout: 30000 }); }
    catch (e) {
      console.log('  [diag] url=' + page.url());
      console.log('  [diag] body=' + (await page.evaluate(() => document.body.innerText)).replace(/\s+/g, ' ').slice(0, 400));
      console.log('  [diag] errors=' + pageErrors.join(' || ').slice(0, 800));
      await page.screenshot({ path: path.join(OUT, 'signin-failed.png') });
      throw e;
    }
  });

  await step('Floating launcher opens the assistant panel', async () => {
    await page.click('#slAgentLauncher');
    await page.waitForSelector('#slAgentPanel', { state: 'visible', timeout: 10000 });
    await page.screenshot({ path: path.join(OUT, 'panel-open.png') });
  });

  await step('Chat message round-trips through the provider', async () => {
    await page.fill('#slAgentInput', 'Hello assistant, QA ping');
    await page.click('#slAgentSend');
    await page.waitForFunction(() => document.querySelector('#slAgentMessages').innerText.includes('QA-MOCK-REPLY'), null, { timeout: 30000 });
  });

  await step('File attachment is accepted and forwarded', async () => {
    await page.setInputFiles('#slAgentFiles', csv);
    await page.fill('#slAgentInput', 'Summarise the attached file');
    const before = requests.length;
    await page.click('#slAgentSend');
    await page.waitForFunction((n) => document.querySelector('#slAgentMessages').innerText.split('QA-MOCK-REPLY').length > n, 2, { timeout: 30000 });
    if (requests.length <= before) throw new Error('provider never received the attachment turn');
    if (!/qa-products|QA Test Item|sku,name/i.test(requests[requests.length - 1].body)) throw new Error('attachment content not forwarded to provider');
  });

  await step('Image attachment is accepted', async () => {
    await page.setInputFiles('#slAgentPhoto', png);
    await page.fill('#slAgentInput', 'What is in this image?');
    const before = requests.length;
    await page.click('#slAgentSend');
    await page.waitForFunction((n) => document.querySelector('#slAgentMessages').innerText.split('QA-MOCK-REPLY').length > n, 3, { timeout: 30000 });
    if (requests.length <= before) throw new Error('image turn not sent');
  });

  await step('Microphone recording produces an audio attachment', async () => {
    await page.click('#slAgentRecordAudio, #slAgentVoiceStart');
    await sleep(1500);
    await page.click('#slAgentStopRecording, #slAgentVoiceStop');
    await page.waitForFunction(() => {
      const t = document.querySelector('#slAgentAttachmentTray');
      return t && t.children.length > 0;
    }, null, { timeout: 15000 });
  });

  await step('Barcode / SKU scan resolves without a client error', async () => {
    await page.fill('#slAgentScanCode', 'QA-NO-SUCH-SKU');
    await page.click('#slAgentScanSubmit');
    await page.waitForFunction(() => {
      const s = document.querySelector('#slAgentScanStatus');
      return s && s.textContent.trim().length > 0;
    }, null, { timeout: 15000 });
  });

  await step('Memory can be saved and listed', async () => {
    await page.evaluate(() => { const d = document.querySelector('#slAgentMemoryDetails'); if (d) d.open = true; });
    await page.fill('#slAgentMemoryTitle', 'QA memory');
    await page.fill('#slAgentMemoryContent', 'The QA owner prefers short answers.');
    await page.click('#slAgentMemorySave');
    await page.waitForFunction(() => document.querySelector('#slAgentMemoryList').innerText.includes('QA memory'), null, { timeout: 15000 });
  });

  await step('Document library accepts an upload and lists it', async () => {
    await page.evaluate(() => { const d = document.querySelector('#slAgentDocumentsDetails'); if (d) d.open = true; });
    await page.setInputFiles('#slAgentDocumentFile', csv);
    await page.click('#slAgentDocumentUpload');
    await page.waitForFunction(() => /qa-products/i.test(document.querySelector('#slAgentDocumentList').innerText), null, { timeout: 20000 });
  });

  await step('New conversation and history work', async () => {
    await page.click('#slAgentNew');
    await page.waitForSelector('#slAgentHistory', { timeout: 5000 });
  });

  await step('Panel fits a phone viewport', async () => {
    await page.setViewportSize({ width: 390, height: 780 });
    const box = await page.locator('#slAgentPanel').boundingBox();
    if (!box || box.width > 392) throw new Error('panel wider than viewport: ' + (box && box.width));
    await page.screenshot({ path: path.join(OUT, 'panel-phone.png') });
  });

  await step('No uncaught page errors', async () => {
    if (pageErrors.length) throw new Error(pageErrors.slice(0, 3).join(' | '));
  });

  await browser.close();
  mock.close();
  fs.writeFileSync(path.join(OUT, 'results.json'), JSON.stringify(results, null, 2), { mode: 0o600 });
  const failed = results.filter((r) => !r.ok);
  console.log('\n' + (results.length - failed.length) + '/' + results.length + ' browser checks passed');
  process.exit(failed.length ? 1 : 0);
})().catch((e) => { console.error(e); process.exit(2); });

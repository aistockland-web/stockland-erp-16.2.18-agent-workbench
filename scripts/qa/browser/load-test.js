'use strict';
/*
 * Measured load test on the disposable site: signs in as the Owner, then drives concurrent authenticated
 * REST reads across ERP and assistant endpoints. Reports requests/second, p50/p95/max and error rate and
 * fails above the thresholds. This is a regression guard on the CI runner, not a production capacity claim.
 */
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');
const OUT = process.env.STOCKLAND_QA_EVIDENCE_DIR;
if (OUT) fs.mkdirSync(OUT, { recursive: true, mode: 0o700 });
const BASE = process.env.STOCKLAND_QA_HTTP_BASE_URL || 'http://127.0.0.1:8080';
const USER = process.env.STOCKLAND_QA_USER || 'stockland_qa_owner';
const PASS = process.env.STOCKLAND_QA_PASS || 'Stockland-Disposable-QA-Only-16.2.18';
const CONCURRENCY = Number(process.env.STOCKLAND_LOAD_CONCURRENCY || 12);
const DURATION_MS = Number(process.env.STOCKLAND_LOAD_SECONDS || 20) * 1000;
const P95_LIMIT_MS = Number(process.env.STOCKLAND_LOAD_P95_MS || 4000);
const MAX_ERROR_RATE = Number(process.env.STOCKLAND_LOAD_MAX_ERROR_RATE || 0);

(async () => {
  const browser = await chromium.launch();
  const context = await browser.newContext();
  const page = await context.newPage();
  await page.goto(BASE + '/?stockland_erp=1', { waitUntil: 'domcontentloaded' });
  await page.fill('.sl-login-form input[name="log"]', USER);
  await page.fill('.sl-login-form input[name="pwd"]', PASS);
  await Promise.all([page.waitForNavigation({ waitUntil: 'domcontentloaded' }), page.click('.sl-login-form button[name="stockland_login"]')]);
  await page.waitForFunction(() => window.StocklandApp && window.StocklandApp.nonce, null, { timeout: 30000 });
  const cfg = await page.evaluate(() => ({ api: window.StocklandApp.api, v16: window.StocklandApp.api_v16, nonce: window.StocklandApp.nonce, agent: (window.StocklandAgentConfig || {}).agents || '' }));
  const targets = [cfg.api + '/app/bootstrap', cfg.v16 + '/setup/status'];
  if (cfg.agent) targets.push(cfg.agent, cfg.agent.replace(/\/agents$/, '/capabilities').replace(/\/agents(&|$)/, '/capabilities$1'));
  const headers = { 'X-WP-Nonce': cfg.nonce };
  // Warm up and verify every target answers before measuring.
  for (const url of targets) {
    const r = await context.request.get(url, { headers });
    if (!r.ok()) { console.log('FAIL: warm-up ' + r.status() + ' ' + url.replace(/^https?:\/\/[^/]+/, '')); process.exit(1); }
  }
  const latencies = [];
  let errors = 0;
  const end = Date.now() + DURATION_MS;
  const started = Date.now();
  async function worker(i) {
    let n = i;
    while (Date.now() < end) {
      const url = targets[n++ % targets.length];
      const t0 = Date.now();
      try {
        const r = await context.request.get(url, { headers, timeout: 30000 });
        if (!r.ok()) errors++;
      } catch (_) { errors++; }
      latencies.push(Date.now() - t0);
    }
  }
  await Promise.all(Array.from({ length: CONCURRENCY }, (_, i) => worker(i)));
  const seconds = (Date.now() - started) / 1000;
  latencies.sort((a, b) => a - b);
  const pct = p => latencies[Math.min(latencies.length - 1, Math.floor(latencies.length * p))];
  const total = latencies.length;
  const errorRate = errors / total;
  const report = { concurrency: CONCURRENCY, seconds: Math.round(seconds), requests: total, rps: Math.round(total / seconds * 10) / 10, p50_ms: pct(0.5), p95_ms: pct(0.95), max_ms: latencies[total - 1], errors, error_rate: errorRate, status: errorRate > MAX_ERROR_RATE || pct(0.95) > P95_LIMIT_MS ? 'FAIL' : 'PASS' };
  console.log('LOAD RESULT: ' + JSON.stringify(report));
  if (OUT) fs.writeFileSync(path.join(OUT, 'load-test-results.json'), JSON.stringify(report, null, 2), { mode: 0o600 });
  await browser.close();
  if (errorRate > MAX_ERROR_RATE || pct(0.95) > P95_LIMIT_MS) { console.log('FAIL: load thresholds exceeded (p95 limit ' + P95_LIMIT_MS + ' ms, max error rate ' + MAX_ERROR_RATE + ')'); process.exit(1); }
  console.log('PASS: load test within thresholds');
})().catch(e => { console.error(e); process.exit(2); });

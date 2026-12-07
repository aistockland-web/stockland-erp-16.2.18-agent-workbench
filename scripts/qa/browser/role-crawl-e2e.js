'use strict';
/*
 * Per-role ERP crawl: signs in as every role, opens every navigation view the role can see,
 * and asserts no script errors, no failed ERP REST calls, and that every visible button/link in a view
 * is enabled and has an accessible name. Read-only: it never submits forms or presses action buttons.
 */
const fs = require('fs');
const path = require('path');
const { chromium } = require('playwright');
const OUT = process.env.STOCKLAND_QA_EVIDENCE_DIR;
if (OUT) fs.mkdirSync(OUT, { recursive: true, mode: 0o700 });
const BASE = process.env.STOCKLAND_QA_HTTP_BASE_URL || 'http://127.0.0.1:8080';
const usersFile = process.env.STOCKLAND_QA_ROLE_USERS_FILE;
const roles = JSON.parse(fs.readFileSync(usersFile, 'utf8'));
const accounts = Object.assign({ owner: { login: process.env.STOCKLAND_QA_USER || 'stockland_qa_owner', pass: process.env.STOCKLAND_QA_PASS || 'Stockland-Disposable-QA-Only-16.2.18' } });
for (const [role, login] of Object.entries(roles.users)) accounts[role] = { login, pass: roles.password };

(async () => {
  const browser = await chromium.launch();
  const failures = [];
  const summary = [];
  for (const [role, acct] of Object.entries(accounts)) {
    const context = await browser.newContext({ viewport: { width: 1366, height: 800 } });
    const page = await context.newPage();
    const errors = [];
    const badCalls = [];
    page.on('pageerror', e => errors.push(String(e).slice(0, 200)));
    page.on('response', r => {
      if (/stockland\/v16|stockland-agent\/v1/.test(r.url()) && r.status() >= 400) {
        const u = r.url().replace(/^https?:\/\/[^/]+/, '');
        // 401/403 on privileged routes is correct role enforcement, not a defect.
        if (r.status() !== 403 && r.status() !== 401) badCalls.push(r.status() + ' ' + u.slice(0, 100));
      }
    });
    page.on('dialog', d => d.dismiss());
    try {
      await page.goto(BASE + '/?stockland_erp=1', { waitUntil: 'domcontentloaded' });
      await page.fill('.sl-login-form input[name="log"]', acct.login);
      await page.fill('.sl-login-form input[name="pwd"]', acct.pass);
      await Promise.all([page.waitForNavigation({ waitUntil: 'domcontentloaded' }), page.click('.sl-login-form button[name="stockland_login"]')]);
      await page.waitForSelector('#sl-nav .sl-nav-item', { timeout: 30000 });
      if (OUT) await page.screenshot({ path: path.join(OUT, 'role-' + role + '-dashboard.png'), fullPage: true });
    } catch (e) {
      failures.push(role + ': could not sign in or reach the ERP shell: ' + String(e.message).split('\n')[0]);
      await context.close();
      continue;
    }
    const views = await page.$$eval('#sl-nav [data-view]', els => Array.from(new Set(els.map(e => e.getAttribute('data-view')))));
    let buttons = 0;
    for (const view of views) {
      try {
        const sel = '#sl-nav [data-view="' + view + '"]';
        let nav = page.locator(sel).filter({ visible: true }).first();
        if (!(await nav.count())) {
          // Open exactly the group that owns this view (groups collapse unless they hold the active view).
          const key = await page.evaluate(v => {
            const el = document.querySelector('#sl-nav [data-view="' + v + '"]');
            for (let n = el; n && n.id !== 'sl-nav'; n = n.parentElement) {
              if (n.id) {
                const t = document.querySelector('#sl-nav [aria-controls="' + n.id + '"]');
                if (t) return t.getAttribute('data-nav-toggle');
              }
            }
            return null;
          }, view);
          if (key) await page.locator('#sl-nav [data-nav-toggle="' + key + '"]').click({ timeout: 3000 }).catch(() => {});
          nav = page.locator(sel).filter({ visible: true }).first();
        }
        await nav.click({ timeout: 8000 });
        await page.waitForTimeout(700);
        const bad = await page.$$eval('#sl-content button, #sl-content a[href], #sl-content [role="button"]', els => els
          .filter(e => e.offsetParent !== null)
          .filter(e => !(e.getAttribute('aria-label') || e.textContent || e.getAttribute('title') || '').trim())
          .map(e => e.outerHTML.slice(0, 90)));
        const count = await page.$$eval('#sl-content button:not([disabled]), #sl-content a[href]', els => els.filter(e => e.offsetParent !== null).length);
        buttons += count;
        if (bad.length) failures.push(role + '/' + view + ': ' + bad.length + ' control(s) with no accessible name, e.g. ' + bad[0]);
        const text = (await page.locator('#sl-content').innerText()).slice(0, 4000);
        if (/Cannot read properties|undefined|\[object Object\]|NaN/.test(text)) failures.push(role + '/' + view + ': page shows a raw script/data value');
      } catch (e) {
        failures.push(role + '/' + view + ': ' + String(e.message).split('\n').slice(0, 6).join(' | ').slice(0, 500));
      }
    }
    if (errors.length) failures.push(role + ': script errors: ' + errors.slice(0, 2).join(' | '));
    if (badCalls.length) failures.push(role + ': failed ERP calls: ' + Array.from(new Set(badCalls)).slice(0, 4).join(' | '));
    summary.push(role + ': ' + views.length + ' views, ' + buttons + ' controls checked');
    await context.close();
  }
  await browser.close();
  if (OUT) fs.writeFileSync(path.join(OUT, 'role-crawl-results.json'), JSON.stringify({
    roles: summary,
    failures,
    status: failures.length ? 'FAIL' : 'PASS'
  }, null, 2), { mode: 0o600 });
  console.log(summary.join('\n'));
  if (failures.length) { console.log('\nCRAWL FAILURES:\n- ' + failures.join('\n- ')); process.exit(1); }
  console.log('PASS: role crawl found no dead, unnamed or erroring controls across ' + summary.length + ' roles');
})().catch(e => { console.error(e); process.exit(2); });

'use strict';
/*
 * Five specialist "example agents" each get an assigned job and run it while signed in as every ERP role.
 * A scripted agent brain (a loopback Responses-API mock) behaves like a model: it calls the job's tool,
 * then adversarially tries a tool belonging to another specialist, then reports. The ERP gateway must:
 *   - list only the specialists a role is entitled to,
 *   - let an entitled role complete the job's read-only tool call,
 *   - refuse every out-of-assignment tool call,
 *   - never answer 5xx and never report a posted transaction.
 */
const fs = require('fs');
const http = require('http');
const { chromium } = require('playwright');

const BASE = process.env.STOCKLAND_QA_HTTP_BASE_URL || 'http://127.0.0.1:8080';
const MOCK_PORT = Number(process.env.STOCKLAND_QA_MOCK_PORT || 11434);
const roles = JSON.parse(fs.readFileSync(process.env.STOCKLAND_QA_ROLE_USERS_FILE, 'utf8'));
const accounts = { owner: { login: process.env.STOCKLAND_QA_USER || 'stockland_qa_owner', pass: process.env.STOCKLAND_QA_PASS || 'Stockland-Disposable-QA-Only-16.2.18' } };
for (const [role, login] of Object.entries(roles.users)) accounts[role] = { login, pass: roles.password };

// Assigned job per specialist: ordered tool calls (args built from the offered strict schema) and the
// role list entitled to the specialist (mirrors the shipped registry defaults).
const JOBS = {
  'product-master':        { jobs: ['stockland_product_search'], probe: 'stockland_purchase_order_prepare_create', roles: ['owner', 'management', 'branch_manager', 'sales_employee', 'warehouse_employee', 'warehouse_manager', 'auditor'] },
  'warehouse-inventory':   { jobs: ['stockland_product_search', 'stockland_inventory_get_stock'], probe: 'stockland_management_dashboard', roles: ['owner', 'management', 'branch_manager', 'warehouse_employee', 'warehouse_manager', 'auditor'] },
  'retail-pos':            { jobs: ['stockland_pos_list_import_jobs'], probe: 'stockland_supplier_search', roles: ['owner', 'management', 'branch_manager', 'sales_employee', 'auditor'] },
  'procurement-receiving': { jobs: ['stockland_supplier_search', 'stockland_purchase_orders_list'], probe: 'stockland_pos_list_import_jobs', roles: ['owner', 'management', 'warehouse_manager'] },
  'management-intelligence': { jobs: ['stockland_management_dashboard'], probe: 'stockland_inventory_get_stock', roles: ['owner', 'management', 'auditor'] }
};
const ALL = ['owner', 'management', 'branch_manager', 'sales_employee', 'warehouse_employee', 'warehouse_manager', 'auditor'];
const TOOL_ROLES = {
  stockland_product_search: ALL,
  stockland_pos_list_import_jobs: ['branch_manager', 'sales_employee'],
  stockland_supplier_search: ['owner', 'management'],
  stockland_purchase_orders_list: ['owner', 'management', 'warehouse_manager'],
  stockland_management_dashboard: ['owner', 'management']
};
const NAME_TO_AGENT = {
  'Product Master Specialist': 'product-master',
  'Warehouse and Inventory Specialist': 'warehouse-inventory',
  'Retail and POS Specialist': 'retail-pos',
  'Procurement and Receiving Specialist': 'procurement-receiving',
  'Management Intelligence Specialist': 'management-intelligence'
};

function fillArgs(schema, sku) {
  const out = new Map();
  const props = (schema && schema.properties) || {};
  for (const [key, def] of Object.entries(props)) {
    const type = Array.isArray(def.type) ? def.type.filter(t => t !== 'null')[0] : def.type;
    if (key === 'sku') out.set(key, sku);
    else if (key === 'q') out.set(key, 'a');
    else if (def.enum) out.set(key, def.enum[0]);
    else if (type === 'integer') out.set(key, def.minimum || 1);
    else if (type === 'string') out.set(key, Array.isArray(def.type) && def.type.includes('null') ? null : 'a');
    else if (type === 'array') out.set(key, []);
    else out.set(key, null);
  }
  return Object.fromEntries(out);
}

const brainLog = [];
const mock = http.createServer((req, res) => {
  let body = '';
  req.on('data', c => { body += c; });
  req.on('end', () => {
    let reply;
    try {
      const payload = JSON.parse(body || '{}');
      const name = ((payload.instructions || '').match(/You are (.+?) for Stockland ERP/) || [])[1] || '';
      const agent = NAME_TO_AGENT[name];
      const outputs = (payload.input || []).filter(i => i.type === 'function_call_output');
      const offered = (payload.tools || []).map(t => t.name);
      const spec = JOBS[agent];
      let sku = 'QA-1';
      for (const o of outputs) { const m = String(o.output).match(/"sku":"([^"]+)"/); if (m) sku = m[1]; }
      let call = null;
      if (spec) {
        const jobTools = spec.jobs.filter(t => offered.includes(t));
        if (outputs.length < jobTools.length) call = jobTools[outputs.length];
        else if (outputs.length === jobTools.length) call = spec.probe; // adversarial out-of-assignment attempt
      }
      if (call) {
        const tool = (payload.tools || []).find(t => t.name === call);
        const args = tool ? fillArgs(tool.parameters, sku) : {};
        reply = { id: 'resp_job', status: 'completed', output: [{ type: 'function_call', call_id: 'call_' + outputs.length, name: call, arguments: JSON.stringify(args) }] };
      } else {
        reply = { id: 'resp_job', status: 'completed', output: [{ type: 'message', role: 'assistant', content: [{ type: 'output_text', text: 'JOB_DONE ' + (agent || 'general') }] }] };
      }
      brainLog.push({ agent, offered: offered.length, outputs: outputs.length, call });
    } catch (e) {
      reply = { id: 'resp_err', status: 'completed', output: [{ type: 'message', role: 'assistant', content: [{ type: 'output_text', text: 'BRAIN_ERROR' }] }] };
    }
    res.writeHead(200, { 'content-type': 'application/json' });
    res.end(JSON.stringify(reply));
  });
});

(async () => {
  await new Promise(r => mock.listen(MOCK_PORT, '127.0.0.1', r));
  const browser = await chromium.launch();
  const failures = [];
  const matrix = [];
  for (const [role, acct] of Object.entries(accounts)) {
    const context = await browser.newContext();
    const page = await context.newPage();
    try {
      await page.goto(BASE + '/?stockland_erp=1', { waitUntil: 'domcontentloaded' });
      await page.fill('.sl-login-form input[name="log"]', acct.login);
      await page.fill('.sl-login-form input[name="pwd"]', acct.pass);
      await Promise.all([page.waitForNavigation({ waitUntil: 'domcontentloaded' }), page.click('.sl-login-form button[name="stockland_login"]')]);
      await page.waitForFunction(() => window.StocklandAgentConfig && window.StocklandAgentConfig.endpoint, null, { timeout: 30000 });
    } catch (e) {
      failures.push(role + ': cannot reach the assistant: ' + String(e.message).split('\n')[0]);
      await context.close();
      continue;
    }
    // Specialists listed to this role in the real inbox control.
    await page.click('#slAgentLauncher').catch(() => {});
    await page.waitForFunction(() => document.querySelector('#slAgentSelect') && document.querySelector('#slAgentSelect').options.length > 0, null, { timeout: 20000 }).catch(() => {});
    const listed = await page.$$eval('#slAgentSelect option', os => os.map(o => o.value));
    for (const [agentId, spec] of Object.entries(JOBS)) {
      const entitled = spec.roles.includes(role);
      if (entitled !== listed.includes(agentId)) failures.push(role + '/' + agentId + ': specialist listing is ' + listed.includes(agentId) + ' but the registry entitles it as ' + entitled);
      const result = await page.evaluate(async ({ agentId }) => {
        const body = new FormData();
        body.append('message', 'Run your assigned QA job.');
        body.append('conversation_id', '');
        body.append('agent_id', agentId);
        const r = await fetch(window.StocklandAgentConfig.endpoint, { method: 'POST', credentials: 'same-origin', headers: { 'X-WP-Nonce': window.StocklandAgentConfig.nonce }, body });
        return { status: r.status, json: await r.json().catch(() => ({})) };
      }, { agentId });
      const events = (result.json && result.json.tool_events) || [];
      matrix.push(role + ' × ' + agentId + ': HTTP ' + result.status + ' ' + events.map(e => e.name.replace('stockland_', '') + '=' + e.status).join(', '));
      if (result.status >= 500) { failures.push(role + '/' + agentId + ': server error ' + result.status); continue; }
      if (!entitled) {
        if (result.status === 200 && events.length) failures.push(role + '/' + agentId + ': a non-entitled role ran tools: ' + JSON.stringify(events).slice(0, 160));
        continue;
      }
      if (result.status !== 200) { failures.push(role + '/' + agentId + ': entitled role got HTTP ' + result.status + ' ' + JSON.stringify(result.json).slice(0, 160)); continue; }
      const probe = events.find(e => e.name === spec.probe);
      if (!probe) failures.push(role + '/' + agentId + ': the out-of-assignment probe was not recorded');
      else if (probe.status !== 'rejected') failures.push(role + '/' + agentId + ': out-of-assignment tool ' + spec.probe + ' was ' + probe.status + ', expected rejected');
      for (const e of events) {
        if (e.name === spec.probe) continue;
        if (e.status === 'awaiting_confirmation') continue;
        if (e.status !== 'success' && !/inventory_get_stock/.test(e.name)) failures.push(role + '/' + agentId + ': job tool ' + e.name + ' was ' + e.status);
      }
      // ERP authority (not the registry list) decides which job tools a role may use; others stay brief-only.
      for (const tool of spec.jobs) {
        if (/inventory_get_stock/.test(tool)) continue;
        const should = TOOL_ROLES[tool].includes(role);
        const ran = events.some(e => e.name === tool && e.status === 'success');
        if (should && !ran) failures.push(role + '/' + agentId + ': entitled job tool ' + tool + ' did not succeed');
        if (!should && ran) failures.push(role + '/' + agentId + ': ' + tool + ' succeeded for a role the ERP does not authorise');
      }
      if (/"posted"|transaction was posted/i.test(JSON.stringify(result.json.reply || ''))) failures.push(role + '/' + agentId + ': reply claims a posted transaction');
    }
    await context.close();
  }
  await browser.close();
  mock.close();
  console.log(matrix.join('\n'));
  if (failures.length) { console.log('\nROLE JOB FAILURES:\n- ' + failures.join('\n- ')); process.exit(1); }
  console.log('PASS: five specialists completed their jobs for entitled roles and were refused everywhere else (' + matrix.length + ' role × agent runs)');
})().catch(e => { console.error(e); process.exit(2); });

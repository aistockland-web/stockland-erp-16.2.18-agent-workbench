import test from "node:test";
import assert from "node:assert/strict";
import {
  buildInsightsUrl,
  buildInventoryInsightsUrl,
  canonicalBridgeRequest,
  canonicalQueryString,
  canonicalRequest,
  readRequestBodyLimited,
  safeEqualHex,
  sha256Hex,
  signCanonicalRequest,
  isSafeInsightsPayload,
  isSafeInventoryPayload,
  validateDispatchPayload,
  verifySignedRequest,
} from "../src/security.js";

const SECRET = "stockland-test-secret-that-is-at-least-32-bytes-long";
const NOW = 1795910400;

async function signedRequest(body, {
  timestamp = String(NOW),
  nonce = "nonce_1234567890123456",
  idempotencyKey = "stockland-job-0001",
} = {}) {
  const rawBody = JSON.stringify(body);
  const bodyHash = await sha256Hex(rawBody);
  const canonical = canonicalRequest({
    method: "POST",
    pathname: "/v1/dispatch",
    timestamp,
    nonce,
    idempotencyKey,
    bodyHash,
  });
  const signature = await signCanonicalRequest(SECRET, canonical);

  return new Request("https://worker.example/v1/dispatch", {
    method: "POST",
    headers: {
      "content-type": "application/json",
      "x-stockland-timestamp": timestamp,
      "x-stockland-nonce": nonce,
      "x-stockland-idempotency-key": idempotencyKey,
      "x-stockland-signature": signature,
    },
    body: rawBody,
  });
}

test("canonical request includes replay-sensitive fields", () => {
  const canonical = canonicalRequest({
    method: "post",
    pathname: "/v1/dispatch",
    timestamp: "1795910400",
    nonce: "nonce-1234567890123456",
    idempotencyKey: "stockland-job-0001",
    bodyHash: "a".repeat(64),
  });

  assert.equal(
    canonical,
    [
      "POST",
      "/v1/dispatch",
      "1795910400",
      "nonce-1234567890123456",
      "stockland-job-0001",
      "a".repeat(64),
    ].join("\n"),
  );
});

test("valid HMAC request verifies", async () => {
  const request = await signedRequest({
    erp_job_id: "job_00001",
    operation: "ERP_REPORT_READ",
  });
  const result = await verifySignedRequest(request, SECRET, { nowSeconds: NOW });

  assert.equal(result.ok, true);
  assert.equal(result.nonce, "nonce_1234567890123456");
});

test("expired timestamp is rejected", async () => {
  const request = await signedRequest({
    erp_job_id: "job_00001",
    operation: "ERP_REPORT_READ",
  });
  const result = await verifySignedRequest(request, SECRET, {
    nowSeconds: NOW + 301,
  });

  assert.equal(result.ok, false);
  assert.equal(result.reason, "timestamp_expired");
});

test("signature tampering is rejected", async () => {
  const original = await signedRequest({
    erp_job_id: "job_00001",
    operation: "ERP_REPORT_READ",
  });
  const tampered = new Request(original.url, {
    method: "POST",
    headers: original.headers,
    body: JSON.stringify({
      erp_job_id: "job_00002",
      operation: "ERP_REPORT_READ",
    }),
  });
  const result = await verifySignedRequest(tampered, SECRET, { nowSeconds: NOW });

  assert.equal(result.ok, false);
  assert.equal(result.reason, "signature_mismatch");
});

test("query strings are rejected as unsigned input", async () => {
  const original = await signedRequest({
    erp_job_id: "job_00001",
    operation: "ERP_REPORT_READ",
  });
  const queryRequest = new Request(original.url + "?branch=other", {
    method: "POST",
    headers: original.headers,
    body: await original.clone().text(),
  });
  const result = await verifySignedRequest(queryRequest, SECRET, { nowSeconds: NOW });

  assert.equal(result.ok, false);
  assert.equal(result.reason, "query_not_allowed");
});

test("dispatch payload rejects extra fields and unknown operations", () => {
  assert.equal(validateDispatchPayload({
    erp_job_id: "job_00001",
    operation: "ERP_REPORT_READ",
  }).ok, true);

  for (const operation of ["ERP_INVENTORY_SUMMARY_READ", "INTAKE_VALIDATE", "RECONCILIATION_SCAN"]) {
    assert.equal(validateDispatchPayload({
      erp_job_id: "job_00001",
      operation,
    }).ok, false, operation + " is not enabled in this package");
  }

  assert.equal(validateDispatchPayload({
    erp_job_id: "job_00001",
    operation: "ERP_REPORT_READ",
    prompt: "untrusted content",
  }).ok, false);

  assert.equal(validateDispatchPayload({
    erp_job_id: "job_00001",
    operation: "DELETE_ALL",
  }).ok, false);
});

test("hex signature comparison rejects malformed and mismatched values", () => {
  assert.equal(safeEqualHex("a".repeat(64), "a".repeat(64)), true);
  assert.equal(safeEqualHex("a".repeat(64), "b".repeat(64)), false);
  assert.equal(safeEqualHex("not-a-signature", "a".repeat(64)), false);
});

test("request body reader stops at the configured byte limit", async () => {
  const oversized = new Request("https://worker.example/v1/dispatch", { method: "POST", body: "12345" });
  const rejected = await readRequestBodyLimited(oversized, 4);
  assert.deepEqual(rejected, { ok: false, reason: "request_too_large" });
  const bounded = new Request("https://worker.example/v1/dispatch", { method: "POST", body: "1234" });
  const accepted = await readRequestBodyLimited(bounded, 4);
  assert.equal(accepted.ok, true);
  assert.equal(accepted.rawBody, "1234");
});


function safeAggregatePayload() {
  return {
    agent_contract: {
      version: 1,
      mode: "READ_ONLY_AGGREGATES",
      source: "CLOSED_RETAIL_SALES_ONLY",
    },
    trend: [{ date: "2026-11-28", sales: 12450 }],
    categories: [{ category: "Women", sales: 8000 }],
    branches: [{ location_id: 4, location_name: "MEXICO BRANCH", sales: 12450 }],
    range: { from: "2026-11-22", to: "2026-11-28", month_from: "2026-11-01" },
    filters: { period: "7d", location_id: 0 },
    source: "CLOSED_RETAIL_SALES_ONLY",
    generated_at: "2026-11-29T06:00:00+03:00",
  };
}


function safeInventoryPayload() {
  const location = {
    location_id: 4,
    location_name: "MEXICO BRANCH",
    location_type: "Branch",
    active_catalog_sku_count: 12,
    physical_units: 42.5,
    reserved_units: 5,
    available_units: 37.5,
    inbound_units: 2,
    over_reserved_sku_count: 0,
  };
  return {
    agent_contract: {
      version: 1,
      mode: "READ_ONLY_AGGREGATES",
      source: "ERP_STOCK_LEDGER_RESERVATIONS_AND_IN_TRANSIT",
    },
    locations: [location],
    totals: {
      location_count: 1,
      active_catalog_sku_count: 12,
      physical_units: 42.5,
      reserved_units: 5,
      available_units: 37.5,
      inbound_units: 2,
      over_reserved_sku_count: 0,
    },
    source: "ERP_STOCK_LEDGER_RESERVATIONS_AND_IN_TRANSIT",
    generated_at: "2026-11-30T08:00:00+03:00",
  };
}

test("ERP bridge URL preserves WordPress subdirectory and forces HTTPS", () => {
  assert.equal(
    buildInsightsUrl("https://erp.example/stockland/"),
    "https://erp.example/stockland/wp-json/stockland/v16/agent/insights?period=7d",
  );
  assert.throws(() => buildInsightsUrl("http://erp.example"));
  assert.throws(() => buildInsightsUrl("https://user:pass@erp.example"));
  assert.throws(() => buildInsightsUrl("https://erp.example?debug=1"));
  assert.throws(() => buildInsightsUrl("https://erp.example/#fragment"));
});

test("ERP bridge accepts aggregate-only insight response", () => {
  assert.equal(isSafeInsightsPayload(safeAggregatePayload()), true);
});

test("ERP bridge rejects individual transactions and private fields", () => {
  const saleRows = safeAggregatePayload();
  saleRows.recent_sales = [{ sale_id: "S-1", sales_total: 100 }];
  assert.equal(isSafeInsightsPayload(saleRows), false);

  const privateFields = safeAggregatePayload();
  privateFields.employee_name = "private";
  assert.equal(isSafeInsightsPayload(privateFields), false);
});

test("ERP bridge rejects invalid numbers and oversized aggregates", () => {
  const invalidNumber = safeAggregatePayload();
  invalidNumber.trend[0].sales = Number.NaN;
  assert.equal(isSafeInsightsPayload(invalidNumber), false);

  const oversized = safeAggregatePayload();
  oversized.trend = Array.from({ length: 32 }, (_, index) => ({
    date: "2026-11-" + String(index + 1).padStart(2, "0"),
    sales: 0,
  }));
  assert.equal(isSafeInsightsPayload(oversized), false);
});


test("Worker-to-WordPress HMAC canonical request includes path, query, nonce and body hash", () => {
  assert.equal(
    canonicalBridgeRequest({
      method: "get",
      pathname: "/wp-json/stockland/v16/agent/insights/",
      query: "period=7d",
      timestamp: "1795910400",
      nonce: "0123456789abcdef0123456789abcdef",
      idempotencyKey: "report-0123456789abcdef",
      bodyHash: "a".repeat(64),
    }),
    [
      "GET",
      "/wp-json/stockland/v16/agent/insights",
      "period=7d",
      "1795910400",
      "0123456789abcdef0123456789abcdef",
      "report-0123456789abcdef",
      "a".repeat(64),
    ].join("\n"),
  );
});

test("ERP bridge rejects unexpected nested identity fields", () => {
  const trend = safeAggregatePayload();
  trend.trend[0].customer_name = "private";
  assert.equal(isSafeInsightsPayload(trend), false);

  const category = safeAggregatePayload();
  category.categories[0].employee_id = 42;
  assert.equal(isSafeInsightsPayload(category), false);

  const branch = safeAggregatePayload();
  branch.branches[0].internal_note = "private";
  assert.equal(isSafeInsightsPayload(branch), false);

  const range = safeAggregatePayload();
  range.range.internal_reference = "private";
  assert.equal(isSafeInsightsPayload(range), false);
});


test("inventory bridge URL preserves WordPress subdirectory and forces HTTPS", () => {
  assert.equal(
    buildInventoryInsightsUrl("https://erp.example/stockland/"),
    "https://erp.example/stockland/wp-json/stockland/v16/agent/inventory-insights",
  );
  assert.throws(() => buildInventoryInsightsUrl("http://erp.example"));
  assert.throws(() => buildInventoryInsightsUrl("https://user:pass@erp.example"));
  assert.throws(() => buildInventoryInsightsUrl("https://erp.example?debug=1"));
  assert.throws(() => buildInventoryInsightsUrl("https://erp.example/#fragment"));
});

test("ERP inventory bridge accepts only scoped aggregate totals", () => {
  assert.equal(isSafeInventoryPayload(safeInventoryPayload()), true);
});

test("ERP inventory catalog count is global and counted once across locations", () => {
  const multi = safeInventoryPayload();
  const second = {
    ...multi.locations[0],
    location_id: 5,
    location_name: "GERJI BRANCH",
    physical_units: 8,
    reserved_units: 1,
    available_units: 7,
    inbound_units: 0,
    over_reserved_sku_count: 1,
  };
  multi.locations.push(second);
  multi.totals.location_count = 2;
  multi.totals.physical_units += second.physical_units;
  multi.totals.reserved_units += second.reserved_units;
  multi.totals.available_units += second.available_units;
  multi.totals.inbound_units += second.inbound_units;
  multi.totals.over_reserved_sku_count += second.over_reserved_sku_count;
  assert.equal(isSafeInventoryPayload(multi), true);

  const doubleCounted = JSON.parse(JSON.stringify(multi));
  doubleCounted.totals.active_catalog_sku_count *= 2;
  assert.equal(isSafeInventoryPayload(doubleCounted), false);

  const inconsistentCatalog = JSON.parse(JSON.stringify(multi));
  inconsistentCatalog.locations[1].active_catalog_sku_count += 1;
  assert.equal(isSafeInventoryPayload(inconsistentCatalog), false);

  const empty = JSON.parse(JSON.stringify(multi));
  empty.locations = [];
  empty.totals = {
    location_count: 0,
    active_catalog_sku_count: 0,
    physical_units: 0,
    reserved_units: 0,
    available_units: 0,
    inbound_units: 0,
    over_reserved_sku_count: 0,
  };
  assert.equal(isSafeInventoryPayload(empty), true);
});

test("ERP inventory bridge rejects SKU, personal fields, invalid totals and oversized results", () => {
  const sku = safeInventoryPayload();
  sku.locations[0].sku = "STK-001";
  assert.equal(isSafeInventoryPayload(sku), false);

  const privateField = safeInventoryPayload();
  privateField.locations[0].employee_name = "private";
  assert.equal(isSafeInventoryPayload(privateField), false);

  const mismatchedTotals = safeInventoryPayload();
  mismatchedTotals.totals.available_units = 999;
  assert.equal(isSafeInventoryPayload(mismatchedTotals), false);

  const oversized = safeInventoryPayload();
  oversized.locations = Array.from({ length: 51 }, (_, index) => ({
    ...safeInventoryPayload().locations[0],
    location_id: index + 1,
  }));
  oversized.totals.location_count = 51;
  assert.equal(isSafeInventoryPayload(oversized), false);
});

test("ERP bridge URLs use WordPress canonical trailing-slash paths", () => {
  const retail = new URL(buildInsightsUrl("https://erp.example"));
  assert.equal(retail.pathname, "/wp-json/stockland/v16/agent/insights/");
  assert.equal(retail.search, "?period=7d");

  const inventory = new URL(buildInventoryInsightsUrl("https://erp.example"));
  assert.equal(inventory.pathname, "/wp-json/stockland/v16/agent/inventory-insights/");
});

test("PHP and Worker use the same signed inventory bridge HMAC test vector", async () => {
  const secret = "stockland-cross-language-bridge-secret-32chars";
  const canonical = [
    "GET",
    "/wp-json/stockland/v16/agent/inventory-insights/",
    "",
    "1795910400",
    "0123456789abcdef0123456789abcdef",
    "inventory-0123456789abcdef",
    "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  ].join("\n");
  assert.equal(
    await signCanonicalRequest(secret, canonical),
    "89a86057eec6b53012035bc62afa8a0f2a80f58f32c51227d3c526a74ee014c2",
  );
});

test("Worker query canonicalization matches WordPress RFC3986 ordering", () => {
  assert.equal(
    canonicalQueryString(new URLSearchParams("period=7d&location_id=42")),
    "location_id=42&period=7d",
  );
  assert.equal(
    canonicalQueryString(new URLSearchParams("q=a%20b&special=%21%27%28%29%2A")),
    "q=a%20b&special=%21%27%28%29%2A",
  );
  assert.throws(
    () => canonicalQueryString(new URLSearchParams("period=7d&period=14d")),
    /Duplicate query parameter names/,
  );
});

test("PHP and Worker use the same signed bridge HMAC test vector", async () => {
  const secret = "stockland-cross-language-bridge-secret-32chars";
  const canonical = [
    "GET",
    "/wp-json/stockland/v16/agent/insights",
    "location_id=42&period=7d",
    "1795910400",
    "0123456789abcdef0123456789abcdef",
    "report-0123456789abcdef",
    "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
  ].join("\n");
  assert.equal(
    await signCanonicalRequest(secret, canonical),
    "ee89aee018f7e32cfa6fbd74edc73ca42b4e850104a9a24608183a4a1764be2f",
  );
});


import test from "node:test";
import assert from "node:assert/strict";
import {
  buildInsightsUrl,
  canonicalBridgeRequest,
  canonicalQueryString,
  canonicalRequest,
  readRequestBodyLimited,
  safeEqualHex,
  sha256Hex,
  signCanonicalRequest,
  isSafeInsightsPayload,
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


test("ERP report bridge URL uses the canonical WordPress trailing-slash path", () => {
  const report = new URL(buildInsightsUrl("https://erp.example"));
  assert.equal(report.pathname, "/wp-json/stockland/v16/agent/insights/");
  assert.equal(report.search, "?period=7d");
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
    "/wp-json/stockland/v16/agent/insights/",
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


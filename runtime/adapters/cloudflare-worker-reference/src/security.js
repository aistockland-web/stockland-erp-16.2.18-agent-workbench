const encoder = new TextEncoder();

export const MAX_REQUEST_BYTES = 16 * 1024;
export const DEFAULT_MAX_SKEW_SECONDS = 300;

export function canonicalRequest({
  method,
  pathname,
  timestamp,
  nonce,
  idempotencyKey,
  bodyHash,
}) {
  return [
    String(method).toUpperCase(),
    pathname,
    timestamp,
    nonce,
    idempotencyKey,
    bodyHash,
  ].join("\n");
}

export function canonicalBridgeRequest({
  method,
  pathname,
  query,
  timestamp,
  nonce,
  idempotencyKey,
  bodyHash,
}) {
  return [
    String(method).toUpperCase(),
    pathname,
    query || "",
    timestamp,
    nonce,
    idempotencyKey,
    bodyHash,
  ].join("\n");
}

export function canonicalQueryString(searchParams) {
  const entries = Array.from(searchParams.entries()).sort(([left], [right]) =>
    left < right ? -1 : left > right ? 1 : 0,
  );
  const seen = new Set();
  for (const [key] of entries) {
    if (seen.has(key)) {
      throw new TypeError("Duplicate query parameter names are not allowed in a signed bridge request.");
    }
    seen.add(key);
  }
  return entries
    .map(([key, value]) => `${encodeRfc3986(key)}=${encodeRfc3986(value)}`)
    .join("&");
}

function encodeRfc3986(value) {
  return encodeURIComponent(String(value)).replace(/[!'()*]/g, (character) =>
    "%" + character.charCodeAt(0).toString(16).toUpperCase(),
  );
}

export async function sha256Hex(value) {
  const bytes = typeof value === "string" ? encoder.encode(value) : value;
  const digest = await crypto.subtle.digest("SHA-256", bytes);
  return bytesToHex(new Uint8Array(digest));
}

export async function signCanonicalRequest(secret, canonical) {
  if (typeof secret !== "string" || secret.length < 32) {
    throw new TypeError("HMAC secret must contain at least 32 characters.");
  }
  const key = await crypto.subtle.importKey(
    "raw",
    encoder.encode(secret),
    { name: "HMAC", hash: "SHA-256" },
    false,
    ["sign"],
  );
  const signature = await crypto.subtle.sign("HMAC", key, encoder.encode(canonical));
  return bytesToHex(new Uint8Array(signature));
}

export function safeEqualHex(left, right) {
  if (
    typeof left !== "string" ||
    typeof right !== "string" ||
    !/^[a-f0-9]{64}$/i.test(left) ||
    !/^[a-f0-9]{64}$/i.test(right)
  ) return false;

  const a = left.toLowerCase();
  const b = right.toLowerCase();
  let difference = 0;
  for (let i = 0; i < 64; i += 1) {
    difference |= a.charCodeAt(i) ^ b.charCodeAt(i);
  }
  return difference === 0;
}

export async function readRequestBodyLimited(request, maxBytes) {
  const stream = request.body;
  if (!stream) return { ok: true, rawBody: "" };

  const reader = stream.getReader();
  const chunks = [];
  let totalBytes = 0;

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      totalBytes += value.byteLength;
      if (totalBytes > maxBytes) {
        await reader.cancel();
        return { ok: false, reason: "request_too_large" };
      }
      chunks.push(value);
    }
  } catch {
    return { ok: false, reason: "body_read_failed" };
  }

  const bytes = new Uint8Array(totalBytes);
  let offset = 0;
  for (const chunk of chunks) {
    bytes.set(chunk, offset);
    offset += chunk.byteLength;
  }

  try {
    return {
      ok: true,
      rawBody: new TextDecoder("utf-8", { fatal: true }).decode(bytes),
    };
  } catch {
    return { ok: false, reason: "invalid_utf8" };
  }
}

export async function verifySignedRequest(
  request,
  secret,
  {
    nowSeconds = Math.floor(Date.now() / 1000),
    maxSkewSeconds = DEFAULT_MAX_SKEW_SECONDS,
    rawBody: bodyOverride,
  } = {},
) {
  const timestamp = request.headers.get("x-stockland-timestamp") || "";
  const nonce = request.headers.get("x-stockland-nonce") || "";
  const idempotencyKey = request.headers.get("x-stockland-idempotency-key") || "";
  const suppliedSignature = request.headers.get("x-stockland-signature") || "";

  if (!/^[0-9]{10}$/.test(timestamp)) return { ok: false, reason: "invalid_timestamp" };
  const timestampSeconds = Number(timestamp);
  if (
    !Number.isSafeInteger(timestampSeconds) ||
    Math.abs(nowSeconds - timestampSeconds) > maxSkewSeconds
  ) return { ok: false, reason: "timestamp_expired" };
  if (!/^[A-Za-z0-9_-]{16,128}$/.test(nonce)) return { ok: false, reason: "invalid_nonce" };
  if (!/^[A-Za-z0-9._:-]{8,128}$/.test(idempotencyKey)) {
    return { ok: false, reason: "invalid_idempotency_key" };
  }

  const url = new URL(request.url);
  if (url.search) return { ok: false, reason: "query_not_allowed" };

  const rawBody = typeof bodyOverride === "string" ? bodyOverride : await request.clone().text();
  const bodyHash = await sha256Hex(rawBody);
  const canonical = canonicalRequest({
    method: request.method,
    pathname: url.pathname,
    timestamp,
    nonce,
    idempotencyKey,
    bodyHash,
  });

  let expectedSignature;
  try {
    expectedSignature = await signCanonicalRequest(secret, canonical);
  } catch {
    return { ok: false, reason: "signature_configuration_error" };
  }

  if (!safeEqualHex(suppliedSignature, expectedSignature)) {
    return { ok: false, reason: "signature_mismatch" };
  }

  return { ok: true, timestampSeconds, nonce, idempotencyKey, bodyHash, rawBody };
}

export function validateDispatchPayload(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) {
    return { ok: false, reason: "invalid_json_object" };
  }
  const keys = Object.keys(value).sort();
  if (keys.join(",") !== "erp_job_id,operation") {
    return { ok: false, reason: "unexpected_or_missing_fields" };
  }
  if (
    typeof value.erp_job_id !== "string" ||
    !/^[A-Za-z0-9_-]{1,64}$/.test(value.erp_job_id)
  ) return { ok: false, reason: "invalid_erp_job_id" };

  const allowedOperations = new Set([
    "INTAKE_VALIDATE",
    "ERP_REPORT_READ",
    "ERP_INVENTORY_SUMMARY_READ",
    "RECONCILIATION_SCAN",
  ]);
  if (!allowedOperations.has(value.operation)) {
    return { ok: false, reason: "operation_not_allowed" };
  }

  return {
    ok: true,
    data: { erp_job_id: value.erp_job_id, operation: value.operation },
  };
}

export function buildInsightsUrl(baseUrl) {
  const base = new URL(baseUrl);
  if (
    base.protocol !== "https:" ||
    base.username ||
    base.password ||
    base.search ||
    base.hash
  ) {
    throw new TypeError("ERP bridge base URL must be a clean HTTPS URL.");
  }

  const rootPath = base.pathname.replace(/\/+$/, "");
  const endpoint = new URL(
    rootPath + "/wp-json/stockland/v16/agent/insights/",
    base.origin,
  );
  endpoint.searchParams.set("period", "7d");
  return endpoint.toString();
}


export function buildInventoryInsightsUrl(baseUrl) {
  const base = new URL(baseUrl);
  if (
    base.protocol !== "https:" ||
    base.username ||
    base.password ||
    base.search ||
    base.hash
  ) {
    throw new TypeError("ERP bridge base URL must be a clean HTTPS URL.");
  }

  const rootPath = base.pathname.replace(/\/+$/, "");
  const endpoint = new URL(
    rootPath + "/wp-json/stockland/v16/agent/inventory-insights/",
    base.origin,
  );
  return endpoint.toString();
}

export function isSafeInsightsPayload(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) return false;

  if (!hasExactKeys(value, [
    "agent_contract",
    "branches",
    "categories",
    "filters",
    "generated_at",
    "range",
    "source",
    "trend",
  ])) return false;

  if (
    !value.agent_contract ||
    !hasExactKeys(value.agent_contract, ["mode", "source", "version"]) ||
    value.agent_contract.version !== 1 ||
    value.agent_contract.mode !== "READ_ONLY_AGGREGATES" ||
    value.agent_contract.source !== "CLOSED_RETAIL_SALES_ONLY" ||
    !Array.isArray(value.trend) ||
    !Array.isArray(value.categories) ||
    !Array.isArray(value.branches) ||
    !value.range ||
    !hasExactKeys(value.range, ["from", "month_from", "to"]) ||
    !value.filters ||
    !hasExactKeys(value.filters, ["location_id", "period"]) ||
    typeof value.generated_at !== "string" ||
    value.source !== "CLOSED_RETAIL_SALES_ONLY"
  ) return false;

  if (
    value.trend.length > 31 ||
    value.categories.length > 8 ||
    value.branches.length > 12
  ) return false;

  if (
    value.trend.some((row) =>
      !row ||
      !hasExactKeys(row, ["date", "sales"]) ||
      typeof row.date !== "string" ||
      !isFiniteNumber(row.sales)
    ) ||
    value.categories.some((row) =>
      !row ||
      !hasExactKeys(row, ["category", "sales"]) ||
      typeof row.category !== "string" ||
      !isFiniteNumber(row.sales)
    ) ||
    value.branches.some((row) =>
      !row ||
      !hasExactKeys(row, ["location_id", "location_name", "sales"]) ||
      !Number.isSafeInteger(row.location_id) ||
      typeof row.location_name !== "string" ||
      !isFiniteNumber(row.sales)
    )
  ) return false;

  return true;
}


export function isSafeInventoryPayload(value) {
  const source = "ERP_STOCK_LEDGER_RESERVATIONS_AND_IN_TRANSIT";
  const locationKeys = [
    "active_catalog_sku_count",
    "available_units",
    "inbound_units",
    "location_id",
    "location_name",
    "location_type",
    "over_reserved_sku_count",
    "physical_units",
    "reserved_units",
  ];
  const totalKeys = [
    "active_catalog_sku_count",
    "available_units",
    "inbound_units",
    "location_count",
    "over_reserved_sku_count",
    "physical_units",
    "reserved_units",
  ];

  if (!value || typeof value !== "object" || Array.isArray(value)) return false;
  if (!hasExactKeys(value, ["agent_contract", "generated_at", "locations", "source", "totals"])) return false;
  if (
    !value.agent_contract ||
    !hasExactKeys(value.agent_contract, ["mode", "source", "version"]) ||
    value.agent_contract.version !== 1 ||
    value.agent_contract.mode !== "READ_ONLY_AGGREGATES" ||
    value.agent_contract.source !== source ||
    value.source !== source ||
    typeof value.generated_at !== "string" ||
    value.generated_at.length < 1 ||
    value.generated_at.length > 48 ||
    !Array.isArray(value.locations) ||
    value.locations.length > 50 ||
    !value.totals ||
    !hasExactKeys(value.totals, totalKeys)
  ) return false;

  if (
    !Number.isSafeInteger(value.totals.location_count) ||
    value.totals.location_count !== value.locations.length ||
    !Number.isSafeInteger(value.totals.active_catalog_sku_count) ||
    value.totals.active_catalog_sku_count < 0 ||
    !Number.isSafeInteger(value.totals.over_reserved_sku_count) ||
    value.totals.over_reserved_sku_count < 0 ||
    !isFiniteNumber(value.totals.physical_units) ||
    !isFiniteNonNegative(value.totals.reserved_units) ||
    !isFiniteNonNegative(value.totals.available_units) ||
    !isFiniteNonNegative(value.totals.inbound_units)
  ) return false;

  const seenLocations = new Set();
  const sums = {
    physical_units: 0,
    reserved_units: 0,
    available_units: 0,
    inbound_units: 0,
    over_reserved_sku_count: 0,
  };
  let globalCatalogCount = null;
  for (const row of value.locations) {
    if (!row || !hasExactKeys(row, locationKeys)) return false;
    if (
      !Number.isSafeInteger(row.location_id) ||
      row.location_id < 1 ||
      seenLocations.has(row.location_id) ||
      typeof row.location_name !== "string" ||
      row.location_name.length < 1 ||
      row.location_name.length > 120 ||
      !["Branch", "Warehouse"].includes(row.location_type) ||
      !Number.isSafeInteger(row.active_catalog_sku_count) ||
      row.active_catalog_sku_count < 0 ||
      !Number.isSafeInteger(row.over_reserved_sku_count) ||
      row.over_reserved_sku_count < 0 ||
      !isFiniteNumber(row.physical_units) ||
      !isFiniteNonNegative(row.reserved_units) ||
      !isFiniteNonNegative(row.available_units) ||
      !isFiniteNonNegative(row.inbound_units)
    ) return false;
    if (globalCatalogCount === null) {
      globalCatalogCount = row.active_catalog_sku_count;
    } else if (row.active_catalog_sku_count !== globalCatalogCount) {
      return false;
    }
    seenLocations.add(row.location_id);
    for (const key of Object.keys(sums)) sums[key] += row[key];
  }

  if (value.totals.active_catalog_sku_count !== (globalCatalogCount ?? 0)) return false;
  for (const key of Object.keys(sums)) {
    if (Math.abs(sums[key] - value.totals[key]) > 0.0001) return false;
  }
  return true;
}

function isFiniteNonNegative(value) {
  return isFiniteNumber(value) && value >= 0;
}

function hasExactKeys(value, expected) {
  if (!value || typeof value !== "object" || Array.isArray(value)) return false;
  const actual = Object.keys(value).sort();
  const wanted = [...expected].sort();
  return actual.length === wanted.length &&
    actual.every((key, index) => key === wanted[index]);
}

function isFiniteNumber(value) {
  return typeof value === "number" && Number.isFinite(value);
}

function bytesToHex(bytes) {
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
}

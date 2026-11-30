import {
  MAX_REQUEST_BYTES,
  readRequestBodyLimited,
  sha256Hex,
  validateDispatchPayload,
  verifySignedRequest,
} from "./security.js";
import { pruneExecutionMetadata } from "./retention.js";

export { StocklandAgentWorkflow } from "./workflow.js";

const JSON_HEADERS = {
  "content-type": "application/json; charset=utf-8",
  "cache-control": "no-store",
};

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (request.method === "GET" && url.pathname === "/health") {
      return json({ status: "ok", service: "stockland-intelligent-layer" }, 200);
    }
    if (url.pathname !== "/v1/dispatch") return json({ error: "not_found" }, 404);
    if (request.method !== "POST") {
      return json({ error: "method_not_allowed" }, 405, { allow: "POST" });
    }
    if (url.search) return json({ error: "query_not_allowed" }, 400);

    const maximum = Number(env.MAX_REQUEST_BYTES || MAX_REQUEST_BYTES);
    const maxBytes = Number.isSafeInteger(maximum) && maximum > 0
      ? maximum
      : MAX_REQUEST_BYTES;
    const contentLengthHeader = request.headers.get("content-length");
    if (contentLengthHeader !== null) {
      if (!/^[0-9]+$/.test(contentLengthHeader)) {
        return json({ error: "invalid_content_length" }, 400);
      }
      if (Number(contentLengthHeader) > maxBytes) {
        return json({ error: "request_too_large" }, 413);
      }
    }

    if (!env.AUTH_SECRET || !env.DB || !env.AGENT_WORKFLOW) {
      return json({ error: "service_not_configured" }, 503);
    }

    const bodyResult = await readRequestBodyLimited(request, maxBytes);
    if (!bodyResult.ok) {
      const status = bodyResult.reason === "request_too_large" ? 413 : 400;
      return json({ error: bodyResult.reason }, status);
    }
    const rawBody = bodyResult.rawBody;

    const signed = await verifySignedRequest(request, env.AUTH_SECRET, {
      maxSkewSeconds: Number(env.SIGNATURE_MAX_SKEW_SECONDS || 300),
      rawBody,
    });
    if (!signed.ok) {
      return json({ error: "unauthorized", reason: signed.reason }, 401);
    }

    let parsed;
    try {
      parsed = JSON.parse(rawBody);
    } catch {
      return json({ error: "invalid_json" }, 400);
    }
    const validated = validateDispatchPayload(parsed);
    if (!validated.ok) {
      return json({ error: "invalid_dispatch", reason: validated.reason }, 422);
    }

    const now = Math.floor(Date.now() / 1000);
    try {
      await pruneExecutionMetadata(env.DB, now);

      const nonceResult = await env.DB.prepare(
        "INSERT OR IGNORE INTO request_nonces (nonce, expires_at, created_at) VALUES (?, ?, ?)",
      ).bind(signed.nonce, now + 600, now).run();
      if (Number(nonceResult.meta?.changes || 0) !== 1) {
        return json({ error: "replay_detected" }, 409);
      }

      const requestHash = await sha256Hex(rawBody);
      const existing = await env.DB.prepare(
        "SELECT erp_job_id, operation, request_hash, workflow_instance_id, status FROM workflow_requests WHERE idempotency_key = ?",
      ).bind(signed.idempotencyKey).first();

      if (existing) {
        if (
          existing.request_hash !== requestHash ||
          existing.erp_job_id !== validated.data.erp_job_id ||
          existing.operation !== validated.data.operation
        ) return json({ error: "idempotency_conflict" }, 409);

        if (existing.status !== "FAILED_TO_START") {
          return json({
            job_id: existing.erp_job_id,
            status: existing.status,
            workflow_id: existing.workflow_instance_id,
            idempotent_replay: true,
          }, 202);
        }

        const retryResult = await startWorkflow(env, existing);
        if (!retryResult.ok) return json({ error: "workflow_start_failed" }, 503);
        await env.DB.prepare(
          "UPDATE workflow_requests SET status = 'ACCEPTED', updated_at = ? WHERE idempotency_key = ?",
        ).bind(now, signed.idempotencyKey).run();

        return json({
          job_id: existing.erp_job_id,
          status: "ACCEPTED",
          workflow_id: existing.workflow_instance_id,
          idempotent_replay: true,
        }, 202);
      }

      const workflowId = crypto.randomUUID();
      const insertResult = await env.DB.prepare(
        "INSERT OR IGNORE INTO workflow_requests (idempotency_key, erp_job_id, operation, request_hash, workflow_instance_id, status, created_at, updated_at) VALUES (?, ?, ?, ?, ?, 'ACCEPTED', ?, ?)",
      ).bind(
        signed.idempotencyKey,
        validated.data.erp_job_id,
        validated.data.operation,
        requestHash,
        workflowId,
        now,
        now,
      ).run();

      if (Number(insertResult.meta?.changes || 0) !== 1) {
        const raced = await env.DB.prepare(
          "SELECT erp_job_id, operation, request_hash, workflow_instance_id, status FROM workflow_requests WHERE idempotency_key = ?",
        ).bind(signed.idempotencyKey).first();
        if (
          !raced ||
          raced.request_hash !== requestHash ||
          raced.erp_job_id !== validated.data.erp_job_id ||
          raced.operation !== validated.data.operation
        ) return json({ error: "idempotency_conflict" }, 409);

        return json({
          job_id: raced.erp_job_id,
          status: raced.status,
          workflow_id: raced.workflow_instance_id,
          idempotent_replay: true,
        }, 202);
      }

      const row = {
        erp_job_id: validated.data.erp_job_id,
        operation: validated.data.operation,
        workflow_instance_id: workflowId,
      };
      const started = await startWorkflow(env, row);
      if (!started.ok) {
        await env.DB.prepare(
          "UPDATE workflow_requests SET status = 'FAILED_TO_START', updated_at = ? WHERE idempotency_key = ?",
        ).bind(now, signed.idempotencyKey).run();
        return json({ error: "workflow_start_failed" }, 503);
      }

      return json({
        job_id: validated.data.erp_job_id,
        status: "ACCEPTED",
        workflow_id: workflowId,
        idempotent_replay: false,
      }, 202);
    } catch {
      // Never log request bodies, signatures, authorization headers or ERP data.
      return json({ error: "internal_error" }, 500);
    }
  },
};

async function startWorkflow(env, row) {
  const params = {
    erp_job_id: row.erp_job_id,
    operation: row.operation,
  };
  try {
    try {
      const existing = await env.AGENT_WORKFLOW.get(row.workflow_instance_id);
      await existing.status();
      return { ok: true, existing: true };
    } catch {
      await env.AGENT_WORKFLOW.create({ id: row.workflow_instance_id, params });
      return { ok: true, existing: false };
    }
  } catch {
    return { ok: false };
  }
}

function json(body, status, extraHeaders = {}) {
  return new Response(JSON.stringify(body), {
    status,
    headers: { ...JSON_HEADERS, ...extraHeaders },
  });
}

import { WorkflowEntrypoint } from "cloudflare:workers";
import { buildInsightsUrl, buildInventoryInsightsUrl, canonicalBridgeRequest, canonicalQueryString, isSafeInsightsPayload, isSafeInventoryPayload, sha256Hex, signCanonicalRequest } from "./security.js";

/**
 * Executes only operations with an explicit, read-only bridge contract.
 * Other operation types remain staged until their own separately tested path
 * exists. This workflow never reaches an ERP write/posting endpoint.
 */
export class StocklandAgentWorkflow extends WorkflowEntrypoint {
  async run(event, step) {
    const { erp_job_id: erpJobId, operation } = event.payload;
    const workflowId = event.instanceId;

    await step.do("mark-workflow-running", async () => {
      await this.env.DB.prepare(
        "UPDATE workflow_requests SET status = 'WAITING_FOR_ERP_BRIDGE', updated_at = ? WHERE workflow_instance_id = ?",
      ).bind(Math.floor(Date.now() / 1000), workflowId).run();
      return { state: "WAITING_FOR_ERP_BRIDGE" };
    });

    const isInventoryRead = operation === "ERP_INVENTORY_SUMMARY_READ";
    if (operation !== "ERP_REPORT_READ" && !isInventoryRead) {
      return {
        erp_job_id: erpJobId,
        operation,
        status: "WAITING_FOR_ERP_BRIDGE",
        detail: "This operation has not been connected to a WordPress bridge handler.",
      };
    }

    if (!this.env.ERP_BASE_URL || !this.env.ERP_APP_USER || !this.env.ERP_APP_PASSWORD) {
      await setRequestStatus(this.env, workflowId, "BRIDGE_NOT_CONFIGURED");
      return {
        erp_job_id: erpJobId,
        operation,
        status: "BRIDGE_NOT_CONFIGURED",
        detail: "The read-only WordPress service account and endpoint have not been provisioned.",
      };
    }

    let insights;
    try {
      insights = await step.do(
        isInventoryRead ? "fetch-scoped-read-only-inventory-summary" : "fetch-scoped-read-only-retail-insights",
        {
          retries: { limit: 2, delay: "10 seconds", backoff: "exponential" },
          timeout: "30 seconds",
        },
        async () => {
          const endpoint = isInventoryRead
            ? buildInventoryInsightsUrl(this.env.ERP_BASE_URL)
            : buildInsightsUrl(this.env.ERP_BASE_URL);
          if (!this.env.ERP_BRIDGE_HMAC_SECRET || this.env.ERP_BRIDGE_HMAC_SECRET.length < 32) {
            return { terminal: "BRIDGE_NOT_CONFIGURED" };
          }
          const requestUrl = new URL(endpoint);
          const timestamp = String(Math.floor(Date.now() / 1000));
          const nonce = crypto.randomUUID().replace(/-/g, "");
          const idempotencyKey = (isInventoryRead ? "inventory-" : "report-") + workflowId.replace(/-/g, "");
          const bodyHash = await sha256Hex("");
          const canonical = canonicalBridgeRequest({
            method: "GET",
            pathname: requestUrl.pathname,
            query: canonicalQueryString(requestUrl.searchParams),
            timestamp,
            nonce,
            idempotencyKey,
            bodyHash,
          });
          const signature = await signCanonicalRequest(this.env.ERP_BRIDGE_HMAC_SECRET, canonical);
          const authorization = "Basic " + btoa(
            this.env.ERP_APP_USER + ":" + this.env.ERP_APP_PASSWORD,
          );
          const response = await fetch(endpoint, {
            method: "GET",
            headers: {
              authorization,
              accept: "application/json",
              "x-stockland-timestamp": timestamp,
              "x-stockland-nonce": nonce,
              "x-stockland-idempotency-key": idempotencyKey,
              "x-stockland-signature": signature,
            },
            redirect: "manual",
          });

          if (response.status === 401 || response.status === 403) {
            return { terminal: "BRIDGE_AUTH_REQUIRED" };
          }
          if (response.status === 429 || response.status >= 500) {
            throw new Error("Temporary ERP bridge response: " + response.status);
          }
          if (!response.ok) {
            return { terminal: "BRIDGE_REJECTED" };
          }

          const raw = await readBoundedResponse(response, 64 * 1024);
          if (!raw.ok) {
            return { terminal: "BRIDGE_INVALID_RESPONSE" };
          }

          let payload;
          try {
            payload = JSON.parse(raw.text);
          } catch {
            return { terminal: "BRIDGE_INVALID_RESPONSE" };
          }

          const safePayload = isInventoryRead
            ? isSafeInventoryPayload(payload)
            : isSafeInsightsPayload(payload);
          if (!safePayload) {
            return { terminal: "BRIDGE_INVALID_RESPONSE" };
          }

          return { terminal: null, payload };
        },
      );
    } catch {
      await setRequestStatus(this.env, workflowId, "FAILED");
      throw new Error("ERP bridge request failed after bounded retries.");
    }

    if (insights.terminal) {
      await setRequestStatus(this.env, workflowId, insights.terminal);
      return {
        erp_job_id: erpJobId,
        operation,
        status: insights.terminal,
      };
    }

    await setRequestStatus(this.env, workflowId, "COMPLETED");
    return {
      erp_job_id: erpJobId,
      operation,
      status: "COMPLETED",
      ...(isInventoryRead ? { inventory: insights.payload } : { insights: insights.payload }),
    };
  }
}

async function readBoundedResponse(response, maximumBytes) {
  if (!response.body) {
    return { ok: false };
  }

  const reader = response.body.getReader();
  const chunks = [];
  let totalBytes = 0;

  try {
    while (true) {
      const { done, value } = await reader.read();
      if (done) break;
      totalBytes += value.byteLength;
      if (totalBytes > maximumBytes) {
        await reader.cancel();
        return { ok: false };
      }
      chunks.push(value);
    }
  } catch {
    return { ok: false };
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
      text: new TextDecoder("utf-8", { fatal: true }).decode(bytes),
    };
  } catch {
    return { ok: false };
  }
}

async function setRequestStatus(env, workflowId, status) {
  await env.DB.prepare(
    "UPDATE workflow_requests SET status = ?, updated_at = ? WHERE workflow_instance_id = ?",
  ).bind(status, Math.floor(Date.now() / 1000), workflowId).run();
}

/**
 * Provider-neutral Stockland task worker.
 *
 * Persistence, authentication and ERP business operations are adapter-owned.
 * This module has no cloud SDK, database client, model SDK or provider dependency.
 */

const DEFAULTS = Object.freeze({
  leaseSeconds: 60,
  maxAttempts: 5,
  retryBaseMs: 5_000,
  retryMaxMs: 300_000,
  executionTimeoutMs: 30_000,
});

const LIMITS = Object.freeze({
  maxLeaseSeconds: 900,
  maxAttempts: 10,
  maxRetryBaseMs: 600_000,
  maxRetryMaxMs: 3_600_000,
  maxExecutionTimeoutMs: 300_000,
  maxPayloadBytes: 65_536,
  maxPayloadProperties: 64,
  maxPayloadDepth: 8,
});

const SAFE_CODE = /^[a-z0-9][a-z0-9_.-]{0,63}$/i;
const SAFE_CAPABILITY = /^[a-z][a-z0-9_.-]{1,79}$/;
const SAFE_VERSION = /^[1-9][0-9]{0,11}$/;
const SAFE_IDEMPOTENCY = /^[A-Za-z0-9][A-Za-z0-9_.:-]{15,199}$/;

export class WorkerConfigurationError extends Error {
  constructor(message) {
    super(message);
    this.name = "WorkerConfigurationError";
  }
}

export class WorkerExecutionTimeoutError extends Error {
  constructor() {
    super("Capability execution exceeded its configured time limit");
    this.name = "WorkerExecutionTimeoutError";
    this.code = "execution_timeout";
    this.retryable = true;
  }
}

/**
 * Claim and execute at most one task.
 *
 * taskStore.claim({ workerId, leaseSeconds, nowMs }) must atomically return a
 * task whose workerId and lease token match the claim, or null when idle.
 * Every status mutation must enforce taskId + workerId + leaseToken.
 *
 * erp.resolveExecutionContext reloads the real actor, current role, current
 * branch/location permissions and record access from the ERP. It must never
 * trust identity or approval information carried in task.payload.
 *
 * capabilities.resolve returns an allow-listed, immutable capability version
 * with authorize() and execute(). Domain APIs must independently enforce
 * authorization and idempotency.
 */
export async function runOne({
  taskStore,
  erp,
  capabilities,
  workerId,
  now = () => Date.now(),
  leaseSeconds = DEFAULTS.leaseSeconds,
  maxAttempts = DEFAULTS.maxAttempts,
  retryBaseMs = DEFAULTS.retryBaseMs,
  retryMaxMs = DEFAULTS.retryMaxMs,
  executionTimeoutMs = DEFAULTS.executionTimeoutMs,
} = {}) {
  requireMethod(taskStore, "claim", "taskStore");
  for (const method of ["complete", "awaitApproval", "retry", "fail"]) {
    requireMethod(taskStore, method, "taskStore");
  }
  requireMethod(erp, "resolveExecutionContext", "erp");
  requireMethod(capabilities, "resolve", "capabilities");
  requireNonEmpty(workerId, "workerId");
  requirePositiveInteger(leaseSeconds, "leaseSeconds");
  requirePositiveInteger(maxAttempts, "maxAttempts");
  requirePositiveInteger(retryBaseMs, "retryBaseMs");
  requirePositiveInteger(retryMaxMs, "retryMaxMs");
  requirePositiveInteger(executionTimeoutMs, "executionTimeoutMs");
  if (typeof now !== "function") {
    throw new WorkerConfigurationError("now must be a function");
  }
  if (leaseSeconds > LIMITS.maxLeaseSeconds) {
    throw new WorkerConfigurationError("leaseSeconds exceeds the worker safety limit");
  }
  if (maxAttempts > LIMITS.maxAttempts) {
    throw new WorkerConfigurationError("maxAttempts exceeds the worker safety limit");
  }
  if (retryBaseMs > LIMITS.maxRetryBaseMs || retryMaxMs > LIMITS.maxRetryMaxMs || retryMaxMs < retryBaseMs) {
    throw new WorkerConfigurationError("retry bounds are invalid or exceed the worker safety limits");
  }
  if (executionTimeoutMs > LIMITS.maxExecutionTimeoutMs || executionTimeoutMs >= (leaseSeconds * 1_000) - 1_000) {
    throw new WorkerConfigurationError("executionTimeoutMs must fit safely inside the task lease");
  }

  const claimNowMs = safeNow(now);
  const claimed = await taskStore.claim({
    workerId,
    leaseSeconds,
    nowMs: claimNowMs,
  });
  if (claimed == null) return { status: "idle" };

  const task = normalizeTask(claimed, {
    workerId,
    nowMs: claimNowMs,
    leaseSeconds,
  });
  if (!task.ok) {
    // Without a trustworthy worker/lease identity the worker cannot safely
    // mutate the claim. The store must recover it after lease expiry.
    throw new WorkerConfigurationError("taskStore.claim returned an invalid or expired claim");
  }

  try {
    const executionContext = await erp.resolveExecutionContext({
      taskId: task.taskId,
      capabilityId: task.capabilityId,
      idempotencyKey: task.idempotencyKey,
      correlationId: task.correlationId,
    });

    if (!executionContext || executionContext.allowed !== true) {
      return await failTask(taskStore, task, "actor_not_authorized", safeNow(now));
    }

    const capability = await capabilities.resolve({
      capabilityId: task.capabilityId,
      version: task.capabilityVersion,
    });
    if (!capability || typeof capability.execute !== "function" || typeof capability.authorize !== "function") {
      return await failTask(taskStore, task, "capability_not_registered", safeNow(now));
    }

    const authorized = await capability.authorize({
      executionContext,
      payload: task.payload,
    });
    if (authorized !== true) {
      return await failTask(taskStore, task, "capability_scope_denied", safeNow(now));
    }

    const result = await executeWithTimeout(capability, {
      erp,
      executionContext,
      task: {
        taskId: task.taskId,
        capabilityId: task.capabilityId,
        capabilityVersion: task.capabilityVersion,
        correlationId: task.correlationId,
        payload: task.payload,
      },
      idempotencyKey: task.idempotencyKey,
    }, executionTimeoutMs);

    if (result && result.status === "awaiting_approval") {
      const approvalRef = safeReference(result.approvalRef);
      if (!approvalRef) {
        const invalidResult = new Error("Approval result requires a valid approval reference");
        invalidResult.code = "invalid_capability_result";
        invalidResult.retryable = false;
        throw invalidResult;
      }
      await taskStore.awaitApproval({
        taskId: task.taskId,
        workerId,
        leaseToken: task.leaseToken,
        correlationId: task.correlationId,
        approvalRef,
        reasonCode: safeCode(result.reasonCode, "approval_required"),
        nowMs: safeNow(now),
      });
      return { status: "awaiting_approval", taskId: task.taskId };
    }

    if (result && result.status === "completed") {
      await taskStore.complete({
        taskId: task.taskId,
        workerId,
        leaseToken: task.leaseToken,
        idempotencyKey: task.idempotencyKey,
        correlationId: task.correlationId,
        resultRef: safeReference(result.resultRef),
        resultCode: safeCode(result.resultCode, "completed"),
        nowMs: safeNow(now),
      });
      return { status: "completed", taskId: task.taskId };
    }

    const invalidResult = new Error("Capability returned an unsupported result state");
    invalidResult.code = "invalid_capability_result";
    invalidResult.retryable = false;
    throw invalidResult;
  } catch (error) {
    const code = safeCode(error && error.code, "execution_failed");
    const retryable = Boolean(error && error.retryable === true);
    const nowMs = safeNow(now);

    if (retryable && task.attempt < maxAttempts) {
      const exponent = Math.min(task.attempt - 1, 30);
      const delayMs = Math.min(retryBaseMs * (2 ** exponent), retryMaxMs);
      await taskStore.retry({
        taskId: task.taskId,
        workerId,
        leaseToken: task.leaseToken,
        correlationId: task.correlationId,
        reasonCode: code,
        nextAttemptAtMs: nowMs + delayMs,
        nowMs,
      });
      return { status: "retry_scheduled", taskId: task.taskId, reasonCode: code };
    }

    return await failTask(taskStore, task, code, nowMs);
  }
}

async function executeWithTimeout(capability, input, timeoutMs) {
  const controller = new AbortController();
  let timer;
  try {
    return await Promise.race([
      Promise.resolve().then(() => capability.execute({
        ...input,
        signal: controller.signal,
      })),
      new Promise((resolve, reject) => {
        timer = setTimeout(() => {
          controller.abort();
          reject(new WorkerExecutionTimeoutError());
        }, timeoutMs);
      }),
    ]);
  } finally {
    if (timer !== undefined) clearTimeout(timer);
  }
}

async function failTask(taskStore, task, reasonCode, nowMs) {
  await taskStore.fail({
    taskId: task.taskId,
    workerId: task.workerId,
    leaseToken: task.leaseToken,
    correlationId: task.correlationId,
    reasonCode: safeCode(reasonCode, "execution_failed"),
    nowMs,
  });
  return {
    status: "failed",
    taskId: task.taskId,
    reasonCode: safeCode(reasonCode, "execution_failed"),
  };
}

function normalizeTask(value, { workerId, nowMs, leaseSeconds }) {
  if (!value || typeof value !== "object" || Array.isArray(value)) return { ok: false };
  const required = ["taskId", "leaseToken", "idempotencyKey", "correlationId", "capabilityId", "capabilityVersion"];
  if (required.some((key) => !isNonEmptyString(value[key]))) return { ok: false };
  if (value.taskId.length > 160 || value.leaseToken.length > 256 || value.correlationId.length > 160) return { ok: false };
  if (value.workerId !== workerId) return { ok: false };
  if (!SAFE_IDEMPOTENCY.test(value.idempotencyKey)) return { ok: false };
  if (!SAFE_CAPABILITY.test(value.capabilityId) || !SAFE_VERSION.test(value.capabilityVersion)) return { ok: false };
  if (!Number.isSafeInteger(value.attempt) || value.attempt < 1 || value.attempt > LIMITS.maxAttempts) return { ok: false };
  if (!Number.isSafeInteger(value.leaseExpiresAtMs) || value.leaseExpiresAtMs <= nowMs) return { ok: false };
  if (value.leaseExpiresAtMs > nowMs + (leaseSeconds * 1_000) + 15_000) return { ok: false };

  const payload = value.payload ?? {};
  if (!payload || typeof payload !== "object" || Array.isArray(payload)) return { ok: false };
  if (!isSafeJsonPayload(payload)) return { ok: false };
  let serialized;
  try {
    serialized = JSON.stringify(payload);
  } catch {
    return { ok: false };
  }
  if (new TextEncoder().encode(serialized).byteLength > LIMITS.maxPayloadBytes) return { ok: false };

  return {
    ok: true,
    taskId: value.taskId,
    workerId,
    leaseToken: value.leaseToken,
    leaseExpiresAtMs: value.leaseExpiresAtMs,
    idempotencyKey: value.idempotencyKey,
    correlationId: value.correlationId,
    capabilityId: value.capabilityId,
    capabilityVersion: value.capabilityVersion,
    attempt: value.attempt,
    payload,
  };
}

function isSafeJsonPayload(value, depth = 0) {
  if (depth > LIMITS.maxPayloadDepth) return false;
  if (value === null || typeof value === "string" || typeof value === "boolean") return true;
  if (typeof value === "number") return Number.isFinite(value);
  if (Array.isArray(value)) return value.every((item) => isSafeJsonPayload(item, depth + 1));
  if (typeof value !== "object") return false;
  const keys = Object.keys(value);
  if (keys.length > LIMITS.maxPayloadProperties) return false;
  if (keys.some((key) => ["__proto__", "prototype", "constructor"].includes(key))) return false;
  return keys.every((key) => isSafeJsonPayload(value[key], depth + 1));
}

function safeReference(value) {
  return typeof value === "string" && /^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,159}$/.test(value)
    ? value
    : null;
}

function safeCode(value, fallback) {
  return typeof value === "string" && SAFE_CODE.test(value) ? value : fallback;
}

function isNonEmptyString(value) {
  return typeof value === "string" && value.trim().length > 0 && value.length <= 256;
}

function requireNonEmpty(value, name) {
  if (!isNonEmptyString(value)) throw new WorkerConfigurationError(name + " must be a non-empty string");
}

function requirePositiveInteger(value, name) {
  if (!Number.isSafeInteger(value) || value < 1) {
    throw new WorkerConfigurationError(name + " must be a positive safe integer");
  }
}

function requireMethod(target, method, name) {
  if (!target || typeof target[method] !== "function") {
    throw new WorkerConfigurationError(name + "." + method + " must be a function");
  }
}

function safeNow(now) {
  const value = now();
  if (!Number.isSafeInteger(value) || value < 0) {
    throw new WorkerConfigurationError("clock must return a non-negative integer epoch in milliseconds");
  }
  return value;
}

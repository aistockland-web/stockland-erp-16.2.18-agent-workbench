/**
 * Provider-neutral Stockland task worker.
 *
 * All persistence, authentication and ERP business operations are adapter-owned.
 * This module has no cloud SDK, database client, model SDK or provider dependency.
 */

const DEFAULTS = Object.freeze({
  leaseSeconds: 60,
  maxAttempts: 5,
  retryBaseMs: 5_000,
  retryMaxMs: 300_000,
});

const SAFE_CODE = /^[a-z0-9][a-z0-9_.-]{0,63}$/i;

export class WorkerConfigurationError extends Error {
  constructor(message) {
    super(message);
    this.name = "WorkerConfigurationError";
  }
}

/**
 * Claim and execute at most one task.
 *
 * Adapter contracts:
 * - taskStore.claim({ workerId, leaseSeconds, nowMs }) -> task | null
 * - taskStore.complete/awaitApproval/retry/fail(...) must enforce the lease token
 * - erp.resolveExecutionContext({ taskId, capabilityId, idempotencyKey }) reloads
 *   the actor, active role, branch/location scope and permission from the ERP
 * - capabilities.resolve({ capabilityId, version }) returns an allow-listed
 *   capability with authorize(context, payload) and execute(input)
 *
 * Domain APIs must independently re-check authorization and idempotency. This
 * worker is an execution coordinator, not an approval authority or ERP ledger.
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
  if (typeof now !== "function") {
    throw new WorkerConfigurationError("now must be a function");
  }

  const claimed = await taskStore.claim({
    workerId,
    leaseSeconds,
    nowMs: safeNow(now),
  });
  if (claimed == null) return { status: "idle" };

  const task = normalizeTask(claimed);
  if (!task.ok) {
    // The task store must return a valid lease token for every claimed task.
    // Without it the worker cannot safely mutate the claim, so fail closed.
    throw new WorkerConfigurationError("taskStore.claim returned an invalid task envelope");
  }

  try {
    const executionContext = await erp.resolveExecutionContext({
      taskId: task.taskId,
      capabilityId: task.capabilityId,
      idempotencyKey: task.idempotencyKey,
    });

    if (!executionContext || executionContext.allowed !== true) {
      return await failTask(taskStore, task, "actor_not_authorized", safeNow(now));
    }

    const capability = await capabilities.resolve({
      capabilityId: task.capabilityId,
      version: task.capabilityVersion,
    });
    if (!capability || typeof capability.execute !== "function") {
      return await failTask(taskStore, task, "capability_not_registered", safeNow(now));
    }

    if (typeof capability.authorize === "function") {
      const allowed = await capability.authorize({
        executionContext,
        payload: task.payload,
      });
      if (allowed !== true) {
        return await failTask(taskStore, task, "capability_scope_denied", safeNow(now));
      }
    }

    const result = await capability.execute({
      erp,
      executionContext,
      task: {
        taskId: task.taskId,
        capabilityId: task.capabilityId,
        capabilityVersion: task.capabilityVersion,
        payload: task.payload,
      },
      idempotencyKey: task.idempotencyKey,
    });

    if (result && result.status === "awaiting_approval") {
      await taskStore.awaitApproval({
        taskId: task.taskId,
        leaseToken: task.leaseToken,
        approvalRef: safeReference(result.approvalRef),
        reasonCode: safeCode(result.reasonCode, "approval_required"),
        nowMs: safeNow(now),
      });
      return { status: "awaiting_approval", taskId: task.taskId };
    }

    if (result && result.status === "completed") {
      await taskStore.complete({
        taskId: task.taskId,
        leaseToken: task.leaseToken,
        idempotencyKey: task.idempotencyKey,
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
    const attempt = task.attempt;
    const retryable = Boolean(error && error.retryable === true);

    if (retryable && attempt < maxAttempts) {
      const exponent = Math.min(attempt - 1, 30);
      const delayMs = Math.min(retryBaseMs * (2 ** exponent), retryMaxMs);
      await taskStore.retry({
        taskId: task.taskId,
        leaseToken: task.leaseToken,
        reasonCode: code,
        nextAttemptAtMs: safeNow(now) + delayMs,
        nowMs: safeNow(now),
      });
      return { status: "retry_scheduled", taskId: task.taskId, reasonCode: code };
    }

    return await failTask(taskStore, task, code, safeNow(now));
  }
}

async function failTask(taskStore, task, reasonCode, nowMs) {
  await taskStore.fail({
    taskId: task.taskId,
    leaseToken: task.leaseToken,
    reasonCode: safeCode(reasonCode, "execution_failed"),
    nowMs,
  });
  return {
    status: "failed",
    taskId: task.taskId,
    reasonCode: safeCode(reasonCode, "execution_failed"),
  };
}

function normalizeTask(value) {
  if (!value || typeof value !== "object" || Array.isArray(value)) return { ok: false };
  const required = ["taskId", "leaseToken", "idempotencyKey", "capabilityId", "capabilityVersion"];
  if (required.some((key) => !isNonEmptyString(value[key]))) return { ok: false };
  if (!Number.isSafeInteger(value.attempt) || value.attempt < 1) return { ok: false };
  if (value.payload !== undefined && (value.payload === null || typeof value.payload !== "object" || Array.isArray(value.payload))) {
    return { ok: false };
  }
  return {
    ok: true,
    taskId: value.taskId,
    leaseToken: value.leaseToken,
    idempotencyKey: value.idempotencyKey,
    capabilityId: value.capabilityId,
    capabilityVersion: value.capabilityVersion,
    attempt: value.attempt,
    payload: value.payload ?? {},
  };
}

function safeReference(value) {
  if (typeof value !== "string" || value.length > 160) return null;
  return value;
}

function safeCode(value, fallback) {
  return typeof value === "string" && SAFE_CODE.test(value) ? value : fallback;
}

function isNonEmptyString(value) {
  return typeof value === "string" && value.trim().length > 0 && value.length <= 200;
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

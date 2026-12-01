import test from "node:test";
import assert from "node:assert/strict";
import { runOne, WorkerConfigurationError } from "./worker.js";

const fixedNow = () => 1_800_000_000_000;

const makeTask = (overrides = {}) => ({
  taskId: "task-001",
  workerId: "worker-test-1",
  leaseToken: "lease-secret-reference",
  leaseExpiresAtMs: fixedNow() + 60_000,
  idempotencyKey: "idem-000000000001",
  correlationId: "correlation-001",
  capabilityId: "inventory.summary.read",
  capabilityVersion: "1",
  attempt: 1,
  payload: { period: "7d" },
  ...overrides,
});

function harness({
  task = makeTask(),
  context = { allowed: true, actorId: 7, scope: [4] },
  capabilityResult = { status: "completed", resultRef: "report-001" },
  executeError = null,
  authorize = async () => true,
} = {}) {
  const calls = {
    claim: [], complete: [], approval: [], retry: [], fail: [],
    resolve: [], authorize: [], execute: [],
  };
  const taskStore = {
    async claim(input) { calls.claim.push(input); return task; },
    async complete(input) { calls.complete.push(input); },
    async awaitApproval(input) { calls.approval.push(input); },
    async retry(input) { calls.retry.push(input); },
    async fail(input) { calls.fail.push(input); },
  };
  const erp = {
    async resolveExecutionContext(input) { calls.resolve.push(input); return context; },
  };
  const capabilities = {
    async resolve(input) {
      calls.capability = input;
      return {
        async authorize(input) { calls.authorize.push(input); return authorize(input); },
        async execute(input) {
          calls.execute.push(input);
          if (executeError) throw executeError;
          return capabilityResult;
        },
      };
    },
  };
  return { calls, taskStore, erp, capabilities };
}

const run = (h, options = {}) => runOne({
  ...h,
  workerId: "worker-test-1",
  now: fixedNow,
  ...options,
});

test("returns idle when there is no queued task", async () => {
  const h = harness({ task: null });
  assert.deepEqual(await run(h), { status: "idle" });
  assert.equal(h.calls.complete.length, 0);
});

test("re-resolves live authority and completes through a registered capability", async () => {
  const h = harness();
  const result = await run(h);
  assert.deepEqual(result, { status: "completed", taskId: "task-001" });
  assert.deepEqual(h.calls.resolve[0], {
    taskId: "task-001",
    capabilityId: "inventory.summary.read",
    idempotencyKey: "idem-000000000001",
    correlationId: "correlation-001",
  });
  assert.equal(h.calls.execute[0].executionContext.actorId, 7);
  assert.equal(h.calls.execute[0].idempotencyKey, "idem-000000000001");
  assert.equal(h.calls.complete.length, 1);
  assert.equal(h.calls.complete[0].workerId, "worker-test-1");
  assert.equal(h.calls.complete[0].correlationId, "correlation-001");
  assert.equal(h.calls.fail.length, 0);
});

test("denied live ERP authority stops before capability execution", async () => {
  const h = harness({ context: { allowed: false } });
  const result = await run(h);
  assert.equal(result.status, "failed");
  assert.equal(result.reasonCode, "actor_not_authorized");
  assert.equal(h.calls.execute.length, 0);
  assert.equal(h.calls.fail.length, 1);
  assert.equal(h.calls.fail[0].workerId, "worker-test-1");
});

test("capability-level scope denial is fail-closed", async () => {
  const h = harness({ authorize: async () => false });
  const result = await run(h);
  assert.equal(result.reasonCode, "capability_scope_denied");
  assert.equal(h.calls.execute.length, 0);
});

test("approval-required result pauses the task and cannot complete or self-approve", async () => {
  const h = harness({
    capabilityResult: { status: "awaiting_approval", approvalRef: "approval-001" },
  });
  const result = await run(h);
  assert.equal(result.status, "awaiting_approval");
  assert.equal(h.calls.approval.length, 1);
  assert.equal(h.calls.approval[0].approvalRef, "approval-001");
  assert.equal(h.calls.approval[0].workerId, "worker-test-1");
  assert.equal(h.calls.complete.length, 0);
});

test("approval wait without a valid approval reference is rejected", async () => {
  const h = harness({ capabilityResult: { status: "awaiting_approval" } });
  const result = await run(h);
  assert.equal(result.status, "failed");
  assert.equal(result.reasonCode, "invalid_capability_result");
  assert.equal(h.calls.approval.length, 0);
});

test("retryable failure schedules bounded exponential retry", async () => {
  const error = new Error("Sensitive upstream detail must not escape");
  error.code = "upstream_timeout";
  error.retryable = true;
  const h = harness({ executeError: error });
  const result = await run(h, { retryBaseMs: 2_000, retryMaxMs: 10_000 });
  assert.equal(result.status, "retry_scheduled");
  assert.equal(result.reasonCode, "upstream_timeout");
  assert.equal(h.calls.retry[0].nextAttemptAtMs, fixedNow() + 2_000);
  assert.equal(h.calls.retry[0].correlationId, "correlation-001");
  assert.equal(JSON.stringify(result).includes("Sensitive upstream"), false);
  assert.equal(h.calls.fail.length, 0);
});

test("retryable failure becomes terminal after the configured attempt limit", async () => {
  const error = new Error("temporary");
  error.code = "remote_unavailable";
  error.retryable = true;
  const h = harness({ task: makeTask({ attempt: 3 }), executeError: error });
  const result = await run(h, { maxAttempts: 3 });
  assert.equal(result.status, "failed");
  assert.equal(result.reasonCode, "remote_unavailable");
  assert.equal(h.calls.retry.length, 0);
  assert.equal(h.calls.fail.length, 1);
});

test("unknown capability is rejected without invoking an operation", async () => {
  const h = harness();
  h.capabilities.resolve = async () => null;
  const result = await run(h);
  assert.equal(result.reasonCode, "capability_not_registered");
  assert.equal(h.calls.execute.length, 0);
});

test("capability without an authorization function is rejected", async () => {
  const h = harness();
  h.capabilities.resolve = async () => ({ async execute() { return { status: "completed" }; } });
  const result = await run(h);
  assert.equal(result.reasonCode, "capability_not_registered");
  assert.equal(h.calls.execute.length, 0);
});

test("unsupported capability result is terminal", async () => {
  const h = harness({ capabilityResult: { status: "posted" } });
  const result = await run(h);
  assert.equal(result.status, "failed");
  assert.equal(result.reasonCode, "invalid_capability_result");
});

test("worker aborts a capability that exceeds its bounded execution time", async () => {
  const h = harness();
  let observedSignal;
  h.capabilities.resolve = async () => ({
    async authorize() { return true; },
    async execute({ signal }) {
      observedSignal = signal;
      return new Promise(() => {});
    },
  });
  const result = await run(h, { executionTimeoutMs: 5 });
  assert.equal(result.status, "retry_scheduled");
  assert.equal(result.reasonCode, "execution_timeout");
  assert.equal(observedSignal.aborted, true);
  assert.equal(h.calls.retry.length, 1);
});

test("rejects a claim owned by another worker", async () => {
  const h = harness({ task: makeTask({ workerId: "worker-other" }) });
  await assert.rejects(() => run(h), WorkerConfigurationError);
  assert.equal(h.calls.execute.length, 0);
});

test("rejects an expired claim lease", async () => {
  const h = harness({ task: makeTask({ leaseExpiresAtMs: fixedNow() - 1 }) });
  await assert.rejects(() => run(h), WorkerConfigurationError);
  assert.equal(h.calls.execute.length, 0);
});

test("rejects malformed task envelopes, unsafe capability IDs and oversized payloads", async () => {
  await assert.rejects(() => run(harness({ task: makeTask({ attempt: 0 }) })), WorkerConfigurationError);
  await assert.rejects(() => run(harness({ task: makeTask({ capabilityId: "../untrusted" }) })), WorkerConfigurationError);
  await assert.rejects(() => run(harness({ task: makeTask({ correlationId: "" }) })), WorkerConfigurationError);
  await assert.rejects(() => run(harness({
    task: makeTask({ payload: { documentText: "x".repeat(70_000) } }),
  })), WorkerConfigurationError);
});

test("rejects excessive leases, retries and execution-time settings", async () => {
  const h = harness();
  await assert.rejects(() => run(h, { leaseSeconds: 901 }), WorkerConfigurationError);
  await assert.rejects(() => run(h, { maxAttempts: 11 }), WorkerConfigurationError);
  await assert.rejects(() => run(h, { retryBaseMs: 20_000, retryMaxMs: 10_000 }), WorkerConfigurationError);
  await assert.rejects(() => run(h, { executionTimeoutMs: 60_000 }), WorkerConfigurationError);
});

test("rejects malformed task-store claims without attempting unsafe status changes", async () => {
  const h = harness({ task: { taskId: "task-only" } });
  await assert.rejects(() => run(h), WorkerConfigurationError);
  assert.equal(h.calls.complete.length, 0);
  assert.equal(h.calls.fail.length, 0);
});

import test from "node:test";
import assert from "node:assert/strict";
import { readFile } from "node:fs/promises";

const load = async (name) => JSON.parse(await readFile(new URL("../contracts/" + name, import.meta.url), "utf8"));

test("task request envelope requires correlation and bounded idempotency", async () => {
  const schema = await load("task-envelope.v1.json");
  assert.equal(schema.additionalProperties, false);
  assert.ok(schema.required.includes("idempotency_key"));
  assert.ok(schema.required.includes("correlation_id"));
  assert.equal(schema.properties.payload.maxProperties, 64);
});

test("claimed task binds worker identity, lease, capability version and attempt", async () => {
  const schema = await load("claimed-task.v1.json");
  assert.equal(schema.additionalProperties, false);
  for (const field of ["worker_id", "lease_token", "lease_expires_at_ms", "idempotency_key", "correlation_id", "capability_id", "capability_version", "attempt", "payload"]) {
    assert.ok(schema.required.includes(field), "required claim field: " + field);
  }
  assert.equal(schema.properties.lease_expires_at_ms.type, "integer");
  assert.equal(schema.properties.attempt.maximum, 10);
  assert.equal(schema.properties.payload.maxProperties, 64);
});

test("worker result cannot encode approval or ledger mutations", async () => {
  const schema = await load("worker-result.v1.json");
  assert.equal(schema.additionalProperties, false);
  assert.deepEqual(schema.properties.status.enum, [
    "COMPLETED", "AWAITING_APPROVAL", "RETRYABLE_FAILURE", "PERMANENT_FAILURE", "RECOVERY",
  ]);
  assert.equal(schema.properties.approver_id, undefined);
  assert.equal(schema.properties.ledger_post, undefined);
});

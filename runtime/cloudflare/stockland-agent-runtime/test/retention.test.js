import test from "node:test";
import assert from "node:assert/strict";
import {
  MAX_NONCE_PRUNE_BATCH,
  MAX_WORKFLOW_METADATA_PRUNE_BATCH,
  WORKFLOW_METADATA_RETENTION_SECONDS,
  pruneExecutionMetadata,
} from "../src/retention.js";

test("execution metadata pruning is bounded and uses the documented retention windows", async () => {
  const statements = [];
  const db = {
    prepare(sql) {
      return {
        bind(...values) {
          return {
            async run() {
              statements.push({ sql, values });
              return { meta: { changes: 0 } };
            },
          };
        },
      };
    },
  };
  const now = 1795910400;
  const result = await pruneExecutionMetadata(db, now);

  assert.equal(statements.length, 2);
  assert.match(statements[0].sql, /DELETE FROM request_nonces/);
  assert.match(statements[0].sql, /LIMIT \?/);
  assert.deepEqual(statements[0].values, [now, MAX_NONCE_PRUNE_BATCH]);
  assert.equal(MAX_NONCE_PRUNE_BATCH, 500);

  assert.match(statements[1].sql, /DELETE FROM workflow_requests/);
  assert.match(statements[1].sql, /LIMIT \?/);
  assert.deepEqual(statements[1].values, [
    now - WORKFLOW_METADATA_RETENTION_SECONDS,
    MAX_WORKFLOW_METADATA_PRUNE_BATCH,
  ]);
  assert.equal(MAX_WORKFLOW_METADATA_PRUNE_BATCH, 100);
  assert.equal(WORKFLOW_METADATA_RETENTION_SECONDS, 30 * 24 * 60 * 60);
  assert.equal(result.workflowCutoff, now - 30 * 24 * 60 * 60);
});

test("metadata pruning rejects invalid timestamps and missing database bindings", async () => {
  await assert.rejects(() => pruneExecutionMetadata(null, 1), TypeError);
  await assert.rejects(() => pruneExecutionMetadata({ prepare() {} }, Number.NaN), TypeError);
});

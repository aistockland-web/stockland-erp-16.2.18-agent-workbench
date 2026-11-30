export const MAX_NONCE_PRUNE_BATCH = 500;
export const MAX_WORKFLOW_METADATA_PRUNE_BATCH = 100;
export const WORKFLOW_METADATA_RETENTION_SECONDS = 30 * 24 * 60 * 60;

/**
 * Prunes only non-authoritative orchestration metadata.
 * The ERP remains the source of truth for any user-visible job or business result.
 */
export async function pruneExecutionMetadata(db, nowSeconds = Math.floor(Date.now() / 1000)) {
  if (!db || typeof db.prepare !== "function" || !Number.isSafeInteger(nowSeconds)) {
    throw new TypeError("A D1-compatible database and integer timestamp are required.");
  }

  const nonceResult = await db.prepare(
    "DELETE FROM request_nonces WHERE nonce IN (SELECT nonce FROM request_nonces WHERE expires_at < ? ORDER BY expires_at ASC LIMIT ?)",
  ).bind(nowSeconds, MAX_NONCE_PRUNE_BATCH).run();

  const workflowCutoff = nowSeconds - WORKFLOW_METADATA_RETENTION_SECONDS;
  const workflowResult = await db.prepare(
    "DELETE FROM workflow_requests WHERE rowid IN (SELECT rowid FROM workflow_requests WHERE updated_at < ? ORDER BY updated_at ASC LIMIT ?)",
  ).bind(workflowCutoff, MAX_WORKFLOW_METADATA_PRUNE_BATCH).run();

  return {
    noncesDeleted: Number(nonceResult.meta?.changes || 0),
    workflowMetadataDeleted: Number(workflowResult.meta?.changes || 0),
    workflowCutoff,
  };
}

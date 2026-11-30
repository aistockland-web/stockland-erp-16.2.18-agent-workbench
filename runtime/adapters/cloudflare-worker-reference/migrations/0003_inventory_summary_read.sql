-- Add the second explicitly implemented read-only operation to metadata only.
-- Preserve existing execution rows; never add ERP business records or PII.

BEGIN TRANSACTION;

CREATE TABLE workflow_requests_new (
  idempotency_key TEXT PRIMARY KEY,
  erp_job_id TEXT NOT NULL UNIQUE,
  operation TEXT NOT NULL CHECK (
    operation IN (
      'INTAKE_VALIDATE',
      'ERP_REPORT_READ',
      'ERP_INVENTORY_SUMMARY_READ',
      'RECONCILIATION_SCAN'
    )
  ),
  request_hash TEXT NOT NULL,
  workflow_instance_id TEXT NOT NULL UNIQUE,
  status TEXT NOT NULL CHECK (
    status IN (
      'ACCEPTED',
      'WAITING_FOR_ERP_BRIDGE',
      'FAILED_TO_START',
      'BRIDGE_NOT_CONFIGURED',
      'BRIDGE_AUTH_REQUIRED',
      'BRIDGE_REJECTED',
      'BRIDGE_INVALID_RESPONSE',
      'FAILED',
      'COMPLETED'
    )
  ),
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL
);

INSERT INTO workflow_requests_new (
  idempotency_key, erp_job_id, operation, request_hash,
  workflow_instance_id, status, created_at, updated_at
)
SELECT
  idempotency_key, erp_job_id, operation, request_hash,
  workflow_instance_id, status, created_at, updated_at
FROM workflow_requests;

DROP TABLE workflow_requests;
ALTER TABLE workflow_requests_new RENAME TO workflow_requests;

CREATE INDEX IF NOT EXISTS idx_workflow_requests_status_updated
  ON workflow_requests(status, updated_at);

CREATE INDEX IF NOT EXISTS idx_workflow_requests_updated_at
  ON workflow_requests(updated_at);

COMMIT;

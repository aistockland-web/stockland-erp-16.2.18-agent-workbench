-- Non-authoritative orchestration metadata only.
-- Never add Stockland sales, stock, finance, ledger, payroll or personal records here.

CREATE TABLE IF NOT EXISTS workflow_requests (
  idempotency_key TEXT PRIMARY KEY,
  erp_job_id TEXT NOT NULL UNIQUE,
  operation TEXT NOT NULL CHECK (
    operation IN ('INTAKE_VALIDATE', 'ERP_REPORT_READ', 'RECONCILIATION_SCAN')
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

CREATE INDEX IF NOT EXISTS idx_workflow_requests_status_updated
  ON workflow_requests(status, updated_at);

CREATE TABLE IF NOT EXISTS request_nonces (
  nonce TEXT PRIMARY KEY,
  expires_at INTEGER NOT NULL,
  created_at INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_request_nonces_expiry
  ON request_nonces(expires_at);

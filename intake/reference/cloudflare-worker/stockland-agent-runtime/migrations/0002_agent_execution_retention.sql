-- Index and retention support for non-authoritative execution metadata only.
-- D1 never stores Stockland business ledgers, payroll, payments or PII.

CREATE INDEX IF NOT EXISTS idx_workflow_requests_updated_at
  ON workflow_requests(updated_at);

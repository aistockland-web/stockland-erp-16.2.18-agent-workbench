# Orders, inventory ledger and accounting review — 7 Dec 2026

Scope: `Stockland_Accounting::post_journal`, balances, `create_sale` (POS), and the paths they call. Read line by line against the ERP 16.2.18 source carried in the immutable base installer.

## Verified correct
- **Journal integrity:** every line is validated (non-negative, one side only, existing account); debits must equal credits in integer minor units and be greater than zero before anything is written. Header, lines and the audit entry commit together; any failure rolls back, using a savepoint when an outer inventory transaction is open so the outer work is never committed early.
- **Idempotency:** a replay with the same source key returns the existing journal only when date and every line match exactly; a different payload under the same key is refused rather than double-posted.
- **POS sale:** day lock then location stock lock, business-day and closed-day checks, row-locked Product Master read (price, cost, variant), whole-unit rule, available-stock check including reservations, then sale row, stock ledger, five-line balanced journal (cash, sales, VAT, COGS, inventory) and audit in one transaction. An explicit repeated `sale_id` must describe the same transaction.
- **Balances:** supplier/customer balances are opening balance plus posted invoices minus posted payments, all through integer money helpers.

## Defect found and fixed
- **Concurrent identical journal post returned failure.** `stock_gl_journals` has a UNIQUE key on (source_type, source_id). Two simultaneous posts of the same source both pass the pre-check; the loser's insert fails and the function returned `false`, so a legitimate retry looked like a failed posting. The build now re-reads the winner after rollback and returns its id when it matches exactly. Guarded by a build-time anchor and a packaged-output check.

## Observations (not changed)
- A client retry of a POS sale with a repeated `sale_id` after the day has been closed returns "day already closed" rather than the stored sale. Safe (nothing double-posts) but not idempotent-looking; changing it would alter a canonical rule, so it is left for Owner decision.
- Credit notes and returns are outside `supplier_balance`/`customer_balance`; confirm with Finance whether returns should adjust these balances.

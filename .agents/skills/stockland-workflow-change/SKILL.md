# Stockland Workflow Change

Before changing a business workflow:
1. Identify business owner, user role, source service/table and exact route.
2. Record the existing state transitions and final business authority.
3. Preserve record-level and branch/location authorization.
4. Keep daily POS, Product Master import and Receiving/New Arrival separate.
5. Add positive, invalid, unauthorized, duplicate, concurrent and recovery tests.
6. Keep deterministic quantity, stock, VAT, payroll and ledger math in domain code.
7. Ensure normal ERP screens work when the agent is disabled.
8. Deliver exact diff, evidence, migration/rollback and updated documentation.

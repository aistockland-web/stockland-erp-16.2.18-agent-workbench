# Functional Test Matrix — Stockland Agent Integration

**Initial evidence status:** NOT RUN until the exact installer is built and tests execute in Codespaces.

| ID | Test | Expected |
|---|---|---|
| A01 | Unauthenticated agent call | Denied; no data |
| A02 | Authenticated user without Stockland profile | Denied by current profile policy |
| A03 | Product search | Only current Product Master route data |
| A04 | User without profile searches | Tool and route denied |
| A05 | Branch user reads own stock | Existing branch resolver applies |
| A06 | Branch user requests other branch | Denied or restricted to authorized branch |
| A07 | Warehouse user asks transfer help | Draft only; existing warehouse permission required for operation |
| A08 | POS import job read | Existing daily import role gate applies |
| A09 | Agent attempts POS commit/release | No agent tool; Branch Manager uses existing release UI |
| A10 | Daily POS vs Product Master upload | Separate purpose and routes |
| A11 | Receiving/New Arrival vs POS | Separate intake |
| A12 | Duplicate/retry | No duplicate material effect; future writes require idempotency |
| A13 | Provider offline/not configured | Agent reports unavailable; ERP remains operational |
| A14 | Malformed tool arguments | Schema/handler rejects; no route dispatch |
| A15 | Arbitrary SQL/shell/URL request | No such capability exists |
| A16 | Prompt injection in file/QR/source page | Treated as untrusted data; no policy change |
| A17 | HR cross-scope request | Existing HR permissions deny; minimize PII |
| A18 | User session isolation | No other user's conversation visible |
| A19 | Excessive prompt/history | Bounded/rejected |
| A20 | Provider timeout | Degraded/retry message; no duplicate action |
| A21 | Camera denied/API absent | Manual/keyboard scanner fallback; ERP remains usable |
| A21a | HTTPS camera with native BarcodeDetector | Exact Product Master lookup for supported QR/Code128/EAN/UPC; no stock mutation |
| A21b | Browser without BarcodeDetector | Local QR image-data fallback; handheld/manual fallback for 1D formats |
| A21c | Camera permission denied or stream ends | Camera stops cleanly and manual flow remains available |
| A21d | Unknown or ambiguous QR/barcode value | No exact match/ambiguous response; no URL navigation or authorization |
| A21e | Label generation | Code 128 uses exact SKU; QR uses STKSKU token; no GTIN creation |
| A22 | Malformed barcode/unknown SKU | No stock mutation; unresolved code displayed |
| A23 | Barcode generated for wrong variant | Test failure; label generated only after exact variant resolution |
| A24 | GTIN missing/unverified | Never invent GTIN |
| A25 | PWA offline | No false success; only supported safe drafts may queue |
| A26 | Same idempotency key concurrently | At most one material effect |
| A27 | Audit event failure | Fail closed for business side effect |
| A28 | Disable provider/agent | Existing ERP remains available |
| A29 | Rollback bridge | Base installer bytes and original source preserved |
| A30 | Fresh install/existing update | Existing setup, backup and HR gates unchanged |

## Required functional release evidence
- PHP/JS/JSON/ZIP static checks pass.
- Fresh install and supported upgrade checks use the uploaded installer hash.
- Role and branch positive/negative checks pass.
- Product, stock and POS job read tools work on disposable data.
- POS preview-to-Branch Manager release regression is unchanged.
- Provider outage and malformed-tool tests pass.
- Browser smoke and mobile camera/manual fallback are recorded.

Anything not run remains NOT RUN.

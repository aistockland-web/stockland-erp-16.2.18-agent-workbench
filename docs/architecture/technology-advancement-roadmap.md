# Stockland ERP — Technology Advancement Roadmap

## Principle
Make the ERP extensible for technology that is not known today without predicting it or reconstructing the core. Adopt mature features now, pilot emerging features and do not claim a connector is active until the full contract works.

The supplied broad blueprint spans manufacturing to consumer. Current Stockland 16.2.18 is the existing apparel retail/wholesale and inventory/finance/HR ERP—not a complete factory MES or PLM. Apply its UX/device principles only to real current workflows.

## Adopt in this integration

### Agent-native task interaction
- Contextual assistant panel in the existing ERP shell.
- Structured tool calls and JSON Schema, permission-aware discovery, source-linked results.
- Role task cards, exception lists, drafts, user review and handoff to native ERP screens.
- Server-owned task state and trace; provider changes do not change business logic.
- OpenAI Responses first; Copilot/custom providers only after a real callable API/auth contract exists.

### Camera and scanning
- Camera only after a user gesture and HTTPS secure context.
- Feature-detect Barcode Detection API; fallback to a reviewed/licensed polyfill, keyboard-wedge scanner or manual SKU search.
- Do not assume every Android browser supports the experimental/limited-availability browser API.
- Scans are untrusted data. Resolve SKU, variant and location through the ERP server. Scanning is never authorization.

### Barcode/QR generation
- Generate labels from authoritative Product Master identifiers and approved templates.
- Distinguish internal Stockland SKU/barcode from manufacturer barcode and GS1 GTIN. Never invent GTINs or overwrite verified identifiers.
- Start with label preview and browser print/PDF. Direct thermal/USB/Bluetooth printer integration is a separate tested adapter.
- Code 128 is a candidate for internal SKU labels; EAN/UPC only where the GTIN is verified.
- Choose a generation library only after maintenance, licence, security and bundle review.

### Document intelligence
XLSX/CSV daily POS, Product Master imports, Receiving/New Arrival, invoices and SOPs remain separate intake purposes. Flow: preserve/hash original → extract → map to source rows → validate → stage → reconcile → preview → authorized action. No macros. Model does not determine posting money, quantity, VAT, payroll or journal values.

### Voice, language and offline
- Text-first now; voice behind HTTPS and explicit mic permission, with short-lived server session credentials only.
- Amharic/English support with preserved source and approved legal wording; model translation is not legal approval.
- PWA offline may hold safe drafts/scans only; revalidate identity, location, stock, expiry and idempotency on replay. No offline inventory posting, payment or payroll.

## Extensible device/connector families
Camera, keyboard scanner, barcode/QR, RFID, label printer, cash drawer, payment terminal, scale, attendance device, POS API, email/messaging, storage, approved supplier/channel API, MCP and custom model services. These are adapter categories, not all currently connected. RFID/PLC/production line and factory-specific systems remain future scope.

## Platform baseline
- PHP 8.3/8.4 + existing WordPress plugin
- Existing MySQL 8 / MariaDB data store
- Existing standalone JS/PWA; no Angular migration
- Provider-neutral adapter with JSON Schema tools
- MCP only as an optional reviewed external connector
- Start with current WordPress task primitives; evaluate extra queue infrastructure only when justified by the host
- Structured traces with minimized personal data

The attached WP-03 Laravel 13/PostgreSQL 18/Redis 8.2/Angular 22 design belongs to another project and is not adopted here.

## Device safety and fallback
MediaDevices camera access requires a secure context/user permission. Barcode Detection API support is not universal. Always retain manual search and keyboard scanner support. A QR code is not a permission token. Offline queues require expiry, device revocation, conflict/replay/idempotency tests.

## Technology lifecycle
Verify official SDK/API and licence → assess maturity/security/value/cost → define adapter contract and permissions → prototype with synthetic data → test positive/negative/outage cases → owner-approved feature flag → monitor → upgrade or retire.

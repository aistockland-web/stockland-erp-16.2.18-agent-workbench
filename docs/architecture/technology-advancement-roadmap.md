# Stockland ERP — Technology Advancement Roadmap

## Principle
Make the ERP extensible for technology not known today without predicting it or reconstructing the core. Adopt mature features now, pilot emerging features, and do not claim a connector is active until the complete contract works.

The supplied broad blueprint spans manufacturing to consumer. Current Stockland 16.2.18 is the existing apparel retail/wholesale and inventory/finance/HR ERP—not a complete factory MES or PLM. Apply its UX/device principles only to real current workflows.

## Agent-native task interaction
- Contextual assistant panel in the existing ERP shell.
- Structured tool calls and JSON Schema, permission-aware discovery, source-linked results.
- Role task cards, exception lists, drafts, user review and handoff to native ERP screens.
- Server-owned task state and trace; provider changes do not change business logic.
- OpenAI Responses first; Copilot/custom providers only after a real callable API/auth contract exists.

## Camera and scanning
- Camera access requires HTTPS, a secure context, explicit user gesture and browser permission.
- Native Barcode Detection API is feature-detected for QR/Code 128/EAN/UPC formats where the browser supports them.
- Pinned local `qr@0.7.2` image-data decoder provides a QR camera fallback if native BarcodeDetector is missing. A keyboard-wedge scanner and manual SKU search remain available on every device.
- A scan is an untrusted identifier lookup only. It must exact-match an active Product Master SKU/barcode/GTIN via the existing ERP route. It never changes stock or grants access.

## Barcode/QR generation
- Current device slice bundles `jsbarcode@3.12.3` for Code 128 internal SKU labels and `qr@0.7.2` for QR SVG.
- Label payload uses `STKSKU:<exact SKU>`; QR is a lookup token, never an authorization token.
- The label is generated only after exact Product Master resolution.
- Internal Stockland SKU is distinct from manufacturer barcode and GS1 GTIN. Never invent GTINs or overwrite verified identifiers.
- Browser print/PDF is the current output. Direct thermal/USB/Bluetooth printer drivers remain a separate adapter.

## Document intelligence
XLSX/CSV daily POS, Product Master imports, Receiving/New Arrival, supplier invoices and SOPs remain separate intake purposes. Flow: preserve/hash original → extract → map to source rows → validate → stage → reconcile → preview → authorized action. No macros. The model does not determine posting money, quantity, tax, payroll or journal values.

## Voice, language and offline
- Text-first now; voice stays behind HTTPS and explicit microphone permission, with short-lived server credentials only.
- Amharic/English support must preserve the source and approved legal wording; model translation is not legal approval.
- PWA offline may hold safe drafts/scans only; revalidate identity, location, stock, expiry and idempotency on replay. No offline inventory posting, payment or payroll.

## Extensible device/connector families
Camera, keyboard scanner, barcode/QR, RFID, label printer, cash drawer, payment terminal, scale, attendance device, POS API, email/messaging, storage, approved supplier/channel API, MCP and custom model services. These are adapter categories, not all currently connected. RFID/PLC/production line and factory-specific systems remain future scope.

## Platform baseline
- Existing WordPress/PHP 8.3/8.4 plugin and current REST/domain services.
- Existing MySQL 8 / MariaDB data source.
- Existing standalone JavaScript/PWA; no Angular migration.
- Provider-neutral adapter with JSON Schema tools.
- MCP only as an optional reviewed external connector.
- Current WordPress task primitives first; extra queue infrastructure only when justified by the host.
- Structured traces with minimized personal data.

The supplied WP-03 Laravel/PostgreSQL/Redis/Angular design belongs to another project and is not adopted here.

## Device lifecycle and current status
Camera start/stop, native BarcodeDetector feature detection, QR image-data fallback, manual scanner input, exact Product Master resolution, Code 128/QR label generation and browser print are implemented in the isolated bridge. These features remain pending real mobile/browser/device acceptance; no hardware pass is claimed before the Codespace smoke test.

## Technology lifecycle
Verify official API/SDK and licence → assess maturity/security/value/cost → define adapter contract and permissions → prototype with synthetic data → test positive/negative/outage cases → owner-approved feature flag → monitor → upgrade or retire.

# Stockland ERP 16.2.18 — Agent Runtime Security and Operations

## Included runtime components

The integrated Agent runtime is part of the Stockland ERP plugin and uses the existing Stockland authority, location scope, capability contracts and native business services. The Agent layer does not replace the ERP system of record.

### Operational specialists

The baseline registry seeds five specialists: Product Master, Warehouse and Inventory, Retail and POS, Procurement and Receiving, and Management Intelligence. Each profile is restricted to registered capabilities and canonical Stockland role IDs. The Owner can preview, replace and roll back the complete v2 registry in the Agent Configuration Room.

Specialists do not receive generic database access. Daily POS release remains the assigned Branch Manager's final and sole business approval. Purchase-order actions remain expiring proposals and use the existing separation between Management submission, Owner approval and Warehouse Manager physical receipt.

### First-party automation

Stockland owns the durable MySQL job queue, claim leases, idempotency, retry/backoff and the PHP worker lifecycle. The first-party worker is optional infrastructure for background execution; request-driven ERP operations remain available. No external automation provider or external business database is required by the product.

## Personal memory controls

Personal memory is off by default and is not captured automatically.

A signed-in ERP user can enable or disable memory, explicitly save a note, delete an individual note, or delete all personal notes. The initial limits are 20 notes per user and 2,000 characters per note. The stored note body is protected with AES-256-GCM authenticated encryption using a key derived from the installation's WordPress authentication salt. If the required cryptographic functions or salt are unavailable, save/read operations fail closed.

When enabled, saved notes may be inserted into that user's assistant instructions as bounded, untrusted context. Notes cannot grant ERP permissions, override system instructions, change role or location scope, or authorize an ERP transaction. Do not save passwords, provider keys, access tokens, payroll or other confidential customer/employee/business information. Disabling memory prevents notes from being added to assistant context but does not delete them; use the delete controls to erase stored notes.

## Runtime observability

Only the Stockland Owner or WordPress platform administrator can read the Agent observability view. The event table stores request ID, user ID, specialist ID, capability ID, event type, status, duration, error code and timestamp. It does not store prompts, assistant replies, attachment contents, access tokens or provider request/response bodies. Events are automatically pruned after 90 days. The Owner view reports a 24-hour aggregate and a bounded recent-event list.

This is application-level operational telemetry, not a full distributed tracing or external metrics stack. Infrastructure metrics, PHP-FPM process telemetry, host-level alerts and long-term audit export are not provided by this component.

## MCP integration

The ERP exposes a stateless Model Context Protocol Streamable HTTP endpoint at:

/wp-json/stockland-agent/v1/mcp

It implements protocol version 2026-07-28 and supports ping, tools/list and tools/call. The caller must authenticate as a signed-in ERP user and pass the normal WordPress REST nonce and Stockland authority checks. If an Origin header is present, it must match the exact configured ERP origin. The endpoint checks protocol-version and method/name headers against the JSON-RPC request body.

MCP exposes only A0 read-only tools which the current Stockland user is authorized to use. It does not expose proposal tools, POS release, purchase-order approval, receiving, stock movement, generic SQL, or posting routes. Tool execution re-enters the same per-user ERP gateway and capability checks as the native Agent panel.

This endpoint is not a public unauthenticated MCP service. An external MCP client needs an authenticated Stockland user session and the associated REST nonce. OAuth/client registration and a separate remote-client credential lifecycle are not provided in this release.

## Private document library

The integrated document library accepts authenticated PDF, DOCX, XLSX, PPTX, ODT, TXT, Markdown, CSV, TSV, PNG, JPG and WebP uploads. The original is encrypted in authenticated AES-256-GCM records and stored outside both the WordPress installation and web document root. Search chunks are independently authenticated-encrypted before they are stored in MySQL. Documents are not placed in the public WordPress Media Library.

**A separate stable document key is required.** Configure `STOCKLAND_AGENT_DOCUMENT_KEY` as a server-side environment variable or a constant in the server's protected `wp-config.php`. It must contain at least 32 bytes of high-entropy random material. Generate a value on the server with:

```bash
php -r 'echo bin2hex(random_bytes(32)), PHP_EOL;'
```

Keep the value outside the repository, source package, browser, database and application logs. Store a protected backup with the installation's other recovery secrets. This key is deliberately independent of WordPress authentication salts, so rotating login salts does not destroy access to private documents. Do not replace or rotate the document key while documents exist unless a reviewed migration decrypts and re-encrypts all originals and indexed chunks. The library fails closed when the key is missing or shorter than 32 bytes. CI creates a fresh, synthetic key for each disposable test job; that key is not a production secret.

Indexing runs through the Stockland first-party durable PHP queue. It verifies the stored-file digest and authenticated encryption before extracting text. Office documents use bounded PHP ZIP/XML parsing; text and CSV documents use native text extraction. Searchable PDFs use Poppler `pdftotext`; image-only PDFs and image uploads require Poppler `pdftoppm` and Tesseract OCR on the ERP host. If OCR tools are unavailable, the item remains in a visible `NEEDS_OCR` or failed state and is not falsely reported as indexed. Extraction is bounded by upload size, page, chunk, output and process limits.

Search is currently bounded, permission-scoped keyword retrieval with filename/page citations. It is not vector search, embeddings or a general-purpose semantic RAG index. The Stockland Owner may explicitly share a document with another active ERP user; a recipient cannot re-share or delete the owner's document. Revoking a grant removes the recipient's list, search and download access. Download links require a valid WordPress nonce and a currently active Stockland ERP profile. Deletion removes the search chunks and grants, marks the document unavailable, and attempts to remove the encrypted original from private storage.

Request-scoped multimodal attachments remain a separate facility: those are supplied to one Agent request and are not automatically added to the durable document library.

## Provider support

The package has a provider-neutral adapter interface and a server-side allow-listed adapter factory. It contains two optional adapters: OpenAI Responses/Realtime over HTTPS with an Owner-controlled host allowlist, and a local Ollama Responses-compatible adapter restricted to loopback port 11434 and /v1/responses. Both are disabled by default. OpenAI supports the declared image/document/spreadsheet/recorded-audio/Realtime paths only when configured and enabled; Ollama supports text and optional model-dependent images only. Ollama does not enable document, spreadsheet, audio, video or Realtime functionality. The Developer Agent runner uses a separate Owner-configured HTTPS endpoint and hostname allowlist. Other provider adapters and a full in-product credential manager are not included.

## Release verification

The final integrated package is deliverable only after the current main head passes the required PHP 8.3 and PHP 8.4 matrix, source/security contracts, packaged PHP lint, fresh install and upgrade checks on MariaDB 10.11 and MySQL 8.0, rollback/integrity checks, archive CRC/hash verification and artifact publication. A pull-request build is not the final main artifact, a production deployment, or a workload-capacity certificate.

The immutable Owner reference installer remains independently preserved. Its hash and artifact identifiers are maintained in intake/SOURCE_MANIFEST.json; do not overwrite that source while refreshing the cumulative installer.

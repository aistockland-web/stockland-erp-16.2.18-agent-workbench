# Stockland multimodal assistant, replaceable agent runtime and integration design

Date: 1 December 2026  
Target product: Stockland Ethiopia ERP 16.2.18  
Status: engineering target specification; not a claim that these features are already implemented  
Change boundary: isolated additive Workbench work; certified 16.2.18 installer remains immutable.

## 1. Product decision

Stockland must have one persistent, contextual AI assistant experience available throughout the ERP. It should feel like a capable modern SaaS assistant: text conversation, voice conversation, photo/image input, document and spreadsheet attachments, audio upload, video upload/inspection, camera input, and context-aware tools. The entry point is a floating assistant launcher and expandable side panel/drawer embedded in the Stockland frontend—not a separate assistant website and not a replacement for native business screens.

The assistant is an interface and orchestration layer over the ERP. Stockland PHP domain services and MySQL/MariaDB records remain the authority. The model interprets requests, understands supplied material, searches authorized records, proposes mappings, explains exceptions and prepares drafts. The ERP validates and commits business transactions.

This design has four independently replaceable parts:

1. Assistant shell: one frontend panel, message stream, attachment tray, audio/video controls, contextual suggestions and activity cards.
2. Model/provider adapter: text, image, file, audio and real-time session support negotiated from a capability manifest; provider keys and tool execution stay server-side.
3. Agent profile registry: replaceable JSON/API configuration for named specialists; the runtime core does not depend on any one named agent or the current five seed profiles.
4. ERP capability registry: typed, versioned and allow-listed business operations implemented by the ERP. Agent JSON may select from this registry; it cannot invent a route, permission, SQL query or posting authority.

The global assistant is available without requiring five preconfigured profiles. With no named profile active, the generic Stockland assistant shell remains usable for permitted general help and the current-page actions exposed by the ERP. Specialist profiles are optional configurations, not hard-coded dependencies.

## 2. What the current source actually provides

At this revision, the source contains:
- a floating role-scoped assistant panel and text chat request;
- specialist selection from configured agent profiles;
- existing Product Master SKU/barcode/QR resolver and camera barcode path;
- optional browser label generation/print;
- a separate Daily POS CSV/XLSX preview form;
- provider configuration currently disabled, with the OpenAI Responses adapter declared for text/function-calling/structured-output and image input labelled future;
- voice still listed as a future device adapter;
- five default operational profiles in config/operational-agent-defaults.json, with the v1 schema limiting the provider to one enum and capabilities to a fixed enum list;
- a separate Owner-only Developer Agent / Agent Configuration Room with a single-agent save route.

This means the current build is a foundation, not the multimodal assistant described here. Do not claim the existing source already has general file understanding, live conversational voice, video processing, replaceable bulk agent-registry deployment or complete operational agents.

## 3. Global assistant frontend

### 3.1 One entry point in every ERP screen

Render the assistant launcher through the existing shared Stockland frontend shell/footer hook, with the panel mounted once per page. It must appear on Product Master, Purchase Orders, Receiving/New Arrivals, POS, Inventory/Warehouse, Wholesale, Finance and Management pages, subject to user authentication and feature policy.

The assistant panel should include:
- launcher, open/close, keyboard accessibility and mobile full-height drawer;
- conversation history and new-chat controls;
- current user-visible context chips: active module, active branch/warehouse and selected record reference;
- specialist selector when optional profiles are configured; a generic assistant mode when none exist;
- streamed text responses and structured action/result cards;
- attachment tray with file name, type, size, upload/parse status and remove action;
- attach-file, camera/photo, audio-record/upload, video-upload, microphone/live-voice and voice-output controls, shown only when supported and permitted;
- contextual quick actions supplied by the ERP module, not invented by the model;
- explicit preview, confirmation and final business-workflow status;
- clear provider connection/offline state and a non-AI fallback to normal ERP screens.

The assistant is never the only way to operate the ERP. If the provider is offline, POS, stock, receiving, purchasing and accounting screens continue through their native workflows.

### 3.2 Context hand-off

The frontend sends only an opaque screen/module and record reference, plus an idempotent request ID. The backend reloads the active user, current role, branch/warehouse scope and record using existing ERP authorization. Do not trust role, employee, branch, warehouse, company, price, quantity, current approval state or record data supplied by browser JavaScript or the model.

The assistant may know that the user is on a Purchase Order line or POS cart, but the server resolves the real record and allowed actions. Switching the page, branch or selected record must refresh context and re-check permission.

### 3.3 Popup layout behaviour

- Desktop: floating launcher and right-side drawer/panel; underlying ERP page remains visible.
- Tablet: flexible drawer sized to the available viewport.
- Mobile: near full-screen drawer with a compact header, scrollable messages and fixed composer/attachment controls.
- The assistant panel preserves conversation while the user navigates within authorized ERP pages, but never carries stale permissions or stale record state into a new request.
- Avoid overlaying important POS controls, scanner fields, checkout buttons or mobile navigation. Provide a compact mode and explicit close action.

## 4. Multimodal input/output contract

The frontend must not assume every model provider supports every modality. Each provider/model adapter declares capabilities; the UI offers only confirmed features. A capability can be enabled only after its adapter and tests pass.

| Modality / operation | Required Stockland capability | Required behaviour |
|---|---|---|
| Text chat | text input/output, streaming | Multi-turn conversation, source-aware answers, ERP tool calls |
| Images and photos | image input, image attachments | Understand product/label/packing-list photos; extract visible text as a suggestion; never treat visual inference as a confirmed SKU |
| Documents | PDF, DOCX, TXT, RTF and supported document formats | Parse text; PDF may require page-image handling/OCR for scanned pages |
| Spreadsheets | XLSX, XLS, CSV, TSV | Parse sheets, rows, headers and formulas safely; suggest column mappings; display row-level preview and totals before import |
| Audio file | upload, transcription and language metadata | Transcribe supported recordings, retain transcript with source/time references, summarize or extract tasks |
| Live microphone | real-time audio input/transcription | Speak to assistant with visible recording/mute/end controls and live transcript/turn state |
| Spoken assistant output | text-to-speech or speech-to-speech | Play assistant voice when enabled; allow mute, interrupt and text fallback |
| Video file | video upload plus frame/time sampling and audio transcription, or provider-native video adapter | Summarize clip with timestamped frame evidence and transcript; display what was sampled; never claim full-frame inspection if only samples were processed |
| Live camera | explicit camera permission and frame snapshots/stream | User starts/stops camera; send only supported, bounded frames; show recording/stream state |
| Barcode/QR | browser camera decoder and keyboard-wedge/manual scanner | Decode a code locally, then resolve exact Product Master identity through ERP API |

### 4.1 Provider capability negotiation

Use a versioned server-side manifest per configured provider/model. Recommended fields:
- provider ID, adapter version, model ID, enabled state and credential reference;
- text input/output, streaming, function calling and structured outputs;
- image input, document input, spreadsheet input and audio-file transcription;
- real-time audio input, speech output and audio interruption;
- video-file pipeline, native video input and live camera frames;
- maximum request bytes, supported MIME types, duration/frame/image caps, timeouts, rate/cost limits and data-retention setting.

The adapter must return a clear unsupported-modality result rather than trying an incompatible request. Model/provider changes are configuration changes plus contract tests; they must not require edits to assistant UI or Stockland business services.

### 4.2 Practical modality implementation

- Images: browser capture/upload; validate MIME and magic bytes, resize/normalise within configured limits, then use a vision-capable provider adapter. Preserve original file hash and reference. Model-reported product names and barcodes remain suggestions until exact ERP lookup confirms them.
- Documents: server-side allow-listed parsers extract text and metadata. Scanned PDF pages need an OCR path or a clear unreadable-page status. Preserve page/paragraph provenance.
- Spreadsheets: use deterministic spreadsheet parsers for canonical rows/columns and totals. Model assistance may infer header/column mappings and explain anomalies, but may not rewrite source cells invisibly or bypass row validation. Chunk large files and report counts/totals by chunk.
- Audio files: ingest through a configured transcription adapter, keep original file and transcript provenance, and make low-confidence/unknown language visible. Store only the minimum transcript required for the job.
- Live voice: prefer a low-latency WebRTC path where the chosen provider supports it. The ERP server creates short-lived session credentials; the long-lived provider secret never reaches browser JavaScript. All ERP functions and authorization remain in the backend. If real-time voice is unavailable, use a bounded record → upload → transcribe → text response → optional speech output fallback.
- Video files: use a dedicated pipeline that extracts timestamped key frames and transcribes/extracts the audio track, then asks a vision/language model to reason over those samples. If a provider offers a native video mode, enable it only through a provider-specific adapter and a capability test. The assistant must disclose sampling and unsupported codecs/durations.
- Live camera video: ask permission only after an explicit click. The user sees a live indicator and can stop immediately. Send bounded frames only where the configured adapter can accept them; do not imply that a voice-only model sees video.
- Office/ERP files: allow-list formats and size limits. Reject executable content. Treat archives as quarantined input and never automatically execute macros, scripts, embedded objects or external links. Enforce safe parsing, malware scanning where available, quotas, access checks and retention/deletion rules.

An all-files assistant means a controlled ingestion framework with supported adapters and transparent unsupported-file handling; it does not mean every arbitrary format is safely or natively understood by every model.

### 4.3 Live audio/video and browser security

Media access requires HTTPS, explicit browser permission and user-visible start/stop controls. Browser APIs can differ by device/browser; fallback to file upload or text input must remain available. Never put provider API keys in frontend code, local storage, query strings or logs. Short-lived client/session credentials are scoped and created by the server. Tool events are executed once by the designated backend; the browser cannot execute ERP capabilities directly from model output.

### 4.4 Language handling

The assistant should support a provider-declared list of languages and show the selected/detected language. For Stockland, acceptance must explicitly test English, Amharic and Afaan Oromo, including product names, SKU codes, brand names and mixed-language speech. A language appearing in a provider marketing list is not proof of acceptable accuracy for Stockland business terms; maintain a phrase test set and confidence/repair path.

## 5. Replaceable operational-agent registry — no hard-coded specialist dependency

### 5.1 Generic runtime, optional profiles

The agent runtime must start without the existing five default profiles. It needs a generic conversation/orchestration core and a capability catalog; named agents are optional JSON profiles loaded at runtime.

The current five profiles are useful as initial test fixtures. They must not become mandatory product identities, hard-coded PHP if/else branches or a dependency for opening the assistant. The target migration is to label them as development/test seeds and load them only when the Owner explicitly imports/activates that test configuration.

The canonical profile registry should be replaceable as one versioned JSON document through the Owner-only Agent Configuration Room and a protected API. It must support:
- export of current registry JSON;
- import of a replacement JSON file or API payload;
- schema and semantic validation;
- dry-run preview showing added, changed, disabled and removed profiles;
- capability-name validation against the server's registered capability catalog;
- role/location policy validation against actual ERP role definitions;
- test/simulation against synthetic fixtures;
- atomic activation with config revision/hash, actor and timestamp;
- rollback to a previous registry revision;
- disabling/removing a profile without breaking the generic assistant or business modules.

Use optimistic concurrency (ETag/revision) so an older JSON upload cannot overwrite a newer configuration. Preserve prior versions for audit/rollback. Conversation history must retain the profile ID/version used at the time, even when that profile is later disabled.

### 5.2 What the replaceable JSON may define

Allowed profile data:
- stable profile ID, display label, version and purpose;
- instructions/system prompt text with length and policy limits;
- target business domains and UI contexts;
- references to existing capability IDs;
- modality preferences supported by selected provider;
- language preferences;
- max context, timeout, tool-round and response budgets;
- memory class/retention reference;
- human hand-off and confirmation policy;
- display icon/category/help text.

Forbidden or server-owned:
- API keys, passwords or raw secrets;
- arbitrary API endpoints, PHP class names, shell commands or SQL;
- ability to add a new capability name not already registered;
- roles/branch IDs/user IDs asserted by the model;
- permission escalation, approval substitution, posting authority or audit controls;
- unrestricted knowledge source URLs and arbitrary document fetch.

The JSON profile is configuration, not executable code. Treat it as untrusted input. Codex may draft the JSON against the published schema, but the Owner import API must validate and stage it; it must never activate directly from a model or GitHub response.

### 5.3 Capabilities are not replaceable in the same way

Keep the capability registry and backend domain services under source control and automated tests. A profile may select only implemented capability IDs, but cannot create or redefine them. A new capability needs a Developer Agent engineering change, review, typed schema, server-side permission enforcement, transaction/idempotency rules and test evidence. This is how the team can replace any agent without weakening the ERP.

## 6. Shared barcode and item-resolution service

Build one reusable Stockland scanner/resolver service and use it in Product Master, Purchase Orders, Receiving/New Arrivals and POS. Do not implement different SKU parsing logic separately in each screen.

### 6.1 Scan-to-resolution pipeline

1. Scanner input arrives from keyboard-wedge scanner, camera/BarcodeDetector, QR reader or manual entry.
2. Normalise only the supported symbology/prefix; preserve the raw scan in the audit/event envelope.
3. Treat the decoded string as untrusted input.
4. Resolve exact barcode/GTIN/internal SKU alias through the canonical Product Master index.
5. Return one exact SKU/variant or a disambiguation list. Never fuzzy-select a product silently.
6. Populate the active module's product selector/line using its own domain rules.
7. The user confirms quantity/line and completes that module's normal workflow.
8. Server rechecks actor, branch/warehouse, stock/price and current record inside the business operation.

A camera scan and keyboard-wedge scan must yield the same resolver contract. Do not add a global key listener that steals scanner input from another form; focus the active screen's scan/search field or open an explicit scan overlay. Use an idempotency/correlation identifier to prevent a duplicated scan event from repeating a material action.

### 6.2 SKU sequencing

When a barcode already exists, reuse the exact existing Product Master SKU/variant. When a new Product Master item is intentionally created, the ERP server reserves the next SKU using a transaction/lock and a unique constraint. It resumes from the last committed/reserved sequence. Never compute the next SKU using browser state or client-side MAX(SKU)+1; simultaneous users could allocate the same value.

### 6.3 Behaviour by business module

| Screen / workflow | Scan/search behaviour | Must not happen |
|---|---|---|
| Product Master create/edit | Scan known barcode → find and load the existing item/variant. If no match, allow an explicit new Product Master draft and let the server reserve the next SKU after duplicate check. | No automatic duplicate item or client-generated SKU |
| Purchase Order create/edit | Supplier is selected separately at PO header. Product search/dropdown searches existing Product Master products; scan a barcode to select the exact existing SKU/variant and add a PO line. | Do not create a second Product Master item from inside the PO just because a scan is unknown |
| Receiving / New Arrival against PO | Scan product → match the existing SKU and expected PO line; record received quantity, discrepancy or damage against that line. If no match, hold an exception and route it to Product Master review. | Do not create or post an unverified product or silently change the ordered SKU |
| POS sale | Scan barcode → resolve exact SKU/variant and add it to the active cart; repeated scans increment quantity according to POS rules. Show description, variant, price and stock/availability from the ERP. | A scan does not charge payment, close a sale or post on its own |
| Import mapping | Model may suggest source column mapping and exact SKU/barcode matches, then show row-level preview and unresolved rows. | Model must not convert a guessed match into a posted inventory/sales transaction |

The purchase screen should make it easy to choose an existing Product Master item from the search dropdown. Supplier selection is a distinct field and business entity. A purchase order buys an already-created product; Receiving later accepts its physical quantity. If a genuinely new product is needed, Product Master owns that creation.

### 6.4 Transaction boundaries

- Purchase order: create/edit/approve under existing procurement permissions; does not create physical stock.
- Receiving: accepted receipt updates stock through the existing receiving transaction; it is not performed merely because a barcode was read.
- POS: scanning adds/updates cart lines; payment and sale completion follow the normal POS transaction and posting controls.
- Product Master: catalogue creation assigns identity; it does not create stock.
- Daily third-party POS import: remains upload → validate → stage → reconcile → assigned Branch Manager release → final ERP posting. This scan model does not change that flow.

## 7. Import and document-understanding pipeline

All upload types use one safe intake pipeline and then branch to module-specific validators.

1. Authenticate current user and check module/branch access.
2. Enforce extension allow-list, MIME sniffing, maximum size/page/row/duration and file count.
3. Store in a quarantined private location with random server filename, source filename metadata, SHA-256 and retention policy.
4. Run malware/file safety checks where available; reject active content/macros and unsafe archives.
5. Parse deterministically into a typed intermediate representation with source sheet/page/row/time references.
6. Ask the model to suggest meaning, mappings, classifications and anomalies where useful.
7. Validate every row against canonical Stockland records and business rules.
8. Show a review preview: matched, new/unmatched, duplicate, invalid, warning and totals.
9. Require normal role-authorized action for the destination workflow.
10. Write only through existing ERP service/transaction and record source hash, mapping version, actor, job ID, row outcomes and audit correlation.

The model never directly imports raw file rows into SQL tables. The source file is immutable; mapping changes create a new mapping version and new preview.

Keep separate job types and APIs for:
- Product Master catalogue import;
- Purchase Order supplier/product-line import if used;
- Receiving/New Arrival acceptance;
- daily third-party POS sales import.

They may share file intake, parsing, status display and mapping components. They must not share posting semantics or collapse into one generic import endpoint.

## 8. Backend and code-layer architecture

### 8.1 Frontend

Canonical source: plugin-owned JS/CSS modules in the existing bridge. Components should be small and replaceable:
- assistant-shell.js: launcher, drawer, conversation renderer and context chip;
- composer-modalities.js: text, upload, camera, audio, video, recorder controls;
- attachment-intake.js: file selection, metadata, local previews and upload status;
- voice-session.js: WebRTC/session lifecycle and recording fallback;
- agent-registry-ui.js: selector, import/export, validation and dry-run preview;
- barcode-controller.js: keyboard/camera/manual scan input and focus management;
- module-actions.js: context cards supplied by ERP module contracts.

Do not put provider secrets, business permission rules, SKU sequence logic or posting transactions in JavaScript. Build CSS for desktop, tablet and mobile, WCAG keyboard/focus states and screen readers. The standalone HTML is a generated/source-mapped prototype for developer review, not a second production frontend.

### 8.2 WordPress/PHP server

Required server services:
- assistant session/context resolver using the signed-in ERP actor;
- provider registry and adapter factory;
- short-lived realtime-session credential endpoint;
- text/file/image/audio/video intake endpoints with bounded size/time controls;
- safe parser/transcription/OCR/video-frame adapter interfaces;
- dynamic agent profile registry loader and Owner-only import/export/dry-run/activate/rollback APIs;
- capability catalog and typed function-call dispatcher;
- source/document metadata, hashes, retention and access checks;
- structured audit and request/job correlation;
- stream/session fallback handling;
- shared barcode resolver and module-specific adapters.

Keep all ERP tools in the backend. The model can request a registered function, but only the backend decides whether the authenticated actor may execute it, then calls the existing domain service. Tool calls must be bounded and idempotent.

### 8.3 Data and schema

Do not store all media bytes in WordPress option rows or public media URLs. Use private upload storage where supported; keep metadata, hash, owner, ACL, expiry and status in the database. The hosting adapter must document whether private storage outside the web root is actually possible on the selected host. If it is not possible, disable sensitive file intake or use a reviewed storage adapter; do not make the files public.

Persist separately:
- conversation/session metadata and limited transcript retention;
- attachment metadata and encrypted/private object references;
- agent registry revision and hash;
- provider profile metadata (never provider secrets);
- task/import job state and row results;
- audit correlation and capability invocation receipts.

Transaction facts stay in their domain tables. Vector/search memory is only an index over curated, ACL-filtered reference material; it is not the source for stock, prices, balances, approvals or current staff authority.

### 8.4 Provider and deployment abstraction

The current shared-host ERP must continue to operate without an external worker. Bounded PHP requests handle ordinary text/tool calls and safe small imports. Live audio uses provider-supported media transport after the server creates short-lived session credentials; long-lived media or heavy file conversion must not be processed by a long PHP request. Large imports and expensive media parsing need bounded/chunked tasks or an optional provider-neutral execution adapter.

Do not require Oracle, Cloudflare, n8n, Docker, a dedicated VM, Redis or a persistent worker for ordinary ERP operations. Any optional adapter communicates with the ERP over authenticated APIs and cannot connect directly to MySQL/MariaDB. All business transactions remain in the ERP.

## 9. One source, standalone HTML and Codex hand-off

Keep canonical frontend sources and JSON contracts in the Workbench. Provide a deterministic build target that packages the assistant UI and its demo profile JSON into a single standalone HTML prototype for review on laptop or phone.

The standalone HTML must:
- work offline in a clearly marked LOCAL MOCK MODE;
- use synthetic demo products, stock, orders and conversations only;
- allow a developer to import a replacement agent-registry JSON and switch profiles dynamically;
- include working local UI demonstrations for attach-file, image, audio, video, mic permission, camera permission, barcode resolution and context-specific PO/Receiving/POS behaviour;
- contain no live API key, real backend URL or production secret;
- not claim that a mock provider response is a live model response;
- expose a documented adapter boundary for a developer to connect the real REST/Realtime APIs later.

Codex may generate a replacement JSON registry or an OpenAPI/JSON Schema contract. The developer imports it through the Configuration Room, validates it against the exact versioned schema and server capability catalog, runs synthetic tests, reviews the diff, then activates it as a new registry revision. Codex output never deploys code or activates business permissions directly.

The build should be reproducible from source, embed the selected registry JSON, print its SHA-256 and use the exact schema version. The prototype builder is also exercised by `scripts/qa/test-assistant-prototype.py` from the normal static QA runner. Do not manually patch a generated HTML file and expect that patch to persist in the next build.

## 10. Required QA and acceptance

### Assistant and multimodal
- text streaming, conversation reset/resume and provider outage;
- upload each supported image/document/spreadsheet/audio/video format with large, malformed, mislabeled, corrupt and unsupported examples;
- row-level spreadsheet mapping, totals, formula safety, duplicate rows and parser recovery;
- PDF text and scanned-page OCR provenance;
- audio transcript, speaker/language uncertainty, speech playback, stop, mute, interrupt and permission denial;
- video sample timestamps and transcript alignment, unsupported codec/duration and frame extraction limits;
- mobile/desktop responsive drawer and real browsers with HTTPS/camera/microphone permissions;
- provider change, model capability mismatch and no-key/no-provider fallback.

### Replaceable agent registry
- zero configured agents still permits the generic assistant to load;
- import/validate/preview/activate a new JSON profile registry;
- remove/disable/replace any of the five existing test profiles without PHP changes;
- reject unknown capability IDs, roles, provider references, endpoints, secrets or unsafe fields;
- concurrent import conflict, stale revision, rollback and conversation-version traceability;
- Codex-produced config cannot create a new server route or increase role authority.

### Barcode and business workflows
- camera, keyboard-wedge and manual scan resolve to the same exact SKU/variant;
- known barcode reuse, duplicate GTIN/alias and multi-match disambiguation;
- concurrent new SKU allocation and rollback without duplicate SKU;
- Purchase Order picks existing Product Master products; supplier is selected separately;
- Receiving scan maps to expected PO line and handles unknown/damaged/over-received items;
- POS scan adds the correct variant and increments repeated scans; sale/payment/post remains a separate authorized step;
- Daily POS file import retains its separate Branch Manager-only release flow;
- every cross-branch/warehouse allow and deny case is tested.

### Device acceptance and final release gates

Source tests and a standalone prototype are not real device acceptance. Record actual scanner/camera/printer/payment device model, firmware, browser/OS, network, branch, date and test result.

The final product still requires three separate accepted gates:
1. Live model-provider activation — a real authenticated model request, modalities verified for the chosen model, safe secret/session handling, tool call path and outage tests.
2. Complete operational-agent functionality — actual business workflows on the live ERP domain services, including the new import/PO/Receiving/POS barcode cases and role/location boundaries, not just profiles or mock mode.
3. Successful real-device acceptance — physical barcode scanner/camera/microphone/speaker/printer and other selected equipment tested in the real branch environment.

Until those results are linked to the exact release artifact, label it build-verified but not finally operationally accepted.

## 11. Official provider references used to define adapter boundaries

These are implementation references for one available provider family, not a decision to hard-code Stockland to that provider:
- Responses API text/image/function-calling interface: https://developers.openai.com/api/reference/responses/overview
- File input types and processing differences: https://developers.openai.com/api/docs/guides/file-inputs
- Image input and vision: https://developers.openai.com/api/docs/guides/images-vision
- Live browser voice/WebRTC: https://developers.openai.com/api/docs/guides/voice-webrtc
- Voice-agent architectures: https://developers.openai.com/api/docs/guides/voice-agents
- Realtime transcription: https://developers.openai.com/api/docs/guides/realtime-transcription
- Recorded-file transcription: https://developers.openai.com/api/docs/guides/speech-to-text

These references establish that text/image/file, document parsing, recorded transcription and realtime voice are distinct API paths with provider/model constraints. They do not establish universal native video support; video must use a tested adapter or a controlled frame-plus-audio pipeline.

## 12. Implementation sequence

1. Keep the current PR #7 store-centred architecture and release ledger.
2. Add the standalone local mockup and replacement profile JSON/schema, visibly marked demo-only.
3. Refactor the production assistant frontend into the shared global shell and modality-aware composer without changing existing barcode/POS controls.
4. Introduce the dynamic agent registry v2 and no-profile generic fallback; migrate existing five profiles into optional test fixtures.
5. Add provider adapter interface and capability discovery; implement one real provider first, then other providers only through the same contract.
6. Add safe file/image/spreadsheet/PDF and audio ingestion with status/provenance and module-specific previews.
7. Add WebRTC live voice with server-issued short-lived credentials and backend-only ERP tool execution.
8. Add video frame/audio pipeline or provider-native video adapter after its own size, codec and security tests.
9. Build the shared barcode resolver and integrate Product Master, Purchase Order, Receiving and POS exactly as defined above.
10. Complete E2E tests, real device acceptance and release evidence before declaring final operational release.

No step in this design changes the immutable 16.2.18 installer or claims a production activation. Each implementation batch must be an isolated branch, reviewed, tested and included in a deterministic integrated upgrade.

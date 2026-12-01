# Stockland Assistant standalone prototype

This directory contains the developer-facing, single-file HTML prototype for the Stockland ERP global assistant popup.

## Open the mockup

Open `standalone.html` in a current desktop or mobile browser. It runs in **LOCAL MOCK MODE** and uses synthetic example products and business records only.

The mockup demonstrates:
- a floating assistant popup and responsive drawer;
- current ERP module and location context chips;
- a generic assistant mode with optional agent-profile import/export;
- attachment selection for images, documents, spreadsheets, audio and video;
- browser camera, microphone/recording and speech-synthesis demonstrations where supported;
- one shared barcode input and distinct Product Master, Purchase Order, Receiving and POS sample behaviour.

It does not call a live model provider, Stockland API, server, database or file parser. Selecting a file only shows local filename/type/size metadata. Recorded media remains local in the browser. Demo responses are not AI inference. Nothing in this file can create, approve or post a real Stockland transaction.

Camera and microphone access normally require HTTPS or localhost and explicit browser permission. A local `file://` open may not permit all media APIs. The text and file-selection demo remains usable without media permission.

## Build a standalone preview from source and JSON

From the repository root:

```bash
python3 scripts/build/build-assistant-standalone.py
```

This uses the empty-by-default registry at `config/agent-registry.example.json` and writes:

```text
build/stockland-assistant-standalone.html
```

To supply a Codex-generated or developer-authored replacement JSON profile registry:

```bash
python3 scripts/build/build-assistant-standalone.py \
  --registry /path/to/stockland-agent-registry.json \
  --output build/stockland-assistant-preview.html
```

The builder validates registry structure, profile IDs/versions, modality flags, text limits, likely secret patterns and every capability reference against the current `config/capabilities.json` catalogue. It outputs the HTML with the selected registry embedded and prints its SHA-256. It does not activate that registry in a live ERP.

## Configuration boundary

The replaceable registry may configure optional agent profiles. It cannot define PHP classes, arbitrary URLs, shell commands, SQL, credentials, user identities, branch identities, new routes or new permissions. The backend capability registry and domain services remain controlled source code and are not replaceable by agent JSON.

The five sample profiles in `tests/fixtures/operational-agent-seed-profiles.json` are test-only and disabled. The canonical registry example intentionally has zero profiles so the generic assistant can be tested without depending on preconfigured named agents.

## Production implementation still required

A developer must integrate the tested UI source into the existing ERP assistant shell and implement the backend services described in `docs/architecture/MULTIMODAL_ASSISTANT_AND_REPLACEABLE_AGENT_RUNTIME_2026-12-01.md`: provider capability negotiation, secure image/document/spreadsheet/audio/video intake, live audio sessions, profile registry import/diff/activate/rollback, and shared barcode resolution in the real business modules.

Do not treat this standalone prototype or its local media demos as live provider activation, operational-agent acceptance or physical-device acceptance.

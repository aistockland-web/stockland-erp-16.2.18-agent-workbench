# Agent Inbox Multimodal Acceptance Gate — 2026-12-04

## Scope

This gate applies to the existing Stockland Ethiopia ERP 16.2.18 Agent Workbench in this repository. It is not a separate product or installer.

## Changes on main

- The generic Stockland Agent runtime no longer uses a fixed seven-role allow-list. Any authenticated user whose profile passes `Stockland_Authority::assert_profile()` can resolve the generic assistant. Each tool remains independently filtered by the existing Stockland role, capability, location and action-tier checks.
- The inbox composer now accepts drag-and-drop files in addition to the attachment picker.
- Attachment cards now show image previews and native audio/video playback controls, with per-file removal. Attachments remain queued after a failed send and are cleared only after a successful response.
- The camera control now includes a live local camera preview mode. The user can capture multiple still snapshots from that preview, inspect them in the attachment tray, remove unwanted snapshots, and send the selected snapshots with a message.
- Existing recorded audio/video paths remain in place. Recorded video still uses bounded frame sampling; recorded audio/video transcription still depends on the configured provider.

## Acceptance matrix

| Capability | Implementation state | Required verification |
|---|---|---|
| File upload and document analysis | Existing path retained | Test each allow-listed file family, MIME mismatch rejection, size limits, provider response |
| Camera photo capture | Existing path retained | Test front/rear camera behavior, permission denial, image preview and send |
| Live camera preview with selectable snapshots | Added | Test on HTTPS desktop and mobile; capture several snapshots, remove one, submit remaining |
| Continuous live video streaming to the model | Not implemented / not claimed | Requires a provider adapter and transport that explicitly support live video input; current adapter reports native video unsupported |
| Audio recording and playback preview | Existing recorder plus new tray preview | Test microphone permission, supported MIME types, stop, playback, remove, resend |
| Live voice conversation | Existing WebRTC path retained | Test configured Realtime model, ephemeral session issuance, microphone permission, tool-call authorization, stop/cleanup |
| Video recording and analysis | Existing recorder plus new tray preview | Test recording, playback, frame extraction, supported audio transcription and provider analysis |
| Drag-and-drop attachments | Added | Test multi-file drop, invalid/oversized files, keyboard picker fallback |
| Recording preview, playback, removal and resubmission | Preview/removal added; retry retention retained | Test audio/video playback, remove, failed request retry, successful request clears tray |
| Mobile-responsive controls | Existing responsive panel plus new preview styles | Test narrow viewport, touch controls, camera permission prompts, scrolling |
| Permission/upload/provider indicators | Existing status and error paths retained | Verify ready/unconfigured, denied permission, upload rejection, provider failure and voice failure states |

## Role verification

Run the panel and generic assistant checks with each active Stockland role configured in the ERP authority service, including Owner, Management, Branch Manager, Sales Employee, Warehouse Employee, Warehouse Manager and Auditor, plus any additional active roles. Verify:
1. The floating panel loads on the authorized ERP shell for each role.
2. The generic assistant resolves for each active authorized profile.
3. Each role sees only its authorized capabilities and branch/location scope.
4. Restricted specialist profiles and restricted actions remain denied server-side.
5. Document ownership/sharing and conversation history remain user-scoped.

## Release gate

Do not mark this feature VERIFIED until the browser/device matrix and role matrix above pass on the installed ERP build. In particular, local camera preview plus snapshots must not be described as continuous model-side live video streaming. Current provider capability reporting must continue to show native video as unsupported until a real provider adapter and end-to-end test are delivered.

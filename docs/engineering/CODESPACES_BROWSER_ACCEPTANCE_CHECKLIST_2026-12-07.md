# Stockland ERP 16.2.18 — real-browser acceptance checklist

**Environment:** Disposable Codespaces WordPress preview on private port 8080  
**Application folder:** Existing WordPress plugin stockland-erp-app  
**Purpose:** Owner/role browser acceptance of the integrated Agent Workbench overlay  
**Data rule:** Use only synthetic QA records. Do not import production data or enter real employee, customer, payment or stock records.

## 1. Verify the build and open the app

- Confirm build/verification/codespaces-setup.json reports `integrated_agent_upgrade_installed: true` and `integrated_agent_install_smoke_test: "PASS"`. The integrated archive is built and tested by the exact CI run recorded in the release receipt; Codespaces installs that published archive and does not rebuild it.
- Record `integrated_agent_upgrade_sha256` from the Codespaces receipt and compare it byte-for-byte with the published `dist/STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip.sha256`. A mismatch means the preview is not testing the current published package.
- Record the source/master installer SHA-256 separately from the integrated-upgrade SHA-256; they identify two different archives.
- Record the exact Workbench commit from the published release receipt (`workbench_tested_commit`) and the Codespaces workflow run ID. Do not substitute the Codespaces workflow's own PR commit for the tested package commit.
- Open private forwarded port 8080, sign in with the disposable login in build/verification/wp-qa-login.txt, and open the ERP page.
- Confirm the app is running under the original stockland-erp-app plugin and displays product version 16.2.18.
- Check there are no browser console errors, broken asset requests, endless spinners or blank workspaces.

## 2. Visual, responsive and accessibility checks

Test at desktop (wide), tablet and phone viewport sizes:

- Navigation, profile menu, dashboard cards, tables, modal dialogs and reports do not overlap or clip.
- The four configured appearance choices (blue, orange, purple and leaf green) render consistently across navigation, cards, controls and charts.
- Tables, filters and action menus remain usable on narrow screens; long SKU, employee and document identifiers wrap without breaking the layout.
- Buttons, dropdowns, file inputs, confirmation dialogs and tabs work with keyboard only.
- Focus remains visible, modal focus stays inside the dialog, Escape closes the modal where supported, and focus returns to the launching control.
- Reduced-motion preference does not break transitions or hide content.
- Browser zoom at 125% and 200% keeps primary actions reachable.

## 3. Core business workflows

Use the seeded QA locations, products and synthetic users.

**Procurement and receiving:** Create a test requisition/purchase order as the authorized Management role; submit it; verify the independent Owner approval; receive stock as the authorized Warehouse Manager. Confirm quantities, status history, source reference and audit event.

**Inventory and ledger:** Verify Central Warehouse and branch stock balances before and after receipt, inter-location transfer, issue and return. Compare the visible stock card with the immutable stock-ledger movement list. Confirm a balance rebuild does not create a movement or duplicate the ledger entry.

**Orders and POS:** Keep Daily POS import, Product Master import and Receiving/New Arrival separate. Upload a synthetic Daily POS workbook, validate, stage, reconcile and release only as the assigned Branch Manager. Confirm repeated upload/release does not double-post stock, sales or GL. Separately preview/import a synthetic Product Master workbook and verify duplicate/variant handling.

**Finance and audit chain:** Review AP invoice/payment and customer invoice/payment paths using synthetic values. Confirm debits equal credits, precision is retained to two decimals, posting is idempotent, and the audit chain verifies after each transaction. A failed audit read must be shown as unverifiable, not an empty successful chain.

**HR documents and payroll:** Open the HR policy/SOP library; search, read and revise a synthetic English or Amharic document; confirm revisions are versioned and visible in the history. Review the synthetic payroll lifecycle from draft through calculation, approval and ratification, then verify payout batches, failed-recipient retry and remittance status. Do not treat synthetic payroll/tax vectors as legal settings.

## 4. Agent Workbench and universal inbox

- Open the floating inbox from an authorized ERP role; send a text prompt and confirm conversation history persists across refresh.
- Upload a synthetic PDF/DOCX/XLSX and an image; verify progress, extracted content, document citation and private access rules.
- Test voice recording and audio upload. Confirm permission prompts, transcription result, playback and stop controls.
- Test video recording and video upload with a short synthetic clip; verify the file is attached and playable through the supported UI flow.
- Test camera permission, preview, stop and release; repeat with permission denied and after revoking permission in the browser.
- Test live voice and the camera-frame path only with an explicitly configured, reachable provider. The current Realtime camera path sends time-ordered still frames through the voice session; do not interpret it as a native continuous video track.
- Test the Owner provider “Test saved connection” button with a disposable configured provider. Check success, invalid-key and unavailable-endpoint messages. Local Ollama must remain restricted to the exact loopback endpoint and must not send a cloud bearer key.
- Verify ordinary ERP roles see only their assigned specialist and permitted actions. Owner-only registry/provider/developer controls must remain unavailable to normal staff.

## 5. Queue, recovery and privacy

- Verify the Agent/automation status shows queued, running, completed and retry states without exposing document contents or secrets.
- Use the existing first-party PHP worker only in the disposable container; never point a worker at a production database during browser acceptance.
- Confirm document shares can be granted and revoked, and a revoked user loses document search/download access.
- Confirm private originals and indexed chunks are encrypted at rest and deleting a document leaves only the expected audit/tombstone record.
- Confirm the browser never displays API keys, provider tokens, private storage paths or raw PHP/database errors.

## 6. Record the result

Record the Codespaces receipt SHA, browser family/version, viewport sizes, role tested, feature tested, expected result, observed result and any reproducible console/network error. Keep screenshots from the disposable QA environment only. Do not copy real production identifiers, employee data, provider secrets or customer information into the evidence.

**Acceptance boundary:** Passing the Codespaces automation plus this manual browser checklist supports the next Owner release decision. It is not a production installation, production data migration, real payment run, statutory payroll approval, live device certification or disaster-recovery sign-off.


## 7. Owner acceptance record (complete in the disposable Codespace)

Copy this record into the release evidence before accepting the package:

| Field | Recorded value |
|---|---|
| Integrated installer filename | STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip |
| Integrated installer SHA-256 | |
| Published release receipt SHA-256 | |
| Workbench tested commit | |
| CI build run URL | |
| Codespaces validation run URL and artifact ID | |
| Codespaces disposable MariaDB version | |
| Browser name/version and OS | |
| Viewports tested (desktop/tablet/phone) | |
| ERP roles exercised | |
| Core business workflow outcomes | |
| Agent inbox, voice/audio, camera and document outcomes | |
| Provider test outcome (provider/model only; never record key) | |
| Screenshots/log links | |
| Overall result (PASS / FAIL / BLOCKED / NOT RUN) | |
| Owner and date | |

Do not mark Owner acceptance PASS until the integrated SHA in the receipt matches the published sidecar, the browser checklist has been executed in the actual Owner-opened Codespace, and every failed or blocked item is recorded.
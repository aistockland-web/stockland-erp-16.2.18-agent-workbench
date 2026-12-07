# Staging checks that need real hardware or a real provider

CI proves the software with a mock provider and Chromium's fake devices. These checks cannot run there. Do them once on a staging copy before production. Record pass/fail and the date next to each line.

## A. Real AI provider (Owner, Configuration Room)
1. Enter endpoint, model and key in the provider card; save. The key must show only as "set" with four characters.
2. Press **Test connection**. Expect "The provider accepted a harmless Responses request." A failure message names the cause (unreachable, rejected, not ready).
3. In the assistant, ask a read-only question ("how many units of SKU … are at Goro?"). Expect an answer that matches the Inventory screen.
4. Ask for a Purchase Order. Expect a confirmation proposal, not a posted PO; confirm and check the PO appears in Purchase Orders and the audit log.
5. Local Ollama only: use the default `http://127.0.0.1:11434/v1/responses`; confirm images work only if the model supports vision and documents/audio are refused with a clear message.

## B. Microphone, live voice, camera (Chrome and Safari, desktop and phone)
1. Allow the permission prompt; record 5 seconds; confirm the audio attaches and the reply references it. Deny the prompt: confirm a clear message, no crash.
2. Camera photo attaches. Live camera: confirm frames are sent, the stop button ends the feed, and the camera light turns off.
3. Live voice (only if the provider supports it): talk, interrupt, stop; confirm the microphone releases on close and on a dropped network.

## C. Barcode scanning
1. USB/Bluetooth scanner: focus the scan field, scan a real SKU; expect the exact Product Master item.
2. Phone camera scanning on a printed label (Code 128, EAN-13, QR). Test poor light and a damaged label.
3. Scan an unknown code: expect "not found", never a created product.

## D. Phone and tablet layout
1. Open the ERP on a real phone (portrait and landscape) and a tablet: the floating button stays visible above the keyboard and the notch; the panel never exceeds the screen; every ERP popup scrolls and closes.
2. Install to home screen; sign in; confirm the company name and logo are the ones set in Settings.

## E. Load on the real host
1. Run `scripts/qa/browser/load-test.js` against staging (set `STOCKLAND_QA_HTTP_BASE_URL`, user and password for a staging Owner, `STOCKLAND_LOAD_CONCURRENCY` to the expected peak users). The CI run is a regression guard on a shared runner, not a capacity number.

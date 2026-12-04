"""Source-level contracts for attachment tray and live snapshot UI behavior."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "integration/stockland-agent-bridge/assets/agent-panel.js").read_text(encoding="utf-8")
CSS = (ROOT / "integration/stockland-agent-bridge/assets/agent-panel.css").read_text(encoding="utf-8")


class AgentInboxMultimodalContracts(unittest.TestCase):
    def test_attachment_picker_and_drag_drop_are_both_available(self):
        self.assertIn('id="slAgentFiles"', JS)
        self.assertIn("dragenter", JS)
        self.assertIn("dragover", JS)
        self.assertIn("dataTransfer.files", JS)
        self.assertIn("sl-agent-drop-active", JS)
        self.assertIn(".sl-agent-form.sl-agent-drop-active", CSS)

    def test_previews_use_dom_nodes_and_revoke_object_urls(self):
        self.assertIn("document.createElement('img')", JS)
        self.assertIn("createObjectURL(file)", JS)
        self.assertIn("revokeObjectURL(url)", JS)
        self.assertIn("preview.controls = true", JS)
        self.assertNotIn("label.innerHTML", JS)
        self.assertNotIn("preview.innerHTML", JS)
        self.assertIn("label.textContent", JS)
        self.assertIn("attachmentTray.replaceChildren()", JS)

    def test_live_camera_is_local_and_snapshots_are_individually_selectable(self):
        self.assertIn('id="slAgentLiveCamera"', JS)
        self.assertIn("startCapture('live')", JS)
        self.assertIn("keepLiveCamera", JS)
        self.assertIn("addAttachment(file)", JS)
        self.assertIn("sl-agent-attachment-card-actions", JS)
        self.assertIn("sl-agent-attachment-card-head", JS)

    def test_camera_stream_and_recording_media_resources_are_released(self):
        self.assertIn("track.stop()", JS)
        self.assertIn("URL.revokeObjectURL", JS)
        self.assertIn("pagehide", JS)
        self.assertIn("attachments.splice(0, attachments.length)", JS)
        self.assertIn("if (result)", JS)
        self.assertIn("stopCamera()", JS)

    def test_mobile_attachment_tray_and_preview_constraints_exist(self):
        self.assertIn("@media(max-width:560px)", CSS)
        self.assertIn("max-height:180px", CSS)
        self.assertIn("max-height:130px", CSS)


if __name__ == "__main__":
    unittest.main(verbosity=2)

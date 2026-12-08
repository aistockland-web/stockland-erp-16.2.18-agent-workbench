"""Source-level contracts for attachment tray and live snapshot UI behavior."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "integration/stockland-agent-bridge/assets/agent-panel.js").read_text(encoding="utf-8")
CSS = (ROOT / "integration/stockland-agent-bridge/assets/agent-panel.css").read_text(encoding="utf-8")
PROVIDER = (ROOT / "integration/stockland-agent-bridge/class-stockland-agent-openai-provider.php").read_text(encoding="utf-8")
PROVIDER_CONFIG = (ROOT / "integration/stockland-agent-bridge/class-stockland-agent-provider-config.php").read_text(encoding="utf-8")


GATEWAY = (ROOT / "integration/stockland-agent-bridge/class-stockland-agent-gateway.php").read_text(encoding="utf-8")
BROWSER_E2E = (ROOT / "scripts/qa/browser/agent-assistant-e2e.js").read_text(encoding="utf-8")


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
        self.assertIn("launchCapture('live')", JS)
        self.assertIn("function launchCapture(mode)", JS)
        self.assertIn("openToolsDrawer(false);", JS)
        self.assertIn("startCapture(mode);", JS)
        self.assertIn("keepLiveCamera", JS)
        self.assertIn("addAttachment(file)", JS)
        self.assertIn("sl-agent-attachment-card-actions", JS)
        self.assertIn("sl-agent-attachment-card-head", JS)

    def test_opening_tools_drawer_closes_the_plus_menu_before_overlaying_composer(self):
        self.assertIn("const toolsMenu = root.querySelector('#slAgentToolsMenu');", JS)
        self.assertIn("if (toolsMenu) toolsMenu.open = false;", JS)

    def test_media_capture_actions_open_the_tools_drawer_before_starting_capture(self):
        start = JS.index("function launchCapture(mode)")
        end = JS.index("photoButton.addEventListener", start)
        launcher = JS[start:end]
        self.assertLess(launcher.index("openToolsDrawer(false)"), launcher.index("startCapture(mode)"))
        for mode in ("photo", "live", "audio", "video"):
            self.assertIn("launchCapture('" + mode + "')", JS)

    def test_phone_reachability_check_closes_prior_tools_drawer_before_hit_testing(self):
        start = BROWSER_E2E.index("await step('Floating inbox fits a narrow phone viewport")
        end = BROWSER_E2E.index("await step('Closing and reopening the assistant", start)
        phone_check = BROWSER_E2E[start:end]
        self.assertIn("await closeToolsDrawerIfOpen(page);", phone_check)
        self.assertLess(phone_check.index("await closeToolsDrawerIfOpen(page)"), phone_check.index("await page.setViewportSize"))

    def test_camera_stream_and_recording_media_resources_are_released(self):
        self.assertIn("track.stop()", JS)
        self.assertIn("URL.revokeObjectURL", JS)
        self.assertIn("pagehide", JS)
        self.assertIn("attachments.splice(0, attachments.length)", JS)
        self.assertIn("if (result)", JS)
        self.assertIn("stopCamera()", JS)

    def test_live_camera_control_is_provider_capability_gated(self):
        status_start = GATEWAY.index("public function status()")
        status_end = GATEWAY.index("public function capabilities()", status_start)
        status_method = GATEWAY[status_start:status_end]
        self.assertIn("'live_camera_frames' => ! empty( $declared['live_camera_frames'] )", status_method)
        self.assertIn("! empty( $declared['realtime_audio_input'] )", status_method)
        self.assertIn("! empty( $declared['speech_output'] )", status_method)
        self.assertIn("liveCameraButton.disabled = !state.available || !state.modalities || !state.modalities.live_camera_frames", JS)
        self.assertIn("Live camera streaming requires a configured Realtime image-capable provider", JS)

    def test_live_camera_frames_are_streamed_over_realtime_voice(self):
        self.assertIn("function startLiveCameraFrameStream()", JS)
        self.assertIn("type: 'input_image'", JS)
        self.assertIn("image_url: imageUrl", JS)
        self.assertIn("toBlob(resolve, 'image/jpeg', 0.55)", JS)
        self.assertIn("image/jpeg", JS)
        self.assertIn("LIVE_CAMERA_FRAME_INTERVAL_MS = 1000", JS)
        self.assertIn("LIVE_CAMERA_FRAME_MAX_FRAMES = 180", JS)
        self.assertIn("The live camera segment reached its three-minute safety limit", JS)
        self.assertIn("voiceChannel.bufferedAmount > 512 * 1024", JS)
        self.assertIn("stopLiveCameraFrameStream();", JS)
        self.assertIn("voiceChannel.addEventListener('open'", JS)
        self.assertIn("'live_camera_frames' => Stockland_Agent_Provider_Config::realtime_image_input_supported()", PROVIDER)
        self.assertIn("public static function realtime_image_input_supported()", PROVIDER_CONFIG)
        self.assertIn("'gpt-realtime-2.1'", PROVIDER_CONFIG)
        self.assertIn("'gpt-realtime-2.1-mini'", PROVIDER_CONFIG)
        self.assertIn("in_array( $model, $supported_models, true )", PROVIDER_CONFIG)
        self.assertIn("'native_video_input' => false", PROVIDER)

    def test_live_camera_stream_stops_with_voice_camera_or_page(self):
        self.assertIn("stopLiveCameraFrameStream();", JS)
        self.assertIn("if (voiceActive) stopLiveVoice();", JS)
        self.assertIn("if (captureStream) releaseCaptureStream();", JS)
        self.assertIn("window.addEventListener('pagehide'", JS)
        self.assertIn("liveCameraFrameGeneration += 1;", JS)
        self.assertIn("let liveCameraFrameRequested = false;", JS)
        self.assertIn("liveCameraFrameRequested = false;", JS)
        self.assertIn("generation !== liveCameraFrameGeneration && liveCameraFrameRequested &&", JS)

    def test_voice_tools_remain_bound_to_the_authorized_session_agent(self):
        self.assertIn("let voiceAgentId = '';", JS)
        self.assertIn("const requestedAgentId = agentSelect.value || 'stockland_general_runtime';", JS)
        self.assertIn("agentSelect.disabled = true;", JS)
        self.assertIn("body: JSON.stringify({ agent_id: requestedAgentId, sdp: localSdp })", JS)
        self.assertIn("session.answer_sdp", JS)
        self.assertNotIn("session.ephemeral_key", JS)
        self.assertIn("voiceAgentId = String(session.agent_id || requestedAgentId);", JS)
        self.assertIn("agent_id: voiceAgentId || 'stockland_general_runtime'", JS)
        self.assertIn("voiceAgentId = '';", JS)
        self.assertIn("agentSelect.disabled = agentSelect.options.length < 2;", JS)


    def test_recorded_audio_requires_server_provider_transcription(self):
        self.assertIn("launchCapture('audio')", JS)
        self.assertIn("function launchCapture(mode)", JS)
        self.assertIn("openToolsDrawer(false);", JS)
        self.assertIn("startCapture(mode);", JS)
        self.assertIn("MediaRecorder", JS)
        self.assertIn("audio_file_transcription", PROVIDER)
        self.assertIn("audio/transcriptions", PROVIDER_CONFIG)
        self.assertIn("Stockland_Agent_Provider_Config::remote_post", PROVIDER)

    def test_mobile_attachment_tray_and_preview_constraints_exist(self):
        self.assertIn("@media(max-width:560px)", CSS)
        self.assertIn("max-height:180px", CSS)
        self.assertIn("max-height:130px", CSS)

    def test_floating_panel_has_escape_semantics_and_releases_capture(self):
        self.assertIn("'Escape' === event.key", JS)
        self.assertIn("if (cameraStream) stopCamera();", JS)
        self.assertIn('role="dialog"', JS)

    def test_floating_panel_respects_mobile_safe_areas_and_viewport(self):
        self.assertIn("env(safe-area-inset-bottom", CSS)
        self.assertIn("100dvh", CSS)
        self.assertIn("sl-agent-message-meta", CSS)


if __name__ == "__main__":
    unittest.main(verbosity=2)

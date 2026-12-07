"""Regression contracts for Stockland's recorded-audio and live WebRTC paths."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


def source(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


class AgentRealtimeVoiceContracts(unittest.TestCase):
    def test_owner_can_configure_encrypted_multimodal_provider(self):
        admin = source("integration/stockland-agent-bridge/class-stockland-developer-agent-admin.php")
        ui = source("integration/stockland-agent-bridge/assets/admin-agent.js")
        config = source("integration/stockland-agent-bridge/class-stockland-agent-provider-config.php")
        self.assertIn("/configuration/runtime-provider", admin)
        self.assertIn("save_runtime_provider_configuration", admin)
        self.assertIn("test_runtime_provider_connection", admin)
        self.assertIn("Stockland_Agent_Provider_Config::save_settings", admin)
        self.assertIn("slAgentRuntimeProviderApiKey", admin)
        self.assertIn("data_handling_acknowledged", ui)
        self.assertIn("runtimeProviderTestUrl", ui)
        self.assertIn("openssl_encrypt", config)
        self.assertIn("api_key_sealed", config)

    def test_recorded_audio_is_enabled_only_when_server_transcription_is_ready(self):
        gateway = source("integration/stockland-agent-bridge/class-stockland-agent-gateway.php")
        provider = source("integration/stockland-agent-bridge/class-stockland-agent-openai-provider.php")
        config = source("integration/stockland-agent-bridge/class-stockland-agent-provider-config.php")
        panel = source("integration/stockland-agent-bridge/assets/agent-panel.js")
        self.assertIn("'audio_file_transcription' => '' !== Stockland_Agent_Provider_Config::transcription_endpoint()", provider)
        self.assertIn("public static function transcription_endpoint()", config)
        self.assertIn("audio_file_transcription", gateway)
        self.assertIn("audioButton.disabled = !state.available || !state.modalities || !state.modalities.recorded_audio", panel)
        self.assertIn("MediaRecorder", panel)
        self.assertIn("addAttachment(file)", panel)
        self.assertIn("Stockland_Agent_Provider_Config::remote_post", provider)

    def test_live_voice_sdp_stays_inside_erp_server(self):
        gateway = source("integration/stockland-agent-bridge/class-stockland-agent-gateway.php")
        provider = source("integration/stockland-agent-bridge/class-stockland-agent-openai-provider.php")
        config = source("integration/stockland-agent-bridge/class-stockland-agent-provider-config.php")
        panel = source("integration/stockland-agent-bridge/assets/agent-panel.js")
        interface = source("integration/stockland-agent-bridge/class-stockland-agent-provider-interface.php")
        self.assertIn("'sdp' => array( 'type' => 'string', 'required' => true, 'maxLength' => 50000 )", gateway)
        self.assertIn("create_realtime_session( $this->tools_for_agent( $agent ), $this->instructions( $agent ), $offer_sdp )", gateway)
        self.assertIn("Stockland_Agent_Provider_Config::remote_post", provider)
        self.assertIn("/v1/realtime/calls", config)
        self.assertIn("answer_sdp", gateway)
        self.assertIn("public function create_realtime_session( $tools, $instructions, $offer_sdp = '' )", interface)
        self.assertIn("body: JSON.stringify({ agent_id: requestedAgentId, sdp: localSdp })", panel)
        self.assertNotIn("session.ephemeral_key", panel)
        self.assertIn("waitForIceGatheringComplete", panel)

    def test_remote_provider_http_is_redirect_and_ssrf_restricted(self):
        config = source("integration/stockland-agent-bridge/class-stockland-agent-provider-config.php")
        self.assertIn("$args['redirection'] = 0;", config)
        self.assertIn("$args['reject_unsafe_urls'] = true;", config)
        self.assertIn("$url = self::safe_endpoint( $url )", config)
        self.assertIn("wp_safe_remote_post( $url, $args )", config)

    def test_browser_e2e_covers_recorded_audio_and_live_webrtc(self):
        browser = source("scripts/qa/browser/agent-assistant-e2e.js")
        runner = source("scripts/qa/run-disposable-wordpress-agent-install.sh")
        integration = source("scripts/qa/test-agent-realtime-voice-integration.php")
        panel = source("integration/stockland-agent-bridge/assets/agent-panel.js")
        self.assertIn("Recorded audio is captured, uploaded, transcribed and sent to the model", browser)
        self.assertIn("the live camera did not deliver at least three sequential JPEG frames", browser)
        self.assertIn("return frames.length >= 3", browser)
        self.assertIn("finalFrameCount !== stoppedFrameCount", browser)
        self.assertIn("Live voice completes a browser WebRTC handshake", browser)
        self.assertIn("window.__stocklandQaRealtimeDataChannel = event.channel", browser)
        self.assertIn("window.__stocklandQaCaptureStreams = []", browser)
        self.assertIn("track.kind === 'audio' && track.readyState === 'live'", browser)
        self.assertIn("track.kind === 'video' && track.readyState === 'live'", browser)
        self.assertIn("QA forced Realtime provider error.", browser)
        self.assertIn("tracks.every(track => track.readyState === 'ended')", browser)
        self.assertIn("function terminateLiveVoice(message)", panel)
        self.assertIn("terminateLiveVoice(message);", panel)
        self.assertIn("terminateLiveVoice(error.message || 'Live voice could not connect.')", panel)
        self.assertIn("Voice error · microphone and camera stopped", panel)
        self.assertIn("stockland-qa-provider-mock.php", runner)
        self.assertIn("test-agent-realtime-voice-integration.php", runner)
        self.assertIn("provider credential does not appear in the REST response", integration)


if __name__ == "__main__":
    unittest.main(verbosity=2)

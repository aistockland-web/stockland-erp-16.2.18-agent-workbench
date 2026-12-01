#!/usr/bin/env python3
"""Validate the standalone assistant prototype and replaceable config examples."""
from __future__ import annotations
import json
import re
import subprocess
import sys
import tempfile
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
errors: list[str] = []

def require(condition: bool, message: str) -> None:
    if condition:
        print("PASS", message)
    else:
        print("FAIL", message)
        errors.append(message)

def load_json(path: str):
    try:
        return json.loads((ROOT / path).read_text(encoding="utf-8"))
    except Exception as exc:
        require(False, f"{path} parses as JSON ({exc})")
        return {}

agent_schema = load_json("config/agent-registry.v2.schema.json")
agent_example = load_json("config/agent-registry.example.json")
provider_schema = load_json("config/provider-capability-manifest.schema.json")
provider_example = load_json("config/provider-capability-manifest.example.json")
fixtures = load_json("tests/fixtures/operational-agent-seed-profiles.json")
capabilities = load_json("config/capabilities.json")

require(agent_schema.get("properties", {}).get("schema_version", {}).get("const") == "2.0.0",
        "replaceable agent registry has a versioned v2 schema")
require(agent_schema.get("additionalProperties") is False,
        "agent registry rejects unknown executable/configuration properties")
require(agent_schema.get("properties", {}).get("profiles", {}).get("items", {}).get("additionalProperties") is False,
        "individual agent profiles reject unrecognised fields")
require(agent_example.get("schema_version") == "2.0.0" and agent_example.get("profiles") == [],
        "canonical example registry is empty by default")
require(set(agent_example) <= set(agent_schema.get("properties", {})),
        "empty example registry uses only schema-approved root properties")

cap_names = {item.get("name") for item in capabilities.get("capabilities", [])}
fixture_profiles = fixtures.get("profiles", [])
fixture_ids = [item.get("id") for item in fixture_profiles]
require("TEST FIXTURE ONLY" in fixtures.get("description", ""),
        "preconfigured specialist profiles are clearly isolated as test fixtures")
require(len(fixture_ids) == len(set(fixture_ids)),
        "test fixture profile IDs are unique")
require(all(item.get("enabled") is False for item in fixture_profiles),
        "test fixture agent profiles are disabled by default")
require(all(set(item.get("capability_ids", [])) <= cap_names for item in fixture_profiles),
        "test fixture profiles reference only existing ERP capability IDs")

provider_caps = provider_schema.get("properties", {}).get("capabilities", {}).get("properties", {})
require("native_video_input" in provider_caps and "realtime_audio_input" in provider_caps and "image_input" in provider_caps,
        "provider manifest independently describes image, audio and video support")
require(provider_example.get("enabled") is False,
        "provider example cannot activate a model provider by default")
require(provider_example.get("credential_reference") and "sk-" not in str(provider_example.get("credential_reference")),
        "provider example stores a secret reference, never a secret value")

html_path = ROOT / "prototypes/stockland-assistant/standalone.html"
html = html_path.read_text(encoding="utf-8")

class MarkupProbe(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.ids = set()
        self.script_attrs = []
    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if attrs.get("id"):
            self.ids.add(attrs["id"])
        if tag.lower() == "script":
            self.script_attrs.append(attrs)

probe = MarkupProbe()
probe.feed(html)
probe.close()
required_ids = {
    "launcher", "assistantPanel", "screenContext", "locationContext", "agentSelect",
    "importRegistry", "exportRegistry", "fileAny", "fileImage", "fileAudio", "fileVideo",
    "recordVoice", "openCamera", "recordVideo", "resolveScan", "messages", "sendMessage"
}
require(required_ids <= probe.ids, "standalone assistant contains the global popup, modality controls and scanner workflow")
require("LOCAL DEMO" in html and "no API key" in html and "no network request" in html,
        "prototype is visibly marked local/mock and makes no live-provider claim")
require("getUserMedia" in html and "MediaRecorder" in html and "speechSynthesis" in html,
        "prototype includes explicit camera, recording and browser speech demonstrations")
require("DEMO-STK-001" in html and "purchase_order" in html and "receiving" in html and "pos" in html,
        "prototype covers the three barcode destinations and module contexts")
script_blocks = re.findall(r"<script([^>]*)>(.*?)</script\s*>", html, flags=re.I | re.S)
inline_scripts = []
for attrs, contents in script_blocks:
    if "application/json" in attrs.lower():
        continue
    if contents.strip():
        inline_scripts.append(contents)
require(bool(inline_scripts), "standalone HTML contains its own inline JavaScript")
combined_js = "\n".join(inline_scripts)
require(not re.search(r"\bfetch\s*\(|XMLHttpRequest|WebSocket\s*\(", combined_js),
        "local mockup does not make network or provider calls")
require("STOCKLAND_AGENT_API_KEY" not in html and "Authorization" not in html,
        "standalone prototype contains no provider credential or auth header")

if inline_scripts:
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".js", delete=False) as handle:
        handle.write(combined_js)
        temp_name = handle.name
    result = subprocess.run(["node", "--check", temp_name], text=True, capture_output=True)
    require(result.returncode == 0, "standalone assistant JavaScript passes node --check")
    if result.returncode:
        print(result.stdout)
        print(result.stderr)
    Path(temp_name).unlink(missing_ok=True)

builder_path = ROOT / "scripts/build/build-assistant-standalone.py"
with tempfile.TemporaryDirectory(prefix="stockland-assistant-build-") as tmp:
    tmp_path = Path(tmp)
    for label, registry_path, expected_profiles in (
        ("empty registry", ROOT / "config/agent-registry.example.json", 0),
        ("optional test profiles", ROOT / "tests/fixtures/operational-agent-seed-profiles.json", 5),
    ):
        output_path = tmp_path / (label.replace(" ", "-") + ".html")
        result = subprocess.run(
            [sys.executable, str(builder_path), "--registry", str(registry_path), "--output", str(output_path)],
            text=True, capture_output=True
        )
        require(result.returncode == 0 and output_path.is_file(), f"standalone builder succeeds with {label}")
        if result.returncode != 0:
            print(result.stdout)
            print(result.stderr)
        if result.returncode == 0 and output_path.is_file():
            built = output_path.read_text(encoding="utf-8")
            match = re.search(r'<script id="initialRegistry" type="application/json">(.*?)</script>', built, flags=re.S)
            try:
                built_registry = json.loads(match.group(1)) if match else {}
                require(len(built_registry.get("profiles", [])) == expected_profiles,
                        f"standalone builder embeds the selected {label}")
            except Exception as exc:
                require(False, f"built registry JSON parses ({exc})")

if errors:
    raise SystemExit(f"ASSISTANT PROTOTYPE CONTRACT FAILED: {len(errors)}")
print("STOCKLAND ASSISTANT PROTOTYPE AND REPLACEABLE CONFIG PASS")

#!/usr/bin/env python3
"""Build a self-contained Stockland assistant HTML preview with a replaceable JSON registry."""
from __future__ import annotations
import argparse
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HTML_SOURCE = ROOT / "prototypes/stockland-assistant/standalone.html"
DEFAULT_REGISTRY = ROOT / "config/agent-registry.example.json"
CAPABILITY_FILE = ROOT / "config/capabilities.json"
SCHEMA_VERSION = "2.0.0"
ROOT_KEYS = {"schema_version", "registry_id", "revision", "profiles", "description"}
PROFILE_REQUIRED = {
    "id", "version", "display_name", "purpose", "domains", "instructions",
    "capability_ids", "provider_profile_ref", "modalities", "memory_policy"
}
PROFILE_OPTIONAL = {
    "languages", "context_policy", "human_handoff", "enabled",
    "role_allowlist", "module_contexts", "scope_policy"
}
ID_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,63}$")
SECRET_RE = re.compile(r"(?:sk-[A-Za-z0-9_-]{20,}|-----BEGIN [A-Z ]*PRIVATE KEY-----)", re.I)


def fail(message: str) -> None:
    raise SystemExit("ERROR: " + message)


def load_registry(path: Path) -> dict:
    try:
        registry = json.loads(path.read_text(encoding="utf-8"))
        capabilities = json.loads(CAPABILITY_FILE.read_text(encoding="utf-8"))
    except Exception as exc:
        fail(f"could not parse source/config JSON: {exc}")

    if not isinstance(registry, dict) or set(registry) - ROOT_KEYS:
        fail("registry root contains unsupported properties")
    if registry.get("schema_version") != SCHEMA_VERSION:
        fail(f"registry schema_version must be {SCHEMA_VERSION}")
    if not isinstance(registry.get("registry_id"), str) or not ID_RE.fullmatch(registry["registry_id"]):
        fail("registry_id is invalid")
    if not isinstance(registry.get("revision"), int) or registry["revision"] < 0:
        fail("registry revision must be a non-negative integer")
    if not isinstance(registry.get("profiles"), list):
        fail("profiles must be an array")

    known_caps = {item.get("name") for item in capabilities.get("capabilities", [])}
    seen = set()
    for profile in registry["profiles"]:
        if not isinstance(profile, dict):
            fail("each profile must be an object")
        if set(profile) - (PROFILE_REQUIRED | PROFILE_OPTIONAL):
            fail("profile contains unsupported properties")
        missing = PROFILE_REQUIRED - set(profile)
        if missing:
            fail("profile is missing required properties: " + ", ".join(sorted(missing)))
        if not isinstance(profile["id"], str) or not ID_RE.fullmatch(profile["id"]):
            fail("profile ID is invalid")
        if profile["id"] in seen:
            fail("profile IDs must be unique")
        seen.add(profile["id"])
        if not isinstance(profile["version"], str) or not re.fullmatch(r"\d+\.\d+\.\d+", profile["version"]):
            fail("profile version must use semantic version format")
        if not isinstance(profile["display_name"], str) or not profile["display_name"].strip():
            fail("profile display_name must be non-empty")
        if not isinstance(profile["purpose"], str) or not isinstance(profile["instructions"], str):
            fail("profile purpose and instructions must be strings")
        if len(profile["display_name"]) > 80 or len(profile["purpose"]) > 1200 or len(profile["instructions"]) > 12000:
            fail("profile text exceeds configured limits")
        if SECRET_RE.search(profile["instructions"] + profile["purpose"]):
            fail("possible secret detected in profile text")
        if not isinstance(profile["domains"], list) or not isinstance(profile["capability_ids"], list):
            fail("domains and capability_ids must be arrays")
        if not set(profile["capability_ids"]) <= known_caps:
            unknown = sorted(set(profile["capability_ids"]) - known_caps)
            fail("profile references unregistered capabilities: " + ", ".join(unknown))
        if profile["provider_profile_ref"] is not None and not isinstance(profile["provider_profile_ref"], str):
            fail("provider_profile_ref must be a provider-profile ID or null")
        if profile["memory_policy"] not in {"none", "short_conversation", "approved_knowledge_only"}:
            fail("profile memory_policy is unsupported")
        modalities = profile["modalities"]
        if not isinstance(modalities, dict):
            fail("profile modalities must be an object")
        if set(modalities) - {
            "text", "image_input", "document_input", "spreadsheet_input",
            "audio_upload", "realtime_audio", "speech_output", "video_upload",
            "live_camera_frames"
        }:
            fail("profile declares an unknown modality")
        if any(not isinstance(value, bool) for value in modalities.values()):
            fail("modality flags must be booleans")
        if "enabled" in profile and not isinstance(profile["enabled"], bool):
            fail("enabled must be a boolean")
    return registry


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY,
                        help="replacement JSON registry (default: empty example registry)")
    parser.add_argument("--output", type=Path,
                        default=ROOT / "build/stockland-assistant-standalone.html")
    args = parser.parse_args()

    if not HTML_SOURCE.is_file():
        fail("standalone HTML source is missing")
    registry = load_registry(args.registry)
    source = HTML_SOURCE.read_text(encoding="utf-8")
    marker = re.compile(
        r'(<script id="initialRegistry" type="application/json">)(.*?)(</script>)',
        flags=re.S
    )
    safe_json = json.dumps(registry, ensure_ascii=False, separators=(",", ":"))
    safe_json = safe_json.replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e")
    output, count = marker.subn(lambda match: match.group(1) + safe_json + match.group(3), source, count=1)
    if count != 1:
        fail("HTML template does not contain exactly one initialRegistry marker")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(output, encoding="utf-8", newline="\n")
    digest = hashlib.sha256(args.output.read_bytes()).hexdigest()
    print("STANDALONE ASSISTANT HTML BUILT")
    print("registry:", args.registry.relative_to(ROOT) if args.registry.is_relative_to(ROOT) else args.registry)
    print("output:", args.output)
    print("profiles:", len(registry["profiles"]))
    print("sha256:", digest)


if __name__ == "__main__":
    main()

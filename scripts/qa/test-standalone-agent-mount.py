#!/usr/bin/env python3
"""Regression tests for mounting the floating agent in the standalone ERP document."""
from __future__ import annotations

import importlib.util
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILDER_PATH = ROOT / "scripts/build/build-integrated-agent-upgrade.py"
SPEC = importlib.util.spec_from_file_location("stockland_integrated_builder_mount_test", BUILDER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Cannot load the integrated installer builder.")
BUILDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUILDER)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> None:
    old_csp = (
        'header( "Content-Security-Policy: default-src \'self\'; img-src \'self\' data: blob:; '
        'style-src \'self\' \'unsafe-inline\'; script-src \'self\' \'nonce-" . self::csp_nonce() . '
        '"\'; font-src \'self\' data:; connect-src \'self\'; frame-ancestors \'self\'; '
        'base-uri \'self\'; form-action \'self\';" );'
    )
    head = (
        '<title><?php echo esc_html( Stockland_Brand::product_name() ); ?></title>\n</head>'
    )
    footer = (
        '<script src="<?php echo esc_url( self::asset_url( \'assets/pwa.js\' ) ); ?>" defer></script>\n</body>'
    )
    with tempfile.TemporaryDirectory(prefix="stockland-standalone-agent-") as temp:
        frontend = Path(temp) / "class-stockland-frontend.php"
        frontend.write_text(
            "<?php\n" + old_csp + "\n" + head + "\n" + footer + "\n",
            encoding="utf-8",
        )
        result = BUILDER.apply_standalone_agent_mount(frontend)
        require(result["status"] == "PASS", "standalone agent mount reports PASS")
        require(result["head_mount"] == "INSERTED_FOR_AUTHENTICATED_SESSIONS", "head CSS hook is inserted")
        require(result["footer_mount"] == "INSERTED_AFTER_ERP_APP_AND_PWA_SCRIPTS", "config and scripts mount after app/PWA")
        require(result["realtime_csp"] == "DYNAMIC_EXACT_VALIDATED_HTTPS_HOST", "Realtime CSP uses validated HTTPS host")
        patched = frontend.read_text(encoding="utf-8")
        require(patched.count("stockland_agent_standalone_head") == 1, "head hook appears exactly once")
        require(patched.count("stockland_agent_standalone_footer") == 1, "footer hook appears exactly once")
        require(patched.count("$agent_connect_source = \"'self'\";") == 1, "CSP uses a self-only default")
        require("Stockland_Agent_Provider_Config::realtime_ready()" in patched, "CSP is conditional on configured Realtime")
        require("Stockland_Agent_Provider_Config::realtime_calls_endpoint()" in patched, "CSP uses the server-validated calls endpoint")
        require("https://' . $agent_realtime_host" in patched, "only the exact endpoint origin is added")
        require("https: *" not in patched and "https://*" not in patched, "no wildcard external origin is permitted")

        second = BUILDER.apply_standalone_agent_mount(frontend)
        require(second["status"] == "PASS" and second["idempotent"], "re-running the builder is idempotent")
        require(frontend.read_text(encoding="utf-8") == patched, "idempotent build does not duplicate or alter hooks")

    print("PASS: standalone floating-agent mount, nonce hooks, constrained Realtime CSP and idempotency")


if __name__ == "__main__":
    main()

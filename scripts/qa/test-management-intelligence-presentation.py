#!/usr/bin/env python3
"""Regression tests for the scoped 16.2.18 Management Intelligence UI patch."""
from __future__ import annotations

import importlib.util
import json
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILDER_PATH = ROOT / "scripts/build/build-integrated-agent-upgrade.py"
SPEC = importlib.util.spec_from_file_location("stockland_integrated_builder", BUILDER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Cannot load the integrated upgrade builder.")
BUILDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUILDER)

def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)

def main() -> None:
    module_names = [
        "01-foundation.css", "02-shell-navigation.css",
        "03-content-data-components.css", "04-overlays-workflows.css",
        "05-responsive-layout.css", "06-operational-guards.css",
        "07-dashboard-operations.css", "08-reporting-worksheet.css",
        "09-command-center-theme.css", "10-bootstrap-desktop-search.css",
        "11-operational-workflows.css", "12-hr-payroll-lifecycle.css",
        "13-enterprise-saas-system.css", "14-table-holders-legacy-colors.css",
    ]
    with tempfile.TemporaryDirectory(prefix="stockland-mi-css-") as temp:
        root = Path(temp)
        assets = root / "assets"
        css_root = assets / "css"
        css_root.mkdir(parents=True)
        (css_root / "modules.json").write_text(json.dumps({
            "release": "16.2.18",
            "modules": module_names,
        }), encoding="utf-8")
        for name in module_names:
            (css_root / name).write_text("/* fixture " + name + " */\n.fixture-" + name[:2] + "{display:block}\n", encoding="utf-8")
        (assets / "app.css").write_text("stale", encoding="utf-8")
        (assets / "app.min.css").write_text("stale", encoding="utf-8")

        receipt = BUILDER.apply_management_intelligence_presentation(root)
        require(receipt["status"] == "PASS", "presentation patch returns PASS")
        require(receipt["scope"] == "presentation_only", "patch is explicitly presentation-only")
        module = (css_root / "14-table-holders-legacy-colors.css").read_text(encoding="utf-8")
        require(module.count(receipt["marker"]) == 1, "scoped CSS marker is emitted exactly once")
        for selector in (
            ".sl-management-intelligence .sl-dashboard-workspace-grid",
            ".sl-management-intelligence .sl-dashboard-chart-grid",
            ".sl-management-intelligence .sl-dashboard-quick-grid",
            ".sl-management-intelligence #slDashboardTransactions .sl-responsive-cards",
            "@media(max-width:1199.98px)",
            "@media(max-width:767px)",
            "@media(max-width:390px)",
        ):
            require(selector in module, "responsive selector/override exists: " + selector)

        expected_css = "\n\n".join(
            (css_root / name).read_text(encoding="utf-8").strip()
            for name in module_names
        ) + "\n"
        actual_css = (assets / "app.css").read_text(encoding="utf-8")
        actual_min = (assets / "app.min.css").read_text(encoding="utf-8")
        require(actual_css == expected_css, "app.css is rebuilt from all 14 ordered source modules")
        require(actual_min == BUILDER.normalize_css(expected_css), "app.min.css matches deterministic normalizer")
        require("sl-dashboard-quick-grid{grid-template-columns:minmax(0,1fr)" in actual_min,
                "narrow decision queue is emitted in compiled minified CSS")
        require("sl-dashboard-quick-grid{grid-template-columns:repeat(2,minmax(0,1fr))}" in actual_min,
                "intermediate viewport gets a two-column decision queue")
        require("#stockland-app .sl-management-intelligence .sl-dashboard-quick-grid{grid-template-columns:minmax(0,1fr);padding:10px}" in actual_min,
                "phone viewport gets a single-column decision queue with contained padding")

        failed = False
        try:
            BUILDER.apply_management_intelligence_presentation(root)
        except BUILDER.BuildError:
            failed = True
        require(failed, "reapplying the patch fails closed instead of duplicating CSS")
    print("MANAGEMENT INTELLIGENCE PRESENTATION TESTS PASS")

if __name__ == "__main__":
    main()

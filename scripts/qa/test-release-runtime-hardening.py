#!/usr/bin/env python3
"""Regression tests for additive ERP branch-scope and frontend syntax hardening."""
from __future__ import annotations

import importlib.util
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BUILDER_PATH = ROOT / "scripts/build/build-integrated-agent-upgrade.py"
SPEC = importlib.util.spec_from_file_location("stockland_integrated_builder", BUILDER_PATH)
if SPEC is None or SPEC.loader is None:
    raise RuntimeError("Cannot load the integrated installer builder.")
BUILDER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BUILDER)


def require(condition: bool, message: str) -> None:
    if not condition:
        raise AssertionError(message)


def main() -> None:
    with tempfile.TemporaryDirectory(prefix="stockland-runtime-hardening-") as temp:
        root = Path(temp)
        for relative in ("includes/rest", "assets"):
            (root / relative).mkdir(parents=True, exist_ok=True)
        (root / "includes/class-stockland-roles.php").write_text(
            "if ( in_array( $profile['role'], array( 'owner', 'management', 'auditor' ), true ) "
            "|| user_can( $wp_user_id, 'stockland_view_all_branches' ) ) {", encoding="utf-8")
        (root / "includes/rest/class-rest-controller.php").write_text(
            "if ( current_user_can( 'stockland_view_all_branches' ) ) {", encoding="utf-8")
        (root / "includes/rest/class-rest-app.php").write_text(
            ("if ( current_user_can( 'stockland_view_all_branches' ) ) {\n" * 13)
            + ("if ( Stockland_Authority::company_scope() ) {\n" * 3), encoding="utf-8")
        (root / "includes/rest/class-rest-transfers.php").write_text(
            ("if ( current_user_can( 'stockland_view_all_branches' ) ) {\n" * 3)
            + "if ( Stockland_Authority::company_scope() ) {\n", encoding="utf-8")
        (root / "includes/rest/class-rest-sales.php").write_text(
            "if ( current_user_can( 'stockland_view_all_branches' ) ) {", encoding="utf-8")
        cli = (
            "\t\t * <job_id>\n\t\t * : Staged import job id.\n\t\t *\n"
            "\t\t * --user=<id>\n"
            "\t\t * : ERP user acting as the releasing authority (Branch Manager for Daily POS, Management for Product Master).\n"
            "\t\t *\n\t\t * [--type=<type>]\n"
            "Usage: wp stockland import-commit <job_id> --user=<id>\n"
        )
        (root / "includes/class-stockland-cli.php").write_text(cli, encoding="utf-8")

        broken_expr = chr(36) + "{esc(state.boot.settings.business_name||'Company logo')}"
        broken_line = (
            "const logo1 = '<img src=\"'+logo+'\" alt=\"" + broken_expr + "\">';\n"
            "const logo2 = '<img src=\"'+logo+'\" alt=\"" + broken_expr + "\">';\n"
            "const logo3 = '<img src=\"'+logo+'\" alt=\"" + broken_expr + "\">';\n"
        )
        (root / "assets/app.js").write_text(broken_line, encoding="utf-8")

        result = BUILDER.apply_release_scope_and_frontend_hardening(root)
        require(result["status"] == "PASS", "hardening helper returns PASS")
        require(result["branch_scope_files"]["includes/rest/class-rest-app.php"] == 13,
                "all 13 ERP app company-scope fallbacks are patched")
        require(result["branch_scope_files"]["includes/rest/class-rest-transfers.php"] == 3,
                "all 3 transfer company-scope fallbacks are patched")
        require((root / "includes/rest/class-rest-app.php").read_text(encoding="utf-8").count("Stockland_Authority::company_scope()") == 16,
                "3 pre-existing + 13 converted ERP app checks are retained")
        require((root / "includes/rest/class-rest-transfers.php").read_text(encoding="utf-8").count("Stockland_Authority::company_scope()") == 4,
                "1 pre-existing + 3 converted transfer checks are retained")
        for relative in ("includes/rest/class-rest-controller.php", "includes/rest/class-rest-app.php",
                         "includes/rest/class-rest-transfers.php", "includes/rest/class-rest-sales.php"):
            source = (root / relative).read_text(encoding="utf-8")
            require("current_user_can( 'stockland_view_all_branches' )" not in source,
                    "REST branch scope no longer trusts broad WordPress capability in " + relative)
        roles = (root / "includes/class-stockland-roles.php").read_text(encoding="utf-8")
        require("user_can( $wp_user_id, 'stockland_view_all_branches' )" not in roles,
                "shared branch visibility no longer trusts broad WordPress capability")
        cli_after = (root / "includes/class-stockland-cli.php").read_text(encoding="utf-8")
        require("\t\t * --user=<id>\n" not in cli_after, "duplicate command-specific WP-CLI option documentation is removed")
        require("Usage: wp stockland import-commit <job_id> --user=<id>" in cli_after,
                "global WP-CLI --user usage remains documented")
        app_after = (root / "assets/app.js").read_text(encoding="utf-8")
        require(broken_expr not in app_after, "broken logo interpolation is removed")
        require(app_after.count("||'Company logo')+'\">") == 3,
                "all three company-logo alt expressions use valid concatenation")
        second = BUILDER.apply_release_scope_and_frontend_hardening(root)
        require(second["status"] == "PASS", "re-running the patch is safe and idempotent")

    print("ERP BRANCH SCOPE AND FRONTEND HARDENING TESTS PASS")


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""Static regression contract for the isolated Agent Workbench Codespaces setup."""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
errors: list[str] = []


def check(condition: bool, message: str) -> None:
    if not condition:
        errors.append(message)


devcontainer = json.loads((ROOT / ".devcontainer/devcontainer.json").read_text())
compose = (ROOT / ".devcontainer/docker-compose.yml").read_text()
dockerfile = (ROOT / ".devcontainer/Dockerfile").read_text()
host_init = (ROOT / ".devcontainer/initialize-host.sh").read_text()
bootstrap = (ROOT / "scripts/qa/bootstrap-codespace.sh").read_text()
source = json.loads((ROOT / "config/codespaces-source.json").read_text())
gitignore = (ROOT / ".gitignore").read_text()
for php_guard in (
    ROOT / "scripts/qa/complete-baseline-disposable.php",
    ROOT / "scripts/qa/verify-baseline-disposable.php",
):
    text = php_guard.read_text()
    check("STOCKLAND_CODESPACES_COMPOSE" in text, f"{php_guard.name} recognizes isolated Codespaces mode")
    check("stockland_qa" in text and "db:3306" in text, f"{php_guard.name} requires the expected Codespaces DB identity")
    check("$expected_db !== DB_NAME" in text, f"{php_guard.name} enforces the environment-specific database name")

check(devcontainer["workspaceFolder"] == "/workspaces/stockland-erp-16.2.18-agent-workbench", "Codespaces opens the Agent Workbench folder")
check(devcontainer["postCreateCommand"] == "bash scripts/qa/bootstrap-codespace.sh", "Codespaces runs the dedicated verified bootstrap")
check(devcontainer["portsAttributes"]["8080"]["visibility"] == "private", "WordPress preview is private")
check("hostRequirements" not in devcontainer, "Codespaces does not impose a fixed CPU or memory profile")
check("stockland_db_data:/var/lib/mysql" in compose, "MariaDB data uses a Docker-managed named volume")
check("stockland_wordpress_data:/var/www/html" in compose, "WordPress data uses a Docker-managed named volume")
check("../runtime/" not in compose, "Compose does not bind persistent DB or WP data into the repository")
check("STOCKLAND_QA_DB_PASSWORD:?Run .devcontainer/initialize-host.sh first" in compose, "database password is supplied through local ignored environment")
check("stockland_qa_local_only" not in compose and "root_qa_local_only" not in compose, "Compose contains no fixed database passwords")
check("wordpress:php8.3-apache" in compose and "mariadb:10.11" in compose, "local QA uses WordPress PHP 8.3 and MariaDB 10.11")
check("STOCKLAND_AGENT_BRIDGE_SECRET" in compose, "the disposable WordPress runtime receives its generated bridge secret")
check("docker-php-ext-install" in dockerfile and "mysqli" in dockerfile and "pdo_mysql" in dockerfile, "PHP database extensions are installed")
check("secrets.token_urlsafe" in host_init and "chmod(path, 0o600)" in host_init, "local credentials are random and permission restricted")
check('"STOCKLAND_QA_WP_ADMIN_USER"' in host_init and "STOCKLAND_QA_WP_ADMIN_USER" in bootstrap, "isolated QA admin username is initialized for the host bootstrap")
check(".env" in gitignore and "/build/" in gitignore, "environment values and generated build receipts are gitignored")
verifier = (ROOT / "scripts/qa/verify-codespaces-installer.py").read_text()
check("verify-codespaces-installer.py" in bootstrap and "config/source-package.json" in verifier, "bootstrap verifies the same immutable package identity as the integrated installer builder")
check("curl" not in bootstrap and "download_url" not in bootstrap, "Codespaces reads the committed in-repository ZIP and has no separate source download")
check("build-integrated-agent-upgrade.py" in bootstrap, "Codespaces builds the integrated Agent Workbench overlay from the active immutable input")
check("--source-repository-branch main" in bootstrap and "--source-repository-commit" in bootstrap and "--expected-sha256" in bootstrap, "Codespaces build pins source SHA, storing commit and main input branch")
check("STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip" in bootstrap and 'plugin install "$WPCLI_INTEGRATED_ZIP" --force --activate' in bootstrap, "Codespaces installs the generated integrated upgrade over stockland-erp-app")
for test_name in (
    "verify-agent-plugin-install.php",
    "test-agent-role-e2e.php",
    "test-agent-registry-v2-integration.php",
    "test-server-automation-queue-integration.php",
    "test-agent-conversation-store-integration.php",
    "test-agent-memory-mcp-observability-integration.php",
    "test-agent-document-library-integration.php",
    "test-agent-provider-settings-integration.php",
):
    check(test_name in bootstrap, f"Codespaces runs integrated Agent acceptance: {test_name}")
check('"integrated_agent_upgrade_built": True' in bootstrap and '"integrated_upgrade_installed_and_agent_tests_passed": True' in bootstrap, "Codespaces receipt records integrated build, installation and Agent test evidence")
check("STOCKLAND_QA_AGENT_DOCUMENT_KEY" in host_init and "STOCKLAND_AGENT_DOCUMENT_KEY" in compose, "isolated document tests receive a per-Codespace encryption key")
check("private-document-storage-init:" in compose and "service_completed_successfully" in compose, "private document storage is initialized before PHP/WordPress services start")
check("stockland_private_documents:/var/lib/stockland-private-documents" in compose, "private document files use a persistent volume outside the web root")
check("STOCKLAND_AGENT_DOCUMENT_DIR: /var/lib/stockland-private-documents" in compose, "WordPress and WP-CLI use the same private document storage path")
check("TLSVersion.TLSv1_2" in (ROOT / "scripts/developer-agent/run_task.py").read_text(encoding="utf-8"), "Developer Agent outbound HTTPS requires TLS 1.2 or newer")

check("STOCKLAND_CODESPACES_COMPOSE" in bootstrap and 'label=com.stockland.agent-workbench=16.2.18-codespaces-qa' in bootstrap, "Codespaces bootstrap reuses the Dev Container stack instead of starting a duplicate project")
check(source["application_version"] == "16.2.18", "preview source remains ERP product version 16.2.18")
package = json.loads((ROOT / "config/source-package.json").read_text())
check(source["source_repository"] == "aistockland-web/stockland-erp-16.2.18-agent-workbench", "Codespaces uses the active Agent Workbench repository as source of truth")
check(source["source_branch"] == "main", "immutable installer is pinned to its owning main branch")
check(source["source_commit"] == "d895285921900a25b4999da78c1d27ef80f4bd3b", "preview source is bound to the commit that stores the immutable active installer")
check(source["installer_path"] == package["repository_path"], "Codespaces and integrated builder use the exact same in-repository installer path")
check(source["sha256"] == package["expected_sha256"] and source["size_bytes"] == package["recorded_size_bytes"], "Codespaces and integrated builder share the same immutable installer SHA and size")
check("download_url" not in source and "release_url" not in source, "Codespaces requires no historical repository or external release download")
check(re.fullmatch(r"[0-9a-f]{64}", source["sha256"]) is not None, "preview installer pin is a full SHA-256")
check(source["size_bytes"] == 2334839 and source["manifest_file_count"] == 128, "in-repository immutable installer size and manifest file count are pinned")
check('STOCKLAND_DISPOSABLE_SITE: "yes"' in compose and 'STOCKLAND_CODESPACES_COMPOSE: "yes"' in compose, "Codespaces WP-CLI QA is explicitly marked disposable")

if errors:
    print(f"CODESPACES WORKBENCH CONTRACT FAILED: {len(errors)}")
    for error in errors:
        print("- " + error)
    raise SystemExit(1)
print("CODESPACES WORKBENCH CONTRACT PASS")

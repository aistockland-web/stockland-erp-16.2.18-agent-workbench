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
source = json.loads((ROOT / "config/source-package.json").read_text())
gitignore = (ROOT / ".gitignore").read_text()
workflow = (ROOT / ".github/workflows/codespaces-config.yml").read_text()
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
check("hostRequirements" not in devcontainer, "Codespaces does not request a fixed CPU/memory profile")
check("stockland_db_data:/var/lib/mysql" in compose, "MariaDB data uses a Docker-managed named volume")
check("stockland_wordpress_data:/var/www/html" in compose, "WordPress data uses a Docker-managed named volume")
workspace_service_match = re.search(r"(?ms)^  workspace:\n(.*?)(?=^  [A-Za-z0-9_-]+:\n|^volumes:)", compose)
sandbox_service_match = re.search(r"(?ms)^  sandbox:\n(.*?)(?=^  [A-Za-z0-9_-]+:\n|^volumes:)", compose)
workspace_service = workspace_service_match.group(1) if workspace_service_match else ""
sandbox_service = sandbox_service_match.group(1) if sandbox_service_match else ""
check("mem_limit" not in workspace_service and "cpus:" not in workspace_service and "deploy:" not in workspace_service, "interactive workspace does not request fixed resource profile")
check(bool(sandbox_service), "Compose has an explicit isolated sandbox service")
for marker, message in (("read_only: true", "sandbox root is read-only"), ("cap_drop: [ALL]", "sandbox drops all Linux capabilities"), ("no-new-privileges:true", "sandbox prevents privilege gain"), ("mem_limit: 2g", "sandbox memory is capped"), ("cpus: 1.5", "sandbox CPU is capped"), ("pids_limit: 128", "sandbox process count is capped"), ("network_mode: none", "local sandbox has no network"), ('user: "10001:10001"', "sandbox uses its dedicated non-root identity")):
    check(marker in sandbox_service, message)
check("volumes:" not in sandbox_service and "/var/run/docker.sock" not in sandbox_service, "sandbox has no persistent or host-mounted volumes or Docker socket")
check("Sandbox.Dockerfile" in (ROOT / "scripts/qa/run-codespaces-sandbox-smoke.sh").read_text() or 'subprocess.check_output(["docker", "inspect", cid]' in (ROOT / "scripts/qa/run-codespaces-sandbox-smoke.sh").read_text(), "sandbox smoke script inspects real Docker runtime")
check("../runtime/" not in compose, "Compose does not bind persistent DB or WP data into the repository")
check("STOCKLAND_QA_DB_PASSWORD:?Run .devcontainer/initialize-host.sh first" in compose, "database password is supplied through local ignored environment")
check("stockland_qa_local_only" not in compose and "root_qa_local_only" not in compose, "Compose contains no fixed database passwords")
check("wordpress:php8.3-apache" in compose and "mariadb:10.11" in compose, "local QA uses WordPress PHP 8.3 and MariaDB 10.11")
check("STOCKLAND_AGENT_BRIDGE_SECRET" in compose, "the disposable WordPress runtime receives its generated bridge secret")
check("docker-php-ext-install" in dockerfile and "mysqli" in dockerfile and "pdo_mysql" in dockerfile, "PHP database extensions are installed")
check("secrets.token_urlsafe" in host_init and "chmod(path, 0o600)" in host_init, "local credentials are random and permission restricted")
check('"STOCKLAND_QA_WP_ADMIN_USER"' in host_init and "STOCKLAND_QA_WP_ADMIN_USER" in bootstrap, "isolated QA admin username is initialized for the host bootstrap")
check(".env" in gitignore and "/build/" in gitignore, "environment values and generated build receipts are gitignored")
check("verify-codespaces-installer.py" in bootstrap, "bootstrap verifies exact package bytes and embedded manifest")
check('OVERLAY_NAME="STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip"' in bootstrap, "Codespaces installs the integrated 16.2.18 candidate")
check('--output "build/integrated-output"' in bootstrap and 'scripts/build/build-integrated-agent-upgrade.py' in bootstrap, "Codespaces builds the preview overlay using the canonical integrated builder")
check('"integrated_agent_upgrade_built": True' in bootstrap, "Codespaces receipt records that the tested integrated upgrade is built in this workspace")
check('"mcp_protocol_validation"' in bootstrap and '"exact_anchor_build_validation"' in bootstrap, "Codespaces verifies exact-anchor and packaged MCP builder receipts before install")
check('"$ROOT/dist/$OVERLAY_NAME"' not in bootstrap and '"$ROOT/build/integrated-output/$OVERLAY_NAME"' in bootstrap, "Codespaces installs fresh builder output rather than stale committed dist ZIP")
check("sha256sum -c" in bootstrap and 'wpq plugin install "$WPCLI_OVERLAY_ZIP" --force --activate' in bootstrap, "Codespaces verifies the fresh integrated package checksum before installing it")
check("verify-agent-plugin-install.php" in bootstrap and '"integrated_agent_upgrade_installed": True' in bootstrap, "Codespaces verifies the installed five-agent runtime and records its acceptance")
check("STOCKLAND_CODESPACES_COMPOSE" in bootstrap and 'label=com.stockland.agent-workbench=16.2.18-codespaces-qa' in bootstrap, "Codespaces bootstrap reuses the Dev Container stack instead of starting a duplicate project")
check(source["target_plugin_version"] == "16.2.18", "Codespaces uses the active ERP 16.2.18 source package")
check(source["input_repository"] == "aistockland-web/stockland-erp-16.2.18-agent-workbench", "Codespaces source belongs to the exact Agent Workbench repository")
check(source["input_branch"] == "main" and source["immutable_source"] is True, "Codespaces source is the immutable main-branch installer")
check(source["repository_path"] == "installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip", "Codespaces source path is the in-repository master installer")
check(re.fullmatch(r"[0-9a-f]{64}", source["expected_sha256"]) is not None, "preview installer pin is a full SHA-256")
check(source["recorded_size_bytes"] == 2334839, "preview installer byte size is pinned")
check("codespaces-source.json" not in bootstrap and "download_url" not in source, "Codespaces has no legacy external installer download")
check('cd "$ROOT/$(dirname "$REPOSITORY_SOURCE_INSTALLER")"' in bootstrap, "source sidecar is checked from its own installer directory")
check("cd installer" in workflow and "sha256sum -c STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip.sha256" in workflow, "Codespaces CI checks the source sidecar from the installer directory")
check('SOURCE_ZIP="$ROOT/$REPOSITORY_SOURCE_INSTALLER"' in bootstrap and 'WPCLI_ZIP="/workbench/$REPOSITORY_SOURCE_INSTALLER"' in bootstrap, "base installer is mounted directly from the checked-out repository")
check('STOCKLAND_DISPOSABLE_SITE: "yes"' in compose and 'STOCKLAND_CODESPACES_COMPOSE: "yes"' in compose, "Codespaces WP-CLI QA is explicitly marked disposable")

check((ROOT / "scripts/qa/materialize-codespaces-app.py").is_file(), "clean app-folder materializer is present")
check("materialize-codespaces-app.py" in bootstrap, "Codespaces bootstrap materializes the generated app folder")
check('git fetch origin main' in bootstrap and 'git switch main' in bootstrap and 'git pull --ff-only origin main' in bootstrap, "interactive Codespaces updates to main without discarding workspace changes")
check("--require-main" in bootstrap and "STOCKLAND_CODESPACES_CI" in bootstrap, "interactive app generation is restricted to main while CI may test detached refs")
check("app/.stockland-generated-app.json" in (ROOT / "docs/engineering/CODESPACES_CLEAN_APP_FOLDER.md").read_text(), "clean app-folder provenance is documented")
check("\n/app/\n" in gitignore, "generated app folder is excluded from the repository checkout")

if errors:
    print(f"CODESPACES WORKBENCH CONTRACT FAILED: {len(errors)}")
    for error in errors:
        print("- " + error)
    raise SystemExit(1)
print("CODESPACES WORKBENCH CONTRACT PASS")

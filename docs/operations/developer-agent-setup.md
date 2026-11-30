# Admin Developer Agent — Connection Setup

## Purpose
The Developer Agent is accessed from **Stockland Admin → Stockland Agents → Developer Agent**. The Admin page accepts a plain-language feature request and optional API/OpenAPI/JSON specification. The execution engine is an isolated GitHub Actions runner in this repository; it does not run inside the production WordPress process.

## Required server environment
Set these values in the WordPress server environment or wp-config.php. Never put them in the database, browser JavaScript, repository files or a task specification.

```php
define( 'STOCKLAND_DEVELOPER_GITHUB_TOKEN', getenv( 'STOCKLAND_DEVELOPER_GITHUB_TOKEN' ) );
define( 'STOCKLAND_DEVELOPER_CALLBACK_SECRET', getenv( 'STOCKLAND_DEVELOPER_CALLBACK_SECRET' ) );
```

The GitHub token must be a fine-grained token limited to this repository, with **Actions: read and write** and repository metadata read. The token is used only by the WordPress server to dispatch the fixed developer workflow. It is not passed to the language model or browser.

## Required repository configuration
Under repository Settings → Secrets and variables → Actions, add:

**Secrets**
- `STOCKLAND_DEVELOPER_OPENAI_API_KEY`: API key for the selected model provider.
- `STOCKLAND_DEVELOPER_CALLBACK_SECRET`: random high-entropy value identical to the server-side callback secret.
- `STOCKLAND_ERP_SOURCE_ARTIFACT_READ_TOKEN`: read-only token that can download artifact `14764621822` from `aistockland-web/Erp-version-16.1.89`. The workflow uses it only to retrieve and hash-check the immutable Owner installer; it is never supplied to the model or browser.

**Variable**
- `STOCKLAND_DEVELOPER_MODEL`: an API model ID enabled for the configured API account.

Set the repository Actions workflow permission to allow the workflow's declared `contents: write` and `pull-requests: write` permissions. The workflow creates a task branch from `upgrade/stockland-erp-16.2.18-integrated-agent-installer-2026-11-30` and opens a PR back into that same upgrade branch. It does not write to the production ERP or access its database.

## Activation checks
1. The dispatch workflow must exist on the repository default branch for GitHub workflow_dispatch. This feature branch does not make it available on the default branch; until the workflow is included there, the Admin Developer Agent must remain reported as not connected.
2. Confirm the workbench branch contains the same workflow, runner source, Admin component and build overlay.
3. Configure the WordPress environment variables and Actions secrets/variable.
4. Open the Admin Developer Agent page and confirm its status reports the runner connected.
5. Confirm the read-only source-artifact token can retrieve artifact `14764621822`; the workflow must verify both the outer and inner SHA-256 values and refuse the old `de7b` and `7164` package copies.
6. Submit a harmless documentation-only task and verify callback authentication, branch creation, integrated 16.2.18 build, artifact checksum and PR creation.
7. Only after an actual task has passed the complete workflow should the Developer Agent be considered connected. The first Admin release integration still requires an explicit package installation/release action and post-upgrade health verification.

## Current boundary
The runner performs source inspection and bounded editing in an isolated task branch, fixed QA commands and an integrated build from the exact Owner artifact. It publishes STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip with a new manifest, SBOM, receipt and checksum, then opens a PR for review. It does not install a package into a live ERP automatically. Production data, production shell access and production secrets are not exposed to the runner. The OpenAI model API key is a separately billed provider service; GitHub Actions runner usage does not make model inference free. A verified package must go through the existing Stockland upgrade/backup/rollback process.

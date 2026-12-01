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

## Two execution paths

- **Local Codex CLI (recommended engineering path):** use a private, trusted local development workstation or private development VM (not Codespaces and not the production ERP host). Sign in to Codex CLI with the same ChatGPT account, then use `scripts/codex/run-task.sh`. This uses the account's Codex allowance and usage limits; it does not require an API key or copy OAuth credentials into GitHub.
- **Admin-dispatched GitHub Actions model runner:** the in-product Developer Agent's remote workflow uses a server-side model API credential (`STOCKLAND_DEVELOPER_OPENAI_API_KEY`) plus a callback secret. That API path is separate from ChatGPT-account sign-in and may incur API usage charges. It is optional; it is not the Free Codex path.

## Required repository configuration
Under repository Settings → Secrets and variables → Actions, add:

**Secrets**
- `STOCKLAND_DEVELOPER_OPENAI_API_KEY`: API key for the selected model provider.
- `STOCKLAND_DEVELOPER_CALLBACK_SECRET`: random high-entropy value identical to the server-side callback secret.


**Variable**
- `STOCKLAND_DEVELOPER_MODEL`: an API model ID enabled for the configured API account.

Set the repository Actions workflow permission to allow the workflow's declared `contents: write` and `pull-requests: write` permissions. The workflow creates an isolated task branch from `feature/stockland-agent-runtime-completion-2026-12-01` and opens a PR back into that integration branch. It does not write to the production ERP or access its database.

## Activation checks
1. The dispatch workflow must exist on the repository default branch for GitHub workflow_dispatch. This feature branch does not make it available on the default branch; until the workflow is included there, the Admin Developer Agent must remain reported as not connected.
2. Confirm the workbench branch contains the same workflow, runner source, Admin component and build overlay.
3. Configure the WordPress environment variables and Actions secrets/variable.
4. Open the Admin Developer Agent page and confirm its status reports the runner connected.
5. Confirm the in-repository Master Installer matches the pinned SHA-256 `22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6`; no cross-repository artifact token is required for builds.
6. For the local Codex path, use a private local development workstation, run `codex login` and `codex login status`, then complete a harmless documentation task with `scripts/codex/run-task.sh`. Do not use Codespaces or a production host.
7. For the optional Actions runner, submit a harmless documentation task and verify callback authentication, isolated branch creation, integrated 16.2.18 build, artifact checksum and PR creation. This path remains disconnected until its server-side model and callback secrets are configured.
8. The Admin release integration still requires a verified artifact and post-upgrade health verification.

## Current boundary
The runner performs source inspection and bounded editing in an isolated task branch, fixed QA commands and an integrated build from the exact Owner artifact. It publishes STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip with a new manifest, SBOM, receipt and checksum, then opens a PR for review. It does not install a package into a live ERP automatically. Production data, production shell access and production secrets are not exposed to the runner. The OpenAI model API key is a separately billed provider service; GitHub Actions runner usage does not make model inference free. A verified package must go through the existing Stockland upgrade/backup/rollback process.

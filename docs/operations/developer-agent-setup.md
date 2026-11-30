# Admin Developer Agent — Connection Setup

## Purpose
The Developer Agent is accessed from **Stockland Admin → Stockland Agents → Developer Agent**. The Admin page accepts a plain-language feature request and optional API/OpenAPI/JSON specification. The execution engine is an isolated GitHub Actions runner in this repository; it does not run inside the production WordPress process.

## Required server environment
Set these values in the WordPress server environment or wp-config.php. Never put them in the database, browser JavaScript, repository files or a task specification.

```php
define( 'STOCKLAND_DEVELOPER_GITHUB_TOKEN', getenv( 'STOCKLAND_DEVELOPER_GITHUB_TOKEN' ) );
define( 'STOCKLAND_DEVELOPER_CALLBACK_SECRET', getenv( 'STOCKLAND_DEVELOPER_CALLBACK_SECRET' ) );
```

The GitHub token must be a fine-grained token limited to this private repository, with **Actions: read and write** and repository metadata read. The token is used only by the WordPress server to dispatch the fixed developer workflow. It is not passed to the language model or browser.

## Required repository configuration
Under repository Settings → Secrets and variables → Actions, add:

**Secrets**
- `STOCKLAND_DEVELOPER_OPENAI_API_KEY`: API key for the selected model provider.
- `STOCKLAND_DEVELOPER_CALLBACK_SECRET`: random high-entropy value identical to the server-side callback secret.

**Variable**
- `STOCKLAND_DEVELOPER_MODEL`: an API model ID enabled for the configured API account.

Set the repository Actions workflow permission to allow the workflow's declared `contents: write` and `pull-requests: write` permissions. The workflow creates a task branch and opens a PR into `work/agent-native-integration`; it does not write to the production ERP or access its database.

## Activation checks
1. Commit the dispatch workflow to the repository default branch as well as the integration branch (GitHub requires the workflow file to exist on the default branch for workflow_dispatch).
2. Confirm the workbench branch contains the same workflow, runner source, Admin component and build overlay.
3. Configure the WordPress environment variables and Actions secrets/variable.
4. Open the Admin Developer Agent page and confirm its status reports the runner connected.
5. Submit a harmless documentation-only task and verify callback authentication, branch creation, full CI/build, artifact checksum and PR creation.
6. Only after an actual task has passed the complete workflow should the Developer Agent be considered connected. The first Admin release integration still requires an explicit package installation/release action and post-upgrade health verification.

## Current boundary
The initial runner performs source inspection, editing in an isolated branch, fixed QA commands, integrated ZIP generation and PR/artifact publication. It does not yet install a package into a live ERP automatically. Production data, production shell access and production secrets are not exposed to the runner. A verified package must go through the existing Stockland upgrade/backup/rollback process.

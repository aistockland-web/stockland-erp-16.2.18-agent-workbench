# Admin Developer Agent — Owner Connection Setup

## Product location and execution model

The Developer Agent is part of the existing Stockland ERP 16.2.18 frontend. Sign in with the Stockland Owner account, open **AI Agents & Configuration** from the ERP header (or the Owner profile menu), and select the **Developer Agent** tab. This is not a WordPress Dashboard settings page, a separate application, or a Codespaces-only feature.

A task runs in the fixed GitHub Actions workflow `.github/workflows/developer-agent.yml` in this repository, in a disposable bounded workspace and an isolated `agent/<task-uuid>` branch based on `main`. It prepares a reviewable PR and a single integrated Stockland ERP 16.2.18 upgrade candidate. It has no production database, live ERP credentials, unrestricted shell or deployment authority.

- Repository: `aistockland-web/stockland-erp-16.2.18-agent-workbench`
- Workflow: `.github/workflows/developer-agent.yml`
- Base branch and PR target: `main`
- Task branch: `agent/<task-uuid>`

The Owner's ERP screen is the control surface. Do not ask the Owner to copy source code, operate a terminal, create a Codespace, or paste credentials into task descriptions.

## First connect the operational model provider

The Developer Agent reuses the encrypted OpenRouter provider account already configured in **Agent Configuration Room → Live AI provider and five specialist models**. It does not need a separate AI API key.

1. In the ERP frontend, open **AI Agents & Configuration → Agent Configuration Room**.
2. Select **Connect OpenRouter account**, complete the official PKCE authorization, or enter a key manually as a fallback.
3. Save the key and the five specialist assignments. Use `openrouter/free` or explicit free model IDs ending in `:free`; paid model IDs are rejected by this free-tier adapter.
4. Acknowledge the provider data-handling notice and run **Test all 5 model assignments**. Use synthetic test data during commissioning.

OpenRouter controls model availability, capability, quotas and rate limits. The free router does not provide a production service-level guarantee. The ERP does not silently switch to paid models. The OpenRouter adapter for operational specialists is text and guarded ERP function calling; it does not claim image, document, spreadsheet, audio, camera, live voice or video support.

## Connect the isolated GitHub runner from the ERP

The Owner needs one fine-grained GitHub personal access token (PAT), restricted to this exact repository:

`aistockland-web/stockland-erp-16.2.18-agent-workbench`

Grant the token these repository permissions:

- **Actions: read and write** — read the named workflow and dispatch the fixed task workflow.
- **Secrets: read and write** — retrieve the repository's public key and write the encrypted callback/provider secrets.
- **Variables: read and write** — read, create and update the four fixed runner configuration variables.

Do not grant broad organization access or unrelated repository permissions.

1. Open the ERP frontend **Developer Agent** tab.
2. Paste the repository-scoped PAT into **GitHub fine-grained access token**.
3. Leave the model as `openrouter/free`, or choose a free model ID ending in `:free`.
4. Select **Connect and sync**. The ERP server checks the repository connection, encrypts the PAT at rest using AES-256-GCM with the site's WordPress salts, generates a high-entropy callback signing secret when one does not already exist, and synchronizes only the required runner configuration.
5. Select **Test connection**. This verifies the fixed Developer Agent workflow is active and the setup was synchronized. It does not claim to execute a development task or prove that a real model request has completed.

The ERP creates or updates these repository-scoped GitHub Actions secrets, using GitHub's repository public-key sealed-box encryption:

- `STOCKLAND_DEVELOPER_CALLBACK_SECRET`
- `STOCKLAND_DEVELOPER_PROVIDER_API_KEY` — copied from the already saved encrypted OpenRouter account

It creates or updates these fixed repository Actions variables:

- `STOCKLAND_DEVELOPER_PROVIDER_MODEL`
- `STOCKLAND_DEVELOPER_PROVIDER_RESPONSES_URL` — `https://openrouter.ai/api/v1/responses`
- `STOCKLAND_DEVELOPER_PROVIDER_ALLOWED_HOSTS` — `openrouter.ai`
- `STOCKLAND_DEVELOPER_CALLBACK_ALLOWED_HOSTS` — the current ERP callback HTTPS hostname

The GitHub PAT and callback signing secret are independently encrypted in the ERP's WordPress options. Provider API keys and the callback secret are sealed to GitHub's public key before transfer. None of these secret values or ciphertexts is returned to browser JavaScript or included in the model prompt. Credentials are accepted only over the ERP HTTPS address. The fixed workflow and runner enforce their own path, branch, network and tool limits.

## Connection status and recovery

The Developer Agent screen reports GitHub, OpenRouter and runner-secret synchronization separately. **Start development** remains disabled until:

- the ERP has a working GitHub repository token;
- an Owner-saved OpenRouter key with its data-handling acknowledgement exists;
- the GitHub Actions callback and provider secrets were synchronized;
- the current ERP callback hostname still matches the synchronized HTTPS hostname.

Reconnect and select **Connect and sync** when the GitHub token, OpenRouter key or ERP public HTTPS hostname changes. The connection screen clears the token input after submission; it never displays the saved token. If the server does not provide HTTPS, OpenSSL or the standard PHP libsodium sealed-box function, the screen returns the exact configuration error and does not report the connection as ready.

The legacy `STOCKLAND_DEVELOPER_GITHUB_TOKEN` and `STOCKLAND_DEVELOPER_CALLBACK_SECRET` server environment/wp-config constants remain supported as compatibility fallbacks, but routine first-time setup no longer requires manual server configuration. Never place a credential in the repository, installer, issue, PR, task request, JSON agent definition, Codespace notebook or chat.

## Immutable installer and build provenance

The workbench integrated builder starts from the exact installer pinned by `config/source-package.json`:

- Installer: `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip`
- SHA-256: `22b63464c8d56c72952a61bcb4b53e8386211a2d7162bde62fd729262bead5b6`
- Sidecar: `installer/STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip.sha256`

CI verifies the sidecar, exact file size, ZIP CRC, embedded manifest and source lineage before overlaying the reviewed workbench source. The integrated package has its own manifest, dependency notices/SBOM, SHA-256 and release-test receipt. The base input installer is not silently modified by the overlay workflow.

## Release and security boundary

The Developer Agent creates code only in its isolated versioned branch. It runs approved CI tests and prepares one integrated upgrade package and a reviewable PR. It does not install or deploy the package to a live ERP. A live release remains an Owner-controlled operation after backup, authorization, health checks and rollback preparation.

The runner has no production database or business-system credentials. Operational agents do not receive source-editing tools. Existing QA, security, policy and business regression gates remain read-only to the Developer Agent. All operational agent writes continue through the authenticated Stockland ERP domain services and their existing role/location checks, confirmations and audit trail.

For the full provider lifecycle, five specialist commissioning steps, backup/recovery and troubleshooting, see [first-five-agents-provider-installation.md](first-five-agents-provider-installation.md) and [provider-configuration.md](provider-configuration.md).


## Execution sandbox

The Owner-triggered GitHub Developer Agent builds \`.devcontainer/Sandbox.Dockerfile\` and runs its task process inside a disposable Docker container with a read-only root filesystem, all capabilities dropped, no-new-privileges, 2 GiB memory, 1.5 CPU and a 128-process limit. Only the checked-out repository workspace is mounted read-write; the Docker socket and host root are not mounted. The runner receives the Owner-configured provider, repository token and signed callback values, but its build/test child processes use a sanitized environment without those credentials. Provider/callback transport uses exact HTTPS host allow-lists and rejects non-public DNS destinations and redirects. The Docker bridge network is required for those fixed remote HTTPS calls; it is not an OS-level egress firewall.

The Codespaces stack also starts a separate offline \`sandbox\` service. It has no network, host mounts, persistent volume, Docker socket or credentials. Run \`bash scripts/qa/run-codespaces-sandbox-smoke.sh\` to recreate it, transfer a secret-filtered source snapshot and run syntax, contract and worker tests inside the constrained container. That local offline service cannot push branches or contact providers.

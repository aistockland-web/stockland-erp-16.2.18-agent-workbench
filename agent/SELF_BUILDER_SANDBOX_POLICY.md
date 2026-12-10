# Self-builder agent: enforced sandbox and change policy

The self-builder proposes and implements changes to the existing Stockland ERP 16.2.18 product. It never changes production directly.

## Actual execution environments

### Local Codespaces sandbox

The Dev Container starts a dedicated sandbox Compose service built from .devcontainer/Sandbox.Dockerfile. Its Docker build context is only `.devcontainer`, and `.devcontainer/.dockerignore` permits only that Dockerfile, excluding `.devcontainer/.env` secrets. The root `.dockerignore` also excludes local `.env` files and private-key material from repository-root workspace image builds. It runs as UID 10001 with a read-only root filesystem, all Linux capabilities dropped, no-new-privileges, 2 GiB memory, 1.5 CPU and 128-process limits. Its only writable paths are private tmpfs mounts; the source workspace tmpfs explicitly permits execution for compiler/bundler/test binaries, while /tmp remains noexec. Compose sets network_mode: none; the local container has no network, database connection, credentials, Docker socket, host bind mount or persistent volume.

The command scripts/qa/run-codespaces-sandbox-smoke.sh recreates the container, copies a source snapshot after excluding Git metadata and secret environment files, verifies actual Docker runtime settings, and runs device-build, recursive syntax, source-contract and worker tests inside the offline container.

### In-product Developer Agent

The Owner-triggered GitHub workflow runs the task inside an ephemeral GitHub Actions Docker container. It builds the same image and runs scripts/developer-agent/run_task.py inside that disposable container. Its root filesystem is read-only, all capabilities are dropped, no-new-privileges is enabled, and memory/CPU/process counts are bounded. Exactly one writable mount is provided: the checked-out repository workspace. No Docker socket or host root is mounted. It creates an isolated agent/<task-uuid> branch and may open a draft PR, but it cannot merge or deploy.

The remote runner uses a bridge network because its fixed provider, GitHub and signed callback HTTPS calls need to leave the ephemeral job. The runner validates provider/callback destinations against configured exact-host allow-lists, checks public DNS results and rejects redirects. The model has fixed repository tools, not an unrestricted shell. Build/test child processes receive a sanitized environment without provider, callback or GitHub credential variables. This application-level destination validation is not an OS-level egress firewall.

## Data boundaries

- Only source code and synthetic test fixtures enter the sandbox.
- No production database, HR/payroll vault key, production WordPress login or production business records are mounted.
- The local offline sandbox gets no credentials and has no network.
- The cloud Developer Agent receives only the repository-scoped GitHub token and Owner-configured provider/callback credentials required by the fixed workflow; those values are not passed to its child build/test commands or written into source files.
- Existing QA gates, immutable installer bytes, repository policy, runner and workflow files remain protected. The agent may add tests but cannot rewrite existing acceptance tests or change release source identity.

## Change flow

1. Inspect ERP source, architecture, acceptance policy and current tests.
2. Implement real behavior in the existing 16.2.18 product.
3. Add new regression tests without weakening current gates.
4. Run recursive PHP, JavaScript, Python, shell and JSON syntax checks.
5. Run source contracts, runtime-worker tests, integrated installer build and package lint.
6. CI runs disposable WordPress/MariaDB/MySQL, role-scope, browser, durable queue, document, memory, provider-fixture and Stockland business E2E suites.
7. Human review and merge remain mandatory. Release, production deployment and business approvals stay human-controlled.

## Manual command

Run bash scripts/qa/run-codespaces-sandbox-smoke.sh from Codespaces. For interactive inspection after the smoke command, run docker compose --project-directory .devcontainer -f .devcontainer/docker-compose.yml exec sandbox bash.

Files written inside the local sandbox are ephemeral and are not automatically copied back to the repository. Explicitly review and transfer any intended patch.

## Never allowed

- Editing authority, audit-chain, ledger, payroll, branch-release or approval rules without an explicit human instruction and review.
- Disabling, bypassing or rewriting tests/gates to make a change pass.
- Reading production credentials or sending confidential ERP data to a model provider without Owner approval.
- Installing or deploying an unreviewed candidate to production.

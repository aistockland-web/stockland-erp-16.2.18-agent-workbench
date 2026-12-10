# Stockland ERP 16.2.18 Agent Workbench sandbox

This repository has two actual sandbox execution paths.

## Local Codespaces sandbox

The \`sandbox\` Compose service is built from \`.devcontainer/Sandbox.Dockerfile\`. It is a non-root, offline container with a read-only root, all capabilities dropped, no-new-privileges, 2 GiB memory, 1.5 CPU, 128 PIDs and private tmpfs storage. The source workspace tmpfs is explicitly exec-enabled so build/test binaries run; /tmp remains noexec. It has no host mounts, Docker socket, persistent volume, provider credentials or database credentials.

Run \`bash scripts/qa/run-codespaces-sandbox-smoke.sh\`. The command recreates the container, copies a source snapshot while excluding Git metadata and secret environment files, verifies actual Docker runtime settings, and runs device build, recursive syntax, source-contract and worker tests inside the offline container. Its non-secret report is written to \`build/verification/sandbox-smoke.json\`.

The local sandbox image build uses `.devcontainer` as its context and `.devcontainer/.dockerignore` allow-lists only `Sandbox.Dockerfile`; local `.env` secrets are not sent to the Docker daemon. The root `.dockerignore` also excludes local `.env` files and private-key material from repository-root workspace image builds. The local sandbox is intentionally offline. It is for isolated build and test execution, not model calls or pushing a branch. Files in tmpfs are ephemeral and are not automatically copied back to the repository.

## In-product Developer Agent container

The Owner-triggered GitHub workflow builds the same image and runs \`scripts/developer-agent/run_task.py\` inside a disposable container. It has a read-only root, dropped capabilities, no-new-privileges, CPU/memory/PID limits and a temporary filesystem. Exactly one writable mount is provided: the checked-out repository workspace. No Docker socket or host root is mounted.

The remote runner uses a bridge network because its fixed provider, GitHub and signed callback HTTPS calls must leave the ephemeral job. Provider/callback transport validates exact configured hosts, public DNS addresses, TLS and non-redirect responses. Build/test subprocesses remove token, password, secret, API-key and authorization variables from their environment. This is not an OS-level egress firewall.

## Verification scope

The sandbox smoke test proves the container controls and executes local source/QA checks. The integrated installer workflow separately proves PHP 8.3/8.4, MariaDB 10.11/MySQL 8.0, disposable WordPress installation, agent role scope, browser features, durable queue, document library, memory, provider fixtures and canonical Stockland business workflows. Live Owner provider credentials, physical device permissions and production-host worker supervision remain target-environment commissioning steps.

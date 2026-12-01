# Stockland Developer Agent — Codex CLI in Codespaces

## Purpose

This is the engineering/development agent plane. It uses the user's locally authenticated Codex CLI session and the seven project specialist definitions in `.codex/agents/`.

It is separate from operational agents used by store employees inside the live ERP. Codex writes and tests source code. Operational agents call only the ERP's registered business capabilities. Never expose the Codex authentication cache to the public ERP or to an operational agent.

## ChatGPT Free account sign-in

Open the trusted Stockland Codespace for this repository. Run:

```bash
scripts/codex/install.sh
codex login
codex login status
```

Complete the browser sign-in with the same ChatGPT account that has Codex access. On a headless Codespace, `codex login --device-auth` is an alternative when device-code authentication is enabled for the account.

Codex is included across ChatGPT plans, including Free and Go, with plan-dependent usage limits. Codex Cloud is not included on Free/Go. The script therefore runs a **local Codex agent in the trusted Codespace**, not Codex Cloud. No OpenAI API key is required for this ChatGPT-account login. API-key authentication is separately billed and is not used by this workflow.

## Start an engineering task

Create a dedicated task branch from the verified integrated-upgrade branch:

```bash
git fetch origin
git switch -c agent/my-stockland-task origin/feature/stockland-agent-runtime-completion-2026-12-01
```

Then run:

```bash
scripts/codex/run-task.sh "Implement the complete requested Stockland ERP workflow, including UI, domain service integration, role/location tests, concurrency tests and the integrated upgrade."
```

Codex receives the repository instructions and configured specialist team, works only in the current isolated branch, verifies the pinned source installer, runs in `workspace-write` with approvals on request, and writes its event log and final summary under ignored `build/codex/`.

The runner refuses to start on `main` or the integrated base branch, refuses a dirty working tree, and checks the exact source installer SHA-256 before invoking Codex. It does not automatically merge, install or deploy.

## Seven project specialist agents

- ERP Chief Architect
- WordPress/PHP Engineer
- Agent Integration Engineer
- Frontend/Device Engineer
- Security Reviewer (read-only)
- QA/Concurrency Reviewer (read-only)
- Documentation/Governance Reviewer (read-only)

Codex coordinates them using `.codex/config.toml` and `.codex/agents/*.toml`. They are engineering roles, not the business specialists inside the ERP.

## Security

- Never copy `~/.codex/auth.json`, OAuth tokens, provider secrets or GitHub tokens into the repository, task files or a production WordPress environment.
- Keep Codex signed in only to a private, trusted Codespace or local development environment.
- Use synthetic ERP records only in Codespaces/CI.
- Codex-generated code is reviewed by source contracts, PHP/JS checks, MariaDB/MySQL upgrade tests and role/workflow E2E tests.
- The user must explicitly authorize any production installation/deployment.

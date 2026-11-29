# Self-builder agent: sandbox and change policy

The self-builder proposes improvements to the ERP and its workflows. It never changes production directly.

## Boundaries (enforced by the compose file, not by good intentions)
- Runs only in the `sandbox` container: read-only root filesystem, no capabilities, no Docker socket, no host mounts, 2 GB RAM / 1.5 CPU cap, process limit.
- Holds no production credentials: no WordPress admin login, no database password, no `.env`, no HR/payroll vault key.
- Git access is a fine-grained token limited to this one repository with only Contents and Pull requests (read/write) permissions, stored in the sandbox's own secret store, never committed. It can push a branch and open a pull request; it cannot merge or push to `main`.

## Change flow
1. Agent proposes a change on a branch (`agent/<topic>-<date>`).
2. It runs the plugin test suites (`scripts/release/e2e/run_all.sh`) against a throwaway site inside the sandbox and attaches the results to the PR.
3. CI gates must pass (security gates, CSS/bundle checks, WordPress matrix).
4. A named human reviews and merges. Release, production deploy and any approval gate (Branch Manager release, Owner approval) stay human.

## Never allowed
- Editing approval, authority, audit-chain, ledger or payroll rules without an explicit human instruction in the PR description.
- Disabling a test, gate or audit check to make a change pass.
- Reading or writing secrets, or sending data outside the allow-listed LLM and Git endpoints.

## Token handling
Tokens are created by the owner in GitHub settings, scoped to this repository, given an expiry, and rotated whenever they have been pasted into a chat, ticket or log.

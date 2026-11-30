# Cloudflare Worker reference adapter (optional)

Origin: ERP source repository `aistockland-web/Erp-version-16.1.89`, PR #164, head commit `0b9303493db1e83b112de88cbfd9fc408515c99d`, source branch `infra/stockland-intelligent-technology-layer-2026-11-29`.

This folder preserves the source adapter as reference material. It was copied into the workbench under a provider-specific path; it is not the provider-neutral runtime core and must not be treated as a required Stockland dependency.

## Contents and current scope

- Cloudflare Worker ingress and Workflows implementation.
- D1 metadata migrations for idempotency, nonce/replay protection and workflow metadata.
- HMAC request-security helpers and retention helper.
- Two read-only ERP operations: aggregate retail insights and aggregate inventory insights.
- Contract JSON for disabled document-intake flow and scoped inventory-summary reads.
- Node unit tests and Wrangler reference configuration.

The source README identifies this as source-only and not deployed. It explicitly states other write operations remain waiting for a separately implemented ERP bridge. No Cloudflare resources, secrets, database, workflow, Worker or account were provisioned or contacted by the copy.

## Provider isolation

Do not import this folder from `runtime/core`. Do not make D1, Wrangler, Cloudflare Workflows or Workers a dependency of the ERP installer or provider-neutral task model. The `wrangler.reference.jsonc` file is retained for source traceability only; its all-zero D1 ID is a local placeholder and it is not a deployable environment file.

A future adapter may implement the provider-neutral task-store, scheduler and ERP connector interfaces, but only after contract, authority, security, capacity and recovery evidence passes. Its deployment remains optional and replaceable.

## Safety limitations

- No direct ERP database access.
- The current Worker source supports only the explicitly allow-listed read-only bridge operations.
- The document intake JSON is a disabled contract only. It does not enable Gmail/Drive access or attachment download.
- No posting, approval, Daily POS release, inventory write, finance write or payroll write operation is connected.
- The four engineering-agent TOML files are maintained separately in `.codex/agents/`; this Worker code does not constitute those agents' runtime.

Run its tests only in an isolated environment using Node.js version specified by the package manifest. Results must be recorded against the exact workbench commit. Do not deploy by running Wrangler against any connected account.

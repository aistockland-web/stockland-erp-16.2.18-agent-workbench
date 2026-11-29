# Stockland ERP 16.2.18: agent workbench

Home for the server-side, agent and automation layer around the verified Stockland ERP 16.2.18 (the ERP source lives in `aistockland-web/erp-version-16.1.89`).

| Path | What it is |
|---|---|
| `installer/` | Verified master WordPress installer zip with its SHA-256 (built from the ERP repo; checksum file beside it) |
| `deploy/oracle-free/` | Docker Compose stack for an always-free Oracle Ampere A1 VM: WordPress + ERP, real cron container, n8n + pgvector, sandbox, Cloudflare Tunnel, daily backups |
| `deploy/oracle-free/n8n/` | Importable n8n workflow: Gmail POS export to the ERP Push API (stages only) |
| `docs/SERVER_SIDE_AGENT_ARCHITECTURE_AND_UPGRADE_NOTE_2026-11-30.md` | What is implemented and tested, the four-agent design, technology choices, owner actions |
| `agent/SELF_BUILDER_SANDBOX_POLICY.md` | Boundaries and change flow for the self-builder agent |
| root `.zip` / `.sha256` files | Earlier uploads kept as received |

## Rules that do not change
- Agents read and stage; humans release. Branch Manager release, Owner approvals and the audit chain stay in the ERP.
- No secrets in this repository. Use `.env` on the VM and n8n credentials; rotate anything that was ever pasted into a chat.
- Production-readiness gates (owner, legal, payroll adviser, SOPs, independent penetration test) are separate from this repository and remain open.

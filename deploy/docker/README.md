# Stockland ERP: one-click full-stack container install

Needs only Docker (with the Compose plugin). The local ERP database, WordPress app and first-party worker run independently of GitHub, Cloudflare and external AI vendors. External provider calls occur only after the Owner explicitly configures and enables an API route.

```bash
cd deploy/docker
./install.sh                       # local: http://localhost:8080
./install.sh --domain erp.example.com   # automatic HTTPS (Caddy), ports 80/443
./install.sh --public --port 8080  # listen on all interfaces
```

`install.sh` verifies the SHA-256 of both installer zips, generates random database, agent-bridge and document-encryption secrets in `.env`, writes the owner login to `CREDENTIALS.txt` (both mode 600, never commit them), builds the image and starts the stack.

## What runs

| Service | Role |
|---|---|
| `db` | MariaDB 11.4 with a health check |
| `web` | WordPress + PHP 8.3 + Apache; first start installs WordPress, the verified base installer, then the integrated agent upgrade |
| `worker` | The first-party ERP durable-queue worker plus WordPress scheduled events |
| `https` (optional) | Caddy reverse proxy with automatic certificates when `--domain` is used |

Open `/?stockland_erp=1` and sign in as `owner`. Set the company name and logo in Settings. The five specialist agents are included in the ERP; their provider routes remain Owner-controlled and disabled until each route has an approved endpoint, model, server-side key and successful function-calling probe.

## Independent AI/API configuration

Each specialist route has its own endpoint URL, protocol, model ID and encrypted server-side API token in **AI Agents & Configuration → Agent Configuration Room**. These are application settings, not GitHub CI settings. The Owner may change a route to another compatible provider without rebuilding the ERP or changing the other four routes.

The optional Cloudflare Workers AI router is a text/function-calling endpoint. Before enabling it, store `STOCKLAND_ROUTER_API_KEY` as a Worker secret, then enter that bearer token into the route fields for the specialists that should use it. Keep all routes disabled until each harmless function-calling probe succeeds. The Cloudflare adapter does not run the ERP, host the WordPress database or control the first-party queue.

Documents, images, recorded audio and live voice require a separately configured multimodal provider in the shared provider settings (including the required transcription and/or Realtime endpoints). The text-only Cloudflare route is not a substitute for that multimodal service. No provider keys are included in installer archives.

The Developer Agent connection to the repository-scoped GitHub runner is separate again. It is an optional development workflow and is not required for everyday POS, inventory, warehouse, purchasing or finance screens.

## Operations

```bash
docker compose ps
docker compose logs -f web worker
docker compose exec db sh -c 'mariadb-dump -uroot -p"$MARIADB_ROOT_PASSWORD" stockland' > backup.sql
docker compose down            # stop, keep data
docker compose down -v         # stop and DELETE all data
```

## Upgrade behavior and restart safety

The web bootstrap compares the SHA-256 of the bundled integrated ZIP with the WordPress option `stockland_integrated_upgrade_sha256`. It installs that bundled upgrade only when the recorded SHA differs. A normal container restart therefore **does not reinstall or overwrite** a newer plugin that an Owner has uploaded through WordPress administration while the recorded bundled artifact remains unchanged. The file `.stockland-bootstrapped` is only a first-start completion marker used by `install.sh` to wait for initial setup; it is not the upgrade selector.

To apply a newer bundled release, replace the integrated ZIP **and its matching SHA-256 sidecar** in `artifacts/`, verify the pair, then run:

```bash
sha256sum -c artifacts/STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip.sha256
docker compose restart web
```

The bootstrap detects the changed artifact hash and applies it once. Do not delete `.stockland-bootstrapped` to force an upgrade. Back up the WordPress database and `wp-content` before applying a new package.

**Database:** this WordPress ERP uses MySQL/MariaDB. PostgreSQL is not a supported WordPress database backend for this package.

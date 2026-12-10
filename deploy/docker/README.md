# Stockland ERP: one-click full-stack container install

Needs only Docker (with the compose plugin). Nothing outside your machine is contacted at runtime.

```bash
cd deploy/docker
./install.sh                       # local: http://localhost:8080
./install.sh --domain erp.example.com   # automatic HTTPS (Caddy), ports 80/443
./install.sh --public --port 8080  # listen on all interfaces
```

`install.sh` verifies the SHA-256 of both installer zips, generates random database, agent-bridge and
document-encryption secrets in `.env`, writes the owner login to `CREDENTIALS.txt` (both mode 600, never
commit them), builds the image and starts the stack.

## What runs

| Service | Role |
|---|---|
| `db` | MariaDB 11.4 with a health check |
| `web` | WordPress + PHP 8.3 + Apache; first start installs WordPress, the verified base installer, then applies the integrated technology layer once per exact ZIP checksum |
| `worker` | The first-party ERP durable-queue worker plus WordPress scheduled events |
| `https` (optional) | Caddy reverse proxy with automatic certificates when `--domain` is used |

Open `/?stockland_erp=1` and sign in as `owner`. Set the company name and logo in Settings. Configure
the five operational specialists in **AI Agents & Configuration → Agent Configuration Room**. Each agent
can use a separate Owner-managed OpenAI-compatible HTTPS endpoint, model and encrypted credential. Keep
a shared multimodal provider configured and tested for documents, camera, recorded audio and live voice.
The repository Developer Agent remains a guarded engineering capability, separate from business permissions.

## Operations

```bash
docker compose ps
docker compose logs -f web worker
docker compose exec db sh -c 'mariadb-dump -uroot -p"$MARIADB_ROOT_PASSWORD" stockland' > backup.sql
docker compose down            # stop, keep data
docker compose down -v         # stop and DELETE all data
```

To apply a newer bundled release, replace the integrated ZIP and its `.sha256` sidecar in `artifacts/`.
Verify it with `sha256sum -c artifacts/STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip.sha256`, then
run `./install.sh` followed by `docker compose restart web worker`. The bootstrap compares the exact ZIP
checksum with the WordPress option `stockland_integrated_upgrade_sha256` and applies a changed artifact once.
Ordinary web/worker restarts do not reinstall or overwrite a WordPress-managed plugin update. If the plugin
is removed from WordPress, the bootstrap restores the base plugin, clears the stale integration receipt and
reapplies the bundled integrated layer. Back up the database and `wp-content` before upgrades.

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
| `web` | WordPress + PHP 8.3 + Apache; first start installs WordPress, the verified base installer, then the integrated agent upgrade |
| `worker` | The first-party ERP durable-queue worker plus WordPress scheduled events |
| `https` (optional) | Caddy reverse proxy with automatic certificates when `--domain` is used |

Open `/?stockland_erp=1` and sign in as `owner`. Set the company name and logo in Settings. Configure
the operational AI provider in **AI Agents & Configuration → Agent Configuration Room**. The Developer
Agent tab in the same ERP Owner workbench connects the repository-scoped GitHub Actions runner and
reuses the saved OpenRouter provider; no manual `wp-config.php` secret edits are required for first-time setup.

## Operations

```bash
docker compose ps
docker compose logs -f web worker
docker compose exec db sh -c 'mariadb-dump -uroot -p"$MARIADB_ROOT_PASSWORD" stockland' > backup.sql
docker compose down            # stop, keep data
docker compose down -v         # stop and DELETE all data
```

To upgrade, replace the zips in `artifacts/` (with their `.sha256`), then `docker compose restart web`;
the integrated upgrade is re-applied on start only after removing `.stockland-bootstrapped`:
`docker compose exec web rm /var/www/html/.stockland-bootstrapped && docker compose restart web`.

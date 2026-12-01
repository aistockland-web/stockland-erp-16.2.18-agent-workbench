#!/usr/bin/env bash
set -euo pipefail
ROOT="$(git rev-parse --show-toplevel)"
cd "$ROOT"
INSTALLER="STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER (7).zip"
EXPECTED="$(python3 -c "import json;print(json.load(open('config/source-package.json'))['expected_sha256'])")"
test -f "$INSTALLER" || { echo "Missing uploaded installer: $INSTALLER"; exit 2; }
ACTUAL="$(sha256sum "$INSTALLER" | awk '{print $1}')"
[[ "$ACTUAL" == "$EXPECTED" ]] || { echo "SHA-256 mismatch: expected $EXPECTED, got $ACTUAL"; exit 3; }
unzip -tq "$INSTALLER"
npm install --ignore-scripts --no-audit --no-fund
npm run build:devices

# Install the local Codex CLI for ChatGPT-account-authenticated engineering work.
# The user signs in interactively; credentials are not written to the repository.
bash scripts/codex/install.sh
mkdir -p build/verification
python3 - <<'PY'
import json, hashlib, os
p="STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER (7).zip"
h=hashlib.sha256(open(p,"rb").read()).hexdigest()
out={"file":p,"bytes":os.path.getsize(p),"sha256":h,"zip_test":"PASS","hash_match":"PASS"}
os.makedirs("build/verification",exist_ok=True)
json.dump(out,open("build/verification/installer-check.json","w"),indent=2)
print(json.dumps(out,indent=2))
PY
php scripts/build/apply-agent-bridge.php --installer="$INSTALLER" --output=build/output

# Install the generated plugin into the shared disposable WordPress volume.
PLUGIN_TARGET="/var/www/html/wp-content/plugins/stockland-erp"
mkdir -p /var/www/html/wp-content/plugins
rm -rf "$PLUGIN_TARGET"
cp -a build/output/stockland-erp-agent "$PLUGIN_TARGET"

echo "Waiting for WordPress core files and wp-config.php..."
for attempt in $(seq 1 90); do
  if test -f runtime/wp-root/wp-config.php; then break; fi
  sleep 2
done
test -f runtime/wp-root/wp-config.php || { echo "WordPress did not initialize wp-config.php."; exit 5; }

# Local disposable test administrator; credentials stay in gitignored build output.
QA_PASSWORD="$(python3 -c 'import secrets;print(secrets.token_urlsafe(24))')"
SITE_URL="http://localhost:8080"
if [[ -v CODESPACE_NAME && -v GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN ]] && [[ -n "$CODESPACE_NAME" && -n "$GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN" ]]; then
  SITE_URL="https://$CODESPACE_NAME-8080.$GITHUB_CODESPACES_PORT_FORWARDING_DOMAIN"
fi

if ! docker compose -f .devcontainer/docker-compose.yml exec -T wpcli wp core is-installed >/dev/null 2>&1; then
  docker compose -f .devcontainer/docker-compose.yml exec -T wpcli wp core install \
    --url="$SITE_URL" \
    --title="Stockland ERP 16.2.18 QA" \
    --admin_user=stockland_owner \
    --admin_password="$QA_PASSWORD" \
    --admin_email=qa@stockland.example.test \
    --skip-email
else
  docker compose -f .devcontainer/docker-compose.yml exec -T wpcli wp option update home "$SITE_URL"
  docker compose -f .devcontainer/docker-compose.yml exec -T wpcli wp option update siteurl "$SITE_URL"
fi

docker compose -f .devcontainer/docker-compose.yml exec -T wpcli wp plugin activate stockland-erp
PAGE_IDS="$(docker compose -f .devcontainer/docker-compose.yml exec -T wpcli wp post list --post_type=page --name=stockland-erp --field=ID --format=ids)"
if [[ -z "$PAGE_IDS" ]]; then
  docker compose -f .devcontainer/docker-compose.yml exec -T wpcli wp post create \
    --post_type=page \
    --post_name=stockland-erp \
    --post_title="Stockland ERP" \
    --post_status=publish \
    --post_content='[stockland_app]' \
    --porcelain
fi

cat > build/verification/wp-qa-login.txt <<EOF
Disposable WordPress QA login
URL: $SITE_URL
Username: stockland_owner
Password: $QA_PASSWORD

This account is local to this disposable Codespace only.
It is not a Stockland ERP production user or production credential.
EOF
chmod 600 build/verification/wp-qa-login.txt

echo "Codespace setup completed. Open port 8080 and use build/verification/wp-qa-login.txt."
echo "Complete Stockland's normal disposable QA setup; no production credentials or business data are included."

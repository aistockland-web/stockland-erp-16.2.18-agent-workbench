#!/usr/bin/env bash
# One-click full-stack install of Stockland ERP (WordPress + ERP + agents + worker + database).
# Usage: ./install.sh [--domain erp.example.com] [--port 8080] [--public] [--no-wait]
# Needs only Docker with the compose plugin. No external service is contacted at runtime.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$HERE/../.." && pwd)"
cd "$HERE"

DOMAIN=""; PORT="8080"; BIND="127.0.0.1"; WAIT=1
while [ $# -gt 0 ]; do
  case "$1" in
    --domain) DOMAIN="${2:?--domain needs a value}"; shift 2 ;;
    --port) PORT="${2:?--port needs a value}"; shift 2 ;;
    --public) BIND="0.0.0.0"; shift ;;
    --no-wait) WAIT=0; shift ;;
    -h|--help) sed -n '2,4p' "$0"; exit 0 ;;
    *) echo "Unknown option: $1" >&2; exit 2 ;;
  esac
done

command -v docker >/dev/null || { echo "Docker is required: https://docs.docker.com/get-docker/" >&2; exit 1; }
docker compose version >/dev/null 2>&1 || { echo "The Docker compose plugin is required." >&2; exit 1; }

BASE_ZIP="STOCKLAND_ERP_16.2.18_MASTER_WORDPRESS_INSTALLER.zip"
INT_ZIP="STOCKLAND_ERP_16.2.18_INTEGRATED_AGENT_UPGRADE.zip"

# Locate the two zips: beside this script (release bundle) or in the repository layout.
mkdir -p artifacts
find_zip() {
  for d in "$HERE/artifacts" "$HERE" "$REPO_ROOT/installer" "$REPO_ROOT/dist"; do
    [ -f "$d/$1" ] && { echo "$d/$1"; return 0; }
  done
  return 1
}
verify() { # file expected-sha256-file
  local want got
  want="$(awk '{print $1}' "$2")"; got="$(sha256sum "$1" | awk '{print $1}')"
  [ "$want" = "$got" ] || { echo "Checksum mismatch for $1" >&2; exit 1; }
}
for z in "$BASE_ZIP" "$INT_ZIP"; do
  src="$(find_zip "$z")" || { echo "Missing $z" >&2; exit 1; }
  sum="$(find_zip "$z.sha256" || true)"
  [ -n "$sum" ] || { echo "Missing $z.sha256" >&2; exit 1; }
  verify "$src" "$sum"
  [ "$(cd "$(dirname "$src")" && pwd)" = "$HERE/artifacts" ] || cp "$src" "artifacts/$z"
  echo "Verified $z"
done

if [ ! -f .env ]; then
  rnd() { head -c 48 /dev/urandom | base64 | tr -dc 'A-Za-z0-9' | head -c "$1"; }
  [ -n "$DOMAIN" ] && SITE_URL="https://$DOMAIN" || SITE_URL="http://localhost:$PORT"
  OWNER_PASS="$(rnd 24)"
  umask 077
  cat > .env <<EOF
DB_NAME=stockland
DB_USER=stockland
DB_PASSWORD=$(rnd 32)
DB_ROOT_PASSWORD=$(rnd 32)
AGENT_BRIDGE_SECRET=$(rnd 48)
AGENT_DOCUMENT_KEY=$(rnd 48)
SITE_URL=$SITE_URL
SITE_TITLE=Stockland ERP
SITE_DOMAIN=$DOMAIN
OWNER_USER=owner
OWNER_PASSWORD=$OWNER_PASS
OWNER_EMAIL=owner@localhost.localdomain
HTTP_BIND=$BIND
HTTP_PORT=$PORT
EOF
  cat > CREDENTIALS.txt <<EOF
Stockland ERP owner sign-in
URL:      $SITE_URL/?stockland_erp=1
Username: owner
Password: $OWNER_PASS
Change the password and set the company name and logo in Settings after first sign-in.
EOF
  chmod 600 .env CREDENTIALS.txt
  echo "Generated .env and CREDENTIALS.txt (mode 600)."
else
  echo "Keeping existing .env"
fi

PROFILE=()
[ -n "$DOMAIN" ] && PROFILE=(--profile https)
docker compose "${PROFILE[@]}" up -d --build

if [ "$WAIT" = 1 ]; then
  echo "Waiting for the installer to finish (first run takes a few minutes)..."
  for _ in $(seq 1 180); do
    if docker compose exec -T web test -f /var/www/html/.stockland-bootstrapped 2>/dev/null; then
      echo "Done."; cat CREDENTIALS.txt; exit 0
    fi
    sleep 5
  done
  echo "Timed out; inspect with: docker compose logs web" >&2
  exit 1
fi

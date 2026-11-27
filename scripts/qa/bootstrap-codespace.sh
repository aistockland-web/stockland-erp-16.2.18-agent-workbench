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
echo "Source verification and integrated one-pack build completed."
echo "Forwarded WordPress site: port 8080. Use only disposable local test data."

#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
COMPOSE_FILE="$ROOT/.devcontainer/docker-compose.yml"
compose() { docker compose --project-directory "$ROOT/.devcontainer" -f "$COMPOSE_FILE" "$@"; }

echo "=== Build and recreate offline Stockland sandbox ==="
compose up -d --build --force-recreate sandbox
CID="$(compose ps -q sandbox)"
test -n "$CID" || { echo "Sandbox container did not start." >&2; exit 2; }
mkdir -p "$ROOT/build/verification"

python3 - "$CID" "$ROOT/build/verification/sandbox-smoke.json" <<'PY'
import json, subprocess, sys
from pathlib import Path
cid, report_path = sys.argv[1:3]
# docker inspect verifies the running service limits and mount boundaries, not just the YAML source.
c = json.loads(subprocess.check_output(["docker", "inspect", cid], text=True))[0]
h, cfg, mounts = c.get("HostConfig", {}), c.get("Config", {}), c.get("Mounts", [])
errors = []
def require(ok, message):
    if not ok: errors.append(message)
require(h.get("ReadonlyRootfs") is True, "read-only root")
require("ALL" in (h.get("CapDrop") or []), "all capabilities dropped")
require("no-new-privileges:true" in (h.get("SecurityOpt") or []), "no-new-privileges")
require(int(h.get("Memory") or 0) == 2 * 1024**3, "2 GiB memory")
require(int(h.get("NanoCpus") or 0) == 1_500_000_000, "1.5 CPU")
require(int(h.get("PidsLimit") or 0) == 128, "128 PIDs")
require(h.get("NetworkMode") == "none", "network disabled")
require(not h.get("Privileged") and not h.get("Binds"), "no privileged mode or host binds")
require(not h.get("Devices") and not h.get("DeviceRequests"), "no device passthrough")
require(cfg.get("User") == "10001:10001", "dedicated non-root user")
allowed = {"/tmp", "/sandbox/workspace"}
system_files = {"/etc/hosts", "/etc/hostname", "/etc/resolv.conf"}
configured_tmpfs = h.get("Tmpfs") or {}
require(set(configured_tmpfs) == allowed, "exactly the two private tmpfs mounts are configured")
workspace_tmpfs_options = str(configured_tmpfs.get("/sandbox/workspace", "")).split(",")
tmp_tmpfs_options = str(configured_tmpfs.get("/tmp", "")).split(",")
require("exec" in workspace_tmpfs_options and "noexec" not in workspace_tmpfs_options, "source workspace tmpfs explicitly permits execution for build/test tools")
require("noexec" in tmp_tmpfs_options and "exec" not in tmp_tmpfs_options, "temporary directory remains non-executable")
unexpected_mounts = []
for mount in mounts:
    destination = mount.get("Destination")
    mount_type = mount.get("Type")
    if destination in allowed and mount_type == "tmpfs":
        continue
    if destination in system_files and mount_type == "bind":
        continue
    unexpected_mounts.append({"type": mount_type, "destination": destination})
require(not unexpected_mounts, "no volumes, host bind mounts or unexpected mount points")
require(not any(m.get("Type") == "volume" for m in mounts), "no persistent Docker volumes")

terms = ("TOKEN","SECRET","PASSWORD","API_KEY","CREDENTIAL","PRIVATE_KEY","AUTHORIZATION")
names = [str(x).split("=",1)[0].upper() for x in cfg.get("Env", [])]
require(not any(any(t in n for t in terms) for n in names), "no secret environment variables")
if errors:
    print("SANDBOX INSPECT FAILED: " + "; ".join(errors), file=sys.stderr)
    raise SystemExit(1)
report = {"status":"PASS","uid":cfg.get("User"),"read_only_root":h.get("ReadonlyRootfs"),
          "cap_drop":h.get("CapDrop"),"security_opt":h.get("SecurityOpt"),
          "memory_bytes":h.get("Memory"),"nano_cpus":h.get("NanoCpus"),
          "pids_limit":h.get("PidsLimit"),"network_mode":h.get("NetworkMode"),
          "configured_tmpfs":configured_tmpfs,
          "docker_managed_system_mounts":[m.get("Destination") for m in mounts if m.get("Destination") in system_files],
          "host_bind_mounts":len(h.get("Binds") or []),
          "mounts":[{"type":m.get("Type"),"destination":m.get("Destination")} for m in mounts],
          "secret_environment_variables":0}
Path(report_path).write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
print("PASS sandbox Docker security configuration verified.")
PY

echo "=== Exercise non-root, read-only, offline and language toolchain runtime ==="
compose exec -T sandbox sh -lc '
set -eu
test "$(id -u)" = "10001"
test ! -S /var/run/docker.sock
! command -v docker >/dev/null 2>&1
! touch /etc/stockland-sandbox-rootfs-write-test 2>/dev/null
! getent hosts github.com >/dev/null 2>&1
printf "sandbox-ok\n" > /sandbox/workspace/.sandbox-write-test
grep -q sandbox-ok /sandbox/workspace/.sandbox-write-test
awk "/^CapEff:/ { if (\$2 != \"0000000000000000\") exit 1; found=1 } END { if (!found) exit 1 }" /proc/self/status
php -r "exit(PHP_VERSION_ID >= 80300 && extension_loaded(\"mysqli\") && extension_loaded(\"pdo_mysql\") ? 0 : 1);"
node --version
python3 --version
composer --version --no-ansi
echo "PASS offline sandbox runtime checks."
'

echo "=== Copy credential-filtered source snapshot to tmpfs ==="
tar -C "$ROOT" \
  --exclude='./.git' --exclude='./build' \
  --exclude='./.devcontainer/.env' --exclude='./.devcontainer/.env.*' \
  --exclude='./.env' --exclude='./.env.*' --exclude='*/.env' --exclude='*/.env.*' \
  --exclude='node_modules/.cache' -cf - . | compose exec -T sandbox tar -xf - -C /sandbox/workspace

echo "=== Run actual source/syntax/builder/worker tests inside sandbox ==="
compose exec -T sandbox bash scripts/qa/sandbox/run-static-checks.sh
python3 - "$ROOT/build/verification/sandbox-smoke.json" <<'PY'
import json, sys
from pathlib import Path
p=Path(sys.argv[1]); d=json.loads(p.read_text(encoding="utf-8"))
d["credential_filtered_source_copy"]=True
d["source_snapshot_tests"]="PASS"
d["sandbox_static_suite"]="PASS"
p.write_text(json.dumps(d,indent=2)+"\n",encoding="utf-8")
PY
echo "PASS Stockland offline sandbox and source QA suite."

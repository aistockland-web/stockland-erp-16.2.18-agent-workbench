"""Regression checks for checksum-idempotent Docker upgrades and Cloudflare boundaries."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
DOCKER_BOOTSTRAP = (ROOT / "deploy/docker/bootstrap.sh").read_text(encoding="utf-8")
DOCKER_README = (ROOT / "deploy/docker/README.md").read_text(encoding="utf-8")
CF_BOUNDARY = (ROOT / "docs/operations/cloudflare-existing-workers.md").read_text(encoding="utf-8")
ROUTE_README = (ROOT / "cloudflare/stockland-agent-router/README.md").read_text(encoding="utf-8")


class RuntimeReleaseBoundaryTests(unittest.TestCase):
    def test_docker_bootstrap_installs_integrated_upgrade_only_when_artifact_hash_changes(self):
        self.assertIn('INTEGRATED_SHA="$(sha256sum "$INTEGRATED_ZIP" | awk \'{print $1}\')"', DOCKER_BOOTSTRAP)
        self.assertIn('APPLIED_SHA="$( $WPCLI option get stockland_integrated_upgrade_sha256', DOCKER_BOOTSTRAP)
        self.assertIn('if [ "$APPLIED_SHA" != "$INTEGRATED_SHA" ]; then', DOCKER_BOOTSTRAP)
        self.assertIn('option update stockland_integrated_upgrade_sha256 "$INTEGRATED_SHA"', DOCKER_BOOTSTRAP)
        self.assertIn("preserving the currently installed WordPress-managed plugin", DOCKER_BOOTSTRAP)
        self.assertNotIn("rm /var/www/html/.stockland-bootstrapped", DOCKER_BOOTSTRAP)

    def test_docker_runbook_describes_real_hash_guard_not_marker_deletion(self):
        self.assertIn("stockland_integrated_upgrade_sha256", DOCKER_README)
        self.assertIn("A normal container restart therefore **does not reinstall or overwrite**", DOCKER_README)
        self.assertIn("Do not delete", DOCKER_README)
        self.assertNotIn("removing `.stockland-bootstrapped`", DOCKER_README)

    def test_existing_erp_worker_is_not_the_agents_sdk_worker_sample(self):
        self.assertIn('Keep `name: "erp"`', CF_BOUNDARY)
        self.assertIn("Do not add a Durable Object binding or migration", CF_BOUNDARY)
        self.assertIn("Do not replace the existing entry point with `src/index.ts`", CF_BOUNDARY)
        self.assertIn("stockland-agent-router", CF_BOUNDARY)
        self.assertIn("STOCKLAND_ROUTER_API_KEY", CF_BOUNDARY)
        self.assertIn("not a deployment configuration for this WordPress ERP", CF_BOUNDARY)
        self.assertIn("The Worker only performs model inference", ROUTE_README)
        self.assertIn("It does not connect to WordPress, the ERP database, or ERP tools", ROUTE_README)


if __name__ == "__main__":
    unittest.main(verbosity=2)

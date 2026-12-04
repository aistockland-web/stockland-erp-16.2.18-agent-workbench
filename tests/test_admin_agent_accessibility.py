"""Source-level accessibility contracts for the Stockland Owner Agent modal."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
JS = (ROOT / "integration/stockland-agent-bridge/assets/admin-agent.js").read_text(encoding="utf-8")
CSS = (ROOT / "integration/stockland-agent-bridge/assets/admin-agent.css").read_text(encoding="utf-8")
PHP = (ROOT / "integration/stockland-agent-bridge/class-stockland-developer-agent-admin.php").read_text(encoding="utf-8")


class AdminAgentAccessibilityContracts(unittest.TestCase):
    def test_dialog_declares_modal_and_programmatic_focus(self):
        self.assertIn('tabindex="-1" role="dialog" aria-modal="true"', PHP)

    def test_dialog_traps_tab_focus_and_restores_the_launcher(self):
        self.assertIn("const FOCUSABLE_SELECTOR", JS)
        self.assertIn("if (event.key !== 'Tab') return;", JS)
        self.assertIn("event.shiftKey && (document.activeElement === first", JS)
        self.assertIn("lastFocusedElement = null;", JS)
        self.assertIn("restore.focus()", JS)

    def test_dialog_and_agent_panel_have_focus_and_reduced_motion_styles(self):
        self.assertIn(":focus-visible", CSS)
        self.assertIn("@media(prefers-reduced-motion:reduce)", CSS)
        panel_css = (ROOT / "integration/stockland-agent-bridge/assets/agent-panel.css").read_text(encoding="utf-8")
        self.assertIn(":focus-visible", panel_css)
        self.assertIn("@media(prefers-reduced-motion:reduce)", panel_css)


if __name__ == "__main__":
    unittest.main(verbosity=2)

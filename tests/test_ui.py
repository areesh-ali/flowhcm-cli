"""Unit tests for terminal UI components, interactive TUI flows, and agent-safe CLI guards."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import MagicMock, patch

from flowhcm.cli import main
from flowhcm.client import FlowHCMClient
from flowhcm.config import AuthConfig
from flowhcm.ui import (
    FlowHCMInteractiveUI,
    render_box_table,
    render_kv_card,
    render_panel,
    render_progress_bar,
    render_stat_grid,
    spinner,
)


class TestTerminalUI(unittest.TestCase):

    def setUp(self):
        self.client = FlowHCMClient(
            AuthConfig(
                token="TOK1234567890",
                client_id="CID",
                current_user="8619",
                employee_id=1706,
                employee_name="Test User",
                base_url="https://api.example.com/api",
                origin="https://portal.example.com",
            )
        )

    def test_ui_components_render_cleanly(self):
        panel = render_panel("Header", ["Line one", "Line two"], width=50)
        self.assertIn("╭─", panel)
        self.assertIn("Header", panel)
        self.assertIn("╰", panel)

        kv = render_kv_card("Profile", [("Name", "Areesh"), ("Role", "Engineer")], width=50)
        self.assertIn("Areesh", kv)
        self.assertIn("Engineer", kv)

        grid = render_stat_grid([("Missing", "0", "32"), ("Alerts", "3", "36"), ("Inbox", "1", "33"), ("Polls", "0", "32")], width=80)
        self.assertIn("Missing", grid)
        self.assertIn("Alerts", grid)

        bar = render_progress_bar(6, 12, width=10)
        self.assertIn("50%", bar)
        self.assertIn("█████", bar)

        box = render_box_table(["ID", "Title"], [[1, "TMN Launch"]], title="Overtime")
        self.assertIn("Overtime", box)
        self.assertIn("TMN Launch", box)
        self.assertIn("┬", box)

        with spinner("Quiet test...", enabled=False):
            pass

    def test_interactive_ui_navigation_and_quit(self):
        inputs = iter(["1", "", "6", "1", "1", "", "q"])
        outputs = []

        with patch("flowhcm.ui.interactive.get_today_snapshot", return_value={
            "date": "2026-11-29",
            "profile": {"employee_name": "Areesh", "designation": "SWE", "department": "Eng", "station": "HQ", "manager_name": "Lead"},
            "missing_days": [],
            "pending_approvals_total": 0,
            "unread_notifications_count": 1,
            "open_polls_count": 0,
            "leave_balances": [{"leave_type": "Annual", "entitled": 14.0, "taken": 2.0, "balance": 12.0}],
            "notifications": [{"id": 5, "title": "Approved", "message": "OT ok", "is_read": False}],
        }), patch("flowhcm.ui.interactive.fetch_dashboard_panel", return_value={"ok": True}):
            ui = FlowHCMInteractiveUI(
                self.client,
                input_fn=lambda _prompt: next(inputs),
                output_fn=outputs.append,
                clear_screen=False,
            )
            rc = ui.run()

        self.assertEqual(rc, 0)
        joined = "\n".join(outputs)
        self.assertIn("FlowHCM Terminal UI", joined)
        self.assertIn("Leave Quotas", joined)
        self.assertIn("Goodbye!", joined)

    @patch("flowhcm.cli.get_client")
    def test_ui_rejects_json_mode_cleanly_and_today_renders_cards(self, mock_get_client):
        mock_get_client.return_value = self.client

        out_buf = io.StringIO()
        err_buf = io.StringIO()
        with redirect_stdout(out_buf), redirect_stderr(err_buf):
            rc = main(["ui", "--json"])
        self.assertEqual(rc, 1)
        self.assertEqual(out_buf.getvalue(), "")
        err = json.loads(err_buf.getvalue())
        self.assertFalse(err["ok"])
        self.assertEqual(err["error"]["type"], "interactive_only")

        snap = {
            "date": "2026-11-29",
            "year": 2026,
            "month": 11,
            "profile": {"employee_name": "Areesh", "designation": "SWE", "department": "Eng", "station": "HQ", "manager_name": "Lead"},
            "missing_days": ["2026-11-02"],
            "pending_approvals_total": 2,
            "unread_notifications_count": 1,
            "open_polls_count": 0,
            "leave_balances": [{"leave_type": "Annual", "entitled": 14.0, "taken": 2.0, "balance": 12.0}],
            "notifications": [],
            "celebrations": [],
        }
        with patch("flowhcm.cli.get_today_snapshot", return_value=snap):
            human_buf = io.StringIO()
            with redirect_stdout(human_buf):
                rc_human = main(["today"])
            self.assertEqual(rc_human, 0)
            self.assertIn("FlowHCM Daily Cockpit", human_buf.getvalue())
            self.assertIn("Leave Balances", human_buf.getvalue())

            json_buf = io.StringIO()
            with redirect_stdout(json_buf):
                rc_json = main(["today", "--json"])
            self.assertEqual(rc_json, 0)
            self.assertEqual(json.loads(json_buf.getvalue())["date"], "2026-11-29")


if __name__ == "__main__":
    unittest.main()

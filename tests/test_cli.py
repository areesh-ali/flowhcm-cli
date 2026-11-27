"""Unit tests for unified CLI routing, global flag placement, JSON purity, and new commands."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest.mock import MagicMock, patch

from flowhcm.cli import build_cli_parser, main
from flowhcm.client import FlowHCMClient, TokenExpiredError
from flowhcm.config import AuthConfig


class TestCLI(unittest.TestCase):

    def _dummy_client(self) -> FlowHCMClient:
        return FlowHCMClient(
            AuthConfig(
                token="TOK12345678901234567890",
                client_id="CID",
                current_user="1024",
                employee_id=1001,
                employee_name="Test User",
                base_url="https://api.example.com/api",
                origin="https://portal.example.com",
            )
        )

    def test_global_flags_before_and_after_subcommand_not_hijacked(self):
        # Previously `flowhcm --json attendance status --help` got rewritten to `attendance submit`!
        buf = io.StringIO()
        with redirect_stdout(buf):
            with self.assertRaises(SystemExit) as ctx:
                main(["--json", "attendance", "status", "--help"])
        self.assertEqual(ctx.exception.code, 0)
        out = buf.getvalue()
        self.assertIn("attendance status", out)
        self.assertNotIn("attendance submit", out)

        parser = build_cli_parser()
        ns1 = parser.parse_args(["--json", "--env-file", "/tmp/x.env", "today", "--oneline"])
        self.assertTrue(ns1.json)
        self.assertEqual(ns1.env_file, "/tmp/x.env")
        self.assertTrue(ns1.oneline)

        ns2 = parser.parse_args(["today", "--json", "--env-file", "/tmp/y.env"])
        self.assertTrue(ns2.json)
        self.assertEqual(ns2.env_file, "/tmp/y.env")

    @patch("flowhcm.cli.get_client")
    def test_auth_status_json_purity(self, mock_get_client):
        client = self._dummy_client()
        client.check_token_expiry = MagicMock(return_value={"code": 200, "IsTokenExist": True})
        mock_get_client.return_value = client

        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["--json", "auth", "status"])
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertTrue(parsed["valid"])
        self.assertEqual(parsed["employee_id"], 1001)

    @patch("flowhcm.cli.get_client")
    def test_token_expired_json_error_envelope(self, mock_get_client):
        client = self._dummy_client()
        mock_get_client.return_value = client
        with patch("flowhcm.cli.get_today_snapshot", side_effect=TokenExpiredError("Expired", status_code=401)):
            out_buf = io.StringIO()
            err_buf = io.StringIO()
            with redirect_stdout(out_buf), redirect_stderr(err_buf):
                rc = main(["today", "--json"])
            self.assertEqual(rc, 1)
            self.assertEqual(out_buf.getvalue(), "")
            err_json = json.loads(err_buf.getvalue())
            self.assertFalse(err_json["ok"])
            self.assertEqual(err_json["error"]["type"], "token_expired")
            self.assertEqual(err_json["error"]["status_code"], 401)

    @patch("flowhcm.cli.get_client")
    def test_legacy_attendance_submit_dry_run_still_works(self, mock_get_client):
        mock_get_client.return_value = self._dummy_client()
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["--year", "2026", "--month", "11", "--days", "1,2", "--dry-run", "--json"])
        self.assertEqual(rc, 0)
        parsed = json.loads(buf.getvalue())
        self.assertTrue(parsed["ok"])
        self.assertTrue(parsed["dry_run"])
        self.assertEqual(parsed["succeeded"], 2)

    @patch("flowhcm.cli.get_client")
    def test_today_oneline_and_report_catalog_and_completions(self, mock_get_client):
        mock_get_client.return_value = self._dummy_client()
        snap = {
            "date": "2026-11-27",
            "year": 2026,
            "month": 11,
            "missing_days": ["2026-11-02"],
            "unread_notifications_count": 3,
            "pending_approvals_total": 2,
            "open_polls_count": 1,
        }
        with patch("flowhcm.cli.get_today_snapshot", return_value=snap):
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(["today", "--oneline"])
            self.assertEqual(rc, 0)
            self.assertEqual(buf.getvalue().strip(), "flowhcm[miss:1 inbox:2 notif:3 polls:1]")

        buf_rep = io.StringIO()
        with redirect_stdout(buf_rep):
            rc2 = main(["report", "catalog", "--json"])
        self.assertEqual(rc2, 0)
        cat = json.loads(buf_rep.getvalue())
        self.assertIn("attendance-absent", cat)
        self.assertIn("payroll-pf-ledger", cat)

        for sh in ("bash", "zsh", "fish"):
            buf_c = io.StringIO()
            with redirect_stdout(buf_c):
                rc3 = main(["completion", sh])
            self.assertEqual(rc3, 0)
            self.assertIn("flowhcm", buf_c.getvalue())


if __name__ == "__main__":
    unittest.main()

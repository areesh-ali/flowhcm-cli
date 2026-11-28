"""Unit tests for Clean Architecture core abstractions, registries, facades, and CLI group wiring."""

import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import MagicMock, patch

from flowhcm.approvals import dispatch_approval
from flowhcm.cli import KNOWN_TOP_COMMANDS, build_cli_parser, main
from flowhcm.client import FlowHCMClient
from flowhcm.config import AuthConfig
from flowhcm.core import (
    FlowHCMTransport,
    execute_action,
    extract_approval_route,
    extract_response_message,
    extract_table_rows,
    is_api_success,
)
from flowhcm.mcp.registry import MCPTool, MCPToolRegistry


class TestCoreAndArchitecture(unittest.TestCase):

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

    def test_transport_protocol_compliance(self):
        self.assertIsInstance(self.client, FlowHCMTransport)

    def test_response_helpers(self):
        self.assertTrue(is_api_success(200, {"code": 200}))
        self.assertTrue(is_api_success(200, {"message": "ok"}))
        self.assertFalse(is_api_success(200, {"message": "ok"}, strict_code_200=True))
        self.assertFalse(is_api_success(500, {"code": 200}))

        msg, rid = extract_response_message(
            {"message": "Valid", "informations": [{"message": "Created", "overtimeRequestId": "42"}]}
        )
        self.assertEqual(msg, "Created")
        self.assertEqual(rid, 42)

        self.assertEqual(extract_table_rows({"items": [{"Table": [{"a": 1}]}]}, "items"), [{"a": 1}])
        self.assertEqual(extract_table_rows({"items": [{"b": 2}]}, "items"), [{"b": 2}])
        self.assertEqual(extract_table_rows("bad"), [])

        self.assertEqual(extract_approval_route(200, {"leaveApprovalRoute": [{"step": 1}]}), [{"step": 1}])
        self.assertEqual(extract_approval_route(500, {"leaveApprovalRoute": [{"step": 1}]}), [])

        ok_dry, msg_dry, rid_dry = execute_action(self.client, "X/Y", dry_run=True, dry_run_msg="DRY")
        self.assertTrue(ok_dry)
        self.assertEqual(msg_dry, "DRY")
        self.assertIsNone(rid_dry)

    def test_dispatch_approval_unknown_raises(self):
        with self.assertRaises(ValueError):
            dispatch_approval(self.client, "unknown_domain", 1, dry_run=True)

    def test_mcp_registry_dispatch_and_unknown(self):
        reg = MCPToolRegistry()
        reg.register(MCPTool("ping_tool", "Ping", {}, lambda _c, a: {"echo": a.get("v", 1)}))
        self.assertEqual(reg.dispatch("ping_tool", self.client, {"v": 9}), {"echo": 9})
        with self.assertRaises(ValueError):
            reg.dispatch("missing_tool", self.client)

    def test_all_top_commands_registered_and_dashboard_default_works(self):
        parser = build_cli_parser()
        subparsers_action = next(a for a in parser._actions if hasattr(a, "choices") and isinstance(a.choices, dict))
        registered = set(subparsers_action.choices.keys())
        self.assertEqual(KNOWN_TOP_COMMANDS, registered)

        with patch("flowhcm.cli.get_client", return_value=self.client):
            self.client.get = MagicMock(return_value={"employeeDashboard": [{"employeeName": "Test User"}], "favouriteDashboard": []})
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = main(["dashboard", "--json"])
            self.assertEqual(rc, 0)
            self.assertIn("employeeDashboard", json.loads(buf.getvalue()))


if __name__ == "__main__":
    unittest.main()

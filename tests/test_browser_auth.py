"""Offline unit tests for browser CDP auto-capture and token refresh."""

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from flowhcm.cli import main
from flowhcm.config import load_env_file, save_env_file
from flowhcm.core.cdp import normalize_portal_origin
from flowhcm.services.auth_browser import (
    capture_browser_auth,
    extract_base_api_url,
    extract_credentials_from_request,
    parse_storage_snapshot,
)


class _FakeProc:
    def __init__(self):
        self.terminated = False

    def poll(self):
        return None


class _FakeCDPWebSocket:
    def __init__(self, events):
        self._events = list(events)
        self.closed = False
        self.sent_commands = []
        self._next_id = 100

    def call(self, method, params=None, timeout=5.0):
        return {"id": 1, "result": {}}

    def send_command(self, method, params=None):
        self._next_id += 1
        self.sent_commands.append((self._next_id, method, params or {}))
        return self._next_id

    def recv_json(self, timeout=None):
        if not self._events:
            return None
        ev = self._events.pop(0)
        if ev.get("id") == "__LAST_EVAL_ID__" and self.sent_commands:
            ev = dict(ev)
            ev["id"] = self.sent_commands[-1][0]
        return ev

    def close(self):
        self.closed = True


class BrowserAuthTests(unittest.TestCase):
    def test_normalize_portal_origin(self):
        self.assertEqual(
            normalize_portal_origin("futurenostics.flowhcm.com"),
            "https://futurenostics.flowhcm.com",
        )
        self.assertEqual(
            normalize_portal_origin("https://futurenostics.flowhcm.com/#/Dashboard"),
            "https://futurenostics.flowhcm.com",
        )
        self.assertEqual(
            normalize_portal_origin("http://portal.local:8080/login/"),
            "http://portal.local:8080",
        )
        with self.assertRaises(ValueError):
            normalize_portal_origin("not a domain!")
        with self.assertRaises(ValueError):
            normalize_portal_origin("   ")

    def test_extract_base_api_url(self):
        self.assertEqual(
            extract_base_api_url("https://api93.flowhcm.com/api/EssDashboard/GetDashBoardData?x=1"),
            "https://api93.flowhcm.com/api",
        )
        self.assertEqual(
            extract_base_api_url("https://hrms.example.com/subpath/api/Common/Test"),
            "https://hrms.example.com/subpath/api",
        )

    def test_extract_credentials_from_request(self):
        creds = extract_credentials_from_request(
            "https://api93.flowhcm.com/api/EssDashboard/GetDashBoardData",
            {
                "Token": "TOK_ABC_123",
                "Client_ID": "VL06122016",
                "CurrentUser": "8619",
                "Authorization": "Basic undefined",
            },
            "https://futurenostics.flowhcm.com",
        )
        self.assertEqual(
            creds,
            {
                "FLOWHCM_TOKEN": "TOK_ABC_123",
                "FLOWHCM_CLIENT_ID": "VL06122016",
                "FLOWHCM_BASE_URL": "https://api93.flowhcm.com/api",
                "FLOWHCM_ORIGIN": "https://futurenostics.flowhcm.com",
                "FLOWHCM_CURRENT_USER": "8619",
            },
        )
        # Non-undefined Authorization header is retained
        creds_auth = extract_credentials_from_request(
            "https://api93.flowhcm.com/api/Employee/GetProfile",
            {"token": "TOK", "client_id": "CID", "authorization": "Basic dXNlcjpwYXNz"},
            "https://futurenostics.flowhcm.com/",
        )
        self.assertEqual(creds_auth["FLOWHCM_BASIC_AUTH"], "Basic dXNlcjpwYXNz")

        # Login & CheckTokenExpiry endpoints must not count as authenticated capture
        self.assertIsNone(
            extract_credentials_from_request(
                "https://api93.flowhcm.com/api/User/CheckTokenExpiry",
                {"token": "EXPIRED_TOK", "client_id": "VL06122016"},
                "https://futurenostics.flowhcm.com",
            )
        )
        self.assertIsNone(
            extract_credentials_from_request(
                "https://api93.flowhcm.com/api/EssDashboard/GetDashBoardData",
                {"token": "undefined", "client_id": "VL06122016"},
                "https://futurenostics.flowhcm.com",
            )
        )

    def test_parse_storage_snapshot(self):
        snapshot = json.dumps({
            "token": "STORED_TOK",
            "devURL": "https://api93.flowhcm.com/api",
            "clientID": "VL06122016",
            "currentUser": {
                "pkEmployeeID": 135,
                "employeeName": "Areesh Ali",
                "userRights": [{"id": i} for i in range(5)],
            },
        })
        parsed = parse_storage_snapshot(snapshot)
        self.assertEqual(
            parsed,
            {
                "FLOWHCM_TOKEN": "STORED_TOK",
                "FLOWHCM_BASE_URL": "https://api93.flowhcm.com/api",
                "FLOWHCM_CLIENT_ID": "VL06122016",
                "FLOWHCM_EMPLOYEE_ID": "135",
                "FLOWHCM_EMPLOYEE_NAME": "Areesh Ali",
                "FLOWHCM_CURRENT_USER": "5",
            },
        )

    def test_capture_browser_auth_ignores_401_and_captures_200(self):
        fake_events = [
            # 1) Expired token fires 401 -> must be ignored
            {
                "method": "Network.requestWillBeSent",
                "params": {
                    "requestId": "req-1",
                    "request": {
                        "url": "https://api93.flowhcm.com/api/EssDashboard/GetDashBoardData",
                        "headers": {
                            "token": "OLD_EXPIRED_TOK",
                            "client_id": "VL06122016",
                            "currentuser": "8619",
                            "authorization": "Basic undefined",
                        },
                    },
                },
            },
            {
                "method": "Network.responseReceived",
                "params": {"requestId": "req-1", "response": {"status": 401}},
            },
            # 2) Fresh login fires 200 -> must be captured & enriched from storage
            {
                "method": "Network.requestWillBeSent",
                "params": {
                    "requestId": "req-2",
                    "request": {
                        "url": "https://api93.flowhcm.com/api/EssDashboard/GetDashBoardData",
                        "headers": {
                            "token": "FRESH_VALID_TOK",
                            "client_id": "VL06122016",
                            "currentuser": "8619",
                            "authorization": "Basic undefined",
                        },
                    },
                },
            },
            {
                "method": "Network.responseReceived",
                "params": {"requestId": "req-2", "response": {"status": 200}},
            },
            # Interleaved event before Runtime.evaluate response arrives
            {"method": "Network.loadingFinished", "params": {"requestId": "req-2"}},
            {
                "id": "__LAST_EVAL_ID__",
                "result": {
                    "result": {
                        "value": json.dumps({
                            "token": "FRESH_VALID_TOK",
                            "currentUser": {
                                "pkEmployeeID": 135,
                                "employeeName": "Areesh Ali",
                                "userRights": [1, 2, 3],
                            },
                        })
                    }
                },
            },
        ]

        fake_proc = _FakeProc()
        fake_ws = _FakeCDPWebSocket(fake_events)
        closed_calls = []

        def fake_close(proc, ws=None):
            closed_calls.append((proc, ws))
            if ws:
                ws.close()

        with tempfile.TemporaryDirectory() as tmp:
            prof_dir = Path(tmp) / "browser-prof"
            with (
                patch("flowhcm.services.auth_browser.launch_cdp_browser", return_value=(fake_proc, "ws://127.0.0.1:9222/page/1")),
                patch("flowhcm.services.auth_browser.CDPWebSocket", return_value=fake_ws),
                patch("flowhcm.services.auth_browser.close_cdp_browser", side_effect=fake_close),
            ):
                creds = capture_browser_auth("futurenostics.flowhcm.com", profile_dir=prof_dir, timeout_seconds=5.0)

        self.assertEqual(creds["FLOWHCM_TOKEN"], "FRESH_VALID_TOK")
        self.assertEqual(creds["FLOWHCM_BASE_URL"], "https://api93.flowhcm.com/api")
        self.assertEqual(creds["FLOWHCM_ORIGIN"], "https://futurenostics.flowhcm.com")
        self.assertEqual(creds["FLOWHCM_CLIENT_ID"], "VL06122016")
        self.assertEqual(creds["FLOWHCM_CURRENT_USER"], "8619")
        self.assertEqual(creds["FLOWHCM_EMPLOYEE_ID"], "135")
        self.assertEqual(creds["FLOWHCM_EMPLOYEE_NAME"], "Areesh Ali")
        self.assertEqual(len(closed_calls), 1)
        self.assertTrue(fake_ws.closed)

    def test_cli_auth_browser_and_refresh_save_env(self):
        with tempfile.TemporaryDirectory() as tmp:
            env_path = Path(tmp) / ".env"
            save_env_file(env_path, {
                "FLOWHCM_ORIGIN": "https://futurenostics.flowhcm.com",
                "FLOWHCM_TOKEN": "OLD_TOK",
            })

            captured = {
                "FLOWHCM_TOKEN": "NEW_BROWSER_TOK",
                "FLOWHCM_CLIENT_ID": "VL06122016",
                "FLOWHCM_BASE_URL": "https://api93.flowhcm.com/api",
                "FLOWHCM_ORIGIN": "https://futurenostics.flowhcm.com",
                "FLOWHCM_CURRENT_USER": "8619",
                "FLOWHCM_EMPLOYEE_ID": "135",
                "FLOWHCM_EMPLOYEE_NAME": "Areesh Ali",
            }

            with (
                patch("flowhcm.cli_app.auth_cockpit.capture_browser_auth", return_value=captured) as mock_cap,
                patch("flowhcm.client.FlowHCMClient.check_token_expiry", return_value={"code": 200, "IsTokenExist": True}),
            ):
                out = io.StringIO()
                with redirect_stdout(out):
                    rc = main(["--env-file", str(env_path), "--json", "auth", "browser", "--domain", "futurenostics.flowhcm.com"])
                self.assertEqual(rc, 0)
                payload = json.loads(out.getvalue())
                self.assertTrue(payload["valid"])
                self.assertEqual(payload["employee_id"], 135)
                mock_cap.assert_called_once()

                saved = load_env_file(env_path)
                self.assertEqual(saved["FLOWHCM_TOKEN"], "NEW_BROWSER_TOK")

                # Now test `auth refresh` using saved FLOWHCM_ORIGIN without passing --domain
                captured_2 = dict(captured, FLOWHCM_TOKEN="REFRESHED_TOK_2")
                mock_cap.reset_mock()
                mock_cap.return_value = captured_2
                out2 = io.StringIO()
                with redirect_stdout(out2):
                    rc2 = main(["--env-file", str(env_path), "--json", "auth", "refresh"])
                self.assertEqual(rc2, 0)
                self.assertEqual(mock_cap.call_args.args[0], "https://futurenostics.flowhcm.com")
                self.assertEqual(load_env_file(env_path)["FLOWHCM_TOKEN"], "REFRESHED_TOK_2")

    def test_cli_auth_browser_missing_domain_non_tty_fails_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            env_path = Path(tmp) / "empty.env"
            out = io.StringIO()
            with redirect_stdout(out):
                rc = main(["--env-file", str(env_path), "--json", "auth", "browser"])
            self.assertEqual(rc, 1)
            data = json.loads(out.getvalue())
            self.assertFalse(data["ok"])
            self.assertIn("Missing FlowHCM domain", data["error"])


if __name__ == "__main__":
    unittest.main()

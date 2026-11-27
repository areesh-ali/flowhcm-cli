"""Unit tests for config loader, multi-profile isolation, and cURL parser."""

import os
import stat
import tempfile
import unittest
from pathlib import Path

from flowhcm.config import (
    get_active_profile_name,
    list_profiles,
    load_env_file,
    parse_curl_command,
    profile_env_path,
    resolve_auth_config,
    save_env_file,
    set_active_profile,
)


class TestConfig(unittest.TestCase):

    def test_parse_curl_command(self):
        curl_text = """curl --url 'https://api.example.flowhcm.com/api/EssDashboard/GetAttendanceDataForDashboard' \\
  -H 'accept: application/json, text/plain, */*' \\
  -H 'authorization: Basic ZGVtbzpkZW1v' \\
  -H 'client_id: DEMO_CLIENT_01' \\
  -H 'currentuser: 1024' \\
  -H 'origin: https://portal.example.flowhcm.com' \\
  -H 'token: TEST_TOKEN_123456789=='
"""
        extracted = parse_curl_command(curl_text)
        self.assertEqual(extracted.get("FLOWHCM_TOKEN"), "TEST_TOKEN_123456789==")
        self.assertEqual(extracted.get("FLOWHCM_CURRENT_USER"), "1024")
        self.assertEqual(extracted.get("FLOWHCM_CLIENT_ID"), "DEMO_CLIENT_01")
        self.assertEqual(extracted.get("FLOWHCM_BASIC_AUTH"), "ZGVtbzpkZW1v")
        self.assertEqual(extracted.get("FLOWHCM_ORIGIN"), "https://portal.example.flowhcm.com")
        self.assertEqual(extracted.get("FLOWHCM_BASE_URL"), "https://api.example.flowhcm.com/api")

    def test_save_and_load_env_file_no_env_mutation(self):
        sentinel_key = "FLOWHCM_TEST_ISOLATION_KEY"
        os.environ.pop(sentinel_key, None)
        with tempfile.NamedTemporaryFile(mode="w", delete=False) as tmp:
            tmp_path = Path(tmp.name)
            tmp.write("# Initial config\nFLOWHCM_CLIENT_ID=OLD_ID\n")

        try:
            updates = {
                "FLOWHCM_TOKEN": "NEW_TOKEN_XYZ",
                "FLOWHCM_CLIENT_ID": "NEW_ID",
                sentinel_key: "SHOULD_NOT_LEAK",
            }
            save_env_file(tmp_path, updates)
            loaded = load_env_file(tmp_path)
            self.assertEqual(loaded.get("FLOWHCM_TOKEN"), "NEW_TOKEN_XYZ")
            self.assertEqual(loaded.get("FLOWHCM_CLIENT_ID"), "NEW_ID")
            self.assertNotIn(sentinel_key, os.environ)
            if os.name == "posix":
                mode = stat.S_IMODE(tmp_path.stat().st_mode)
                self.assertEqual(mode, 0o600)
        finally:
            if tmp_path.exists():
                tmp_path.unlink()

    def test_explicit_env_switching_isolation(self):
        with tempfile.TemporaryDirectory() as td:
            p1 = Path(td) / "a.env"
            p2 = Path(td) / "b.env"
            save_env_file(p1, {
                "FLOWHCM_BASE_URL": "https://api1.example.com/api",
                "FLOWHCM_TOKEN": "TOK1",
                "FLOWHCM_CLIENT_ID": "CID1",
                "FLOWHCM_EMPLOYEE_ID": "101",
            })
            save_env_file(p2, {
                "FLOWHCM_BASE_URL": "https://api2.example.com/api",
                "FLOWHCM_TOKEN": "TOK2",
                "FLOWHCM_CLIENT_ID": "CID2",
                "FLOWHCM_EMPLOYEE_ID": "202",
            })
            c1 = resolve_auth_config(explicit_env=p1)
            c2 = resolve_auth_config(explicit_env=p2)
            self.assertEqual(c1.token, "TOK1")
            self.assertEqual(c1.employee_id, 101)
            self.assertEqual(c2.token, "TOK2")
            self.assertEqual(c2.employee_id, 202)

    def test_named_profiles_xdg(self):
        with tempfile.TemporaryDirectory() as td:
            old_xdg = os.environ.get("XDG_CONFIG_HOME")
            os.environ["XDG_CONFIG_HOME"] = td
            try:
                p_work = profile_env_path("work")
                save_env_file(p_work, {
                    "FLOWHCM_BASE_URL": "https://api.work.com/api",
                    "FLOWHCM_TOKEN": "WORK_TOK",
                    "FLOWHCM_CLIENT_ID": "WORK_CID",
                })
                self.assertEqual(list_profiles(), ["work"])
                set_active_profile("work")
                self.assertEqual(get_active_profile_name(), "work")
                auth = resolve_auth_config()
                self.assertEqual(auth.token, "WORK_TOK")
                set_active_profile(None)
                self.assertIsNone(get_active_profile_name())
            finally:
                if old_xdg is None:
                    os.environ.pop("XDG_CONFIG_HOME", None)
                else:
                    os.environ["XDG_CONFIG_HOME"] = old_xdg


if __name__ == "__main__":
    unittest.main()

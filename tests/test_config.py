"""Unit tests for config loader and cURL parser."""

import tempfile
import unittest
from pathlib import Path

from flowhcm.config import load_env_file, parse_curl_command, save_env_file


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

    def test_save_and_load_env_file(self):
        with tempfile.NamedTemporaryFile(mode="w", delete=False) as tmp:
            tmp_path = Path(tmp.name)
            tmp.write("# Initial config\nFLOWHCM_CLIENT_ID=OLD_ID\n")

        try:
            updates = {
                "FLOWHCM_TOKEN": "NEW_TOKEN_XYZ",
                "FLOWHCM_CLIENT_ID": "NEW_ID",
            }
            save_env_file(tmp_path, updates)
            loaded = load_env_file(tmp_path)
            self.assertEqual(loaded.get("FLOWHCM_TOKEN"), "NEW_TOKEN_XYZ")
            self.assertEqual(loaded.get("FLOWHCM_CLIENT_ID"), "NEW_ID")
        finally:
            if tmp_path.exists():
                tmp_path.unlink()


if __name__ == "__main__":
    unittest.main()

"""Unit tests for FlowHCMClient HTTP transport, gzip, error handling, and downloads."""

import base64
import gzip
import io
import json
import tempfile
import unittest
import urllib.error
from pathlib import Path
from unittest.mock import patch

from flowhcm.client import FlowHCMAPIError, FlowHCMClient, TokenExpiredError
from flowhcm.config import AuthConfig


class _FakeHTTPResponse:
    def __init__(self, body: bytes, status: int = 200, headers: dict | None = None):
        self._body = body
        self.status = status
        self.headers = headers or {"content-type": "application/json"}

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        return False


class TestClient(unittest.TestCase):

    def setUp(self):
        self.client = FlowHCMClient(
            AuthConfig(
                token="TOK",
                client_id="CID",
                employee_id=1001,
                base_url="https://api.example.com/api",
                origin="https://portal.example.com",
            )
        )

    @patch("urllib.request.urlopen")
    def test_gzip_json_decoding(self, mock_urlopen):
        payload = gzip.compress(json.dumps({"ok": True, "val": 42}).encode("utf-8"))
        mock_urlopen.return_value = _FakeHTTPResponse(payload, status=200)
        res = self.client.get("EssDashboard/GetDashBoardData")
        self.assertEqual(res, {"ok": True, "val": 42})

    @patch("urllib.request.urlopen")
    def test_401_raises_token_expired_error(self, mock_urlopen):
        err_body = json.dumps({"message": "Unauthorized"}).encode("utf-8")
        mock_urlopen.side_effect = urllib.error.HTTPError(
            url="https://api.example.com/api/test",
            code=401,
            msg="Unauthorized",
            hdrs={},
            fp=io.BytesIO(err_body),
        )
        with self.assertRaises(TokenExpiredError):
            self.client.get("EssDashboard/GetDashBoardData")

    @patch("urllib.request.urlopen")
    def test_500_raises_api_error(self, mock_urlopen):
        err_body = gzip.compress(json.dumps({"message": "Server fail"}).encode("utf-8"))
        mock_urlopen.side_effect = urllib.error.HTTPError(
            url="https://api.example.com/api/test",
            code=500,
            msg="Server Error",
            hdrs={},
            fp=io.BytesIO(err_body),
        )
        with self.assertRaises(FlowHCMAPIError) as ctx:
            self.client.get("EssDashboard/GetDashBoardData")
        self.assertEqual(ctx.exception.status_code, 500)

    @patch("urllib.request.urlopen")
    def test_download_file_binary_and_base64(self, mock_urlopen):
        with tempfile.TemporaryDirectory() as td:
            # 1. Direct PDF bytes
            pdf_raw = b"%PDF-1.7 direct"
            mock_urlopen.return_value = _FakeHTTPResponse(pdf_raw, headers={"content-type": "application/pdf"})
            data, written, _ = self.client.download_file("payrollReport/DownloadPayslipReport", out_path=Path(td) / "a.pdf")
            self.assertEqual(data, pdf_raw)
            self.assertEqual(written.read_bytes(), pdf_raw)

            # 2. JSON reportBytes base64
            raw_doc = b"hello-report-bytes"
            b64_payload = json.dumps({"reportBytes": base64.b64encode(raw_doc).decode("ascii")}).encode("utf-8")
            mock_urlopen.return_value = _FakeHTTPResponse(b64_payload)
            data2, written2, _ = self.client.download_file("payrollReport/DownloadTaxCertificate", out_path=Path(td) / "b.pdf")
            self.assertEqual(data2, raw_doc)
            self.assertEqual(written2.read_bytes(), raw_doc)

    def test_encode_attachment(self):
        with tempfile.TemporaryDirectory() as td:
            f = Path(td) / "note.pdf"
            f.write_bytes(b"pdf-content")
            b64, ext, name = FlowHCMClient.encode_attachment(f)
            self.assertEqual(ext, "pdf")
            self.assertEqual(name, "note.pdf")
            self.assertEqual(base64.b64decode(b64), b"pdf-content")


if __name__ == "__main__":
    unittest.main()

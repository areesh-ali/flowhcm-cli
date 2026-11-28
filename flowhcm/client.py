"""FlowHCM API Client with gzip decompression, binary downloads, attachments, and error handling."""

from __future__ import annotations

import base64
import gzip
import json
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, Optional, Tuple

from flowhcm.config import AuthConfig


class FlowHCMAPIError(Exception):
    """Raised when the FlowHCM API returns an error."""

    def __init__(self, message: str, status_code: int = 0, response_data: Any = None):
        super().__init__(message)
        self.status_code = status_code
        self.response_data = response_data


class TokenExpiredError(FlowHCMAPIError):
    """Raised when authentication fails due to an expired or invalid token."""


class FlowHCMClient:
    """HTTP Client for interacting with FlowHCM REST endpoints."""

    def __init__(self, auth: AuthConfig, timeout: int = 30, verbose: bool = False):
        self.auth = auth
        self.timeout = timeout
        self.verbose = verbose
        self.base_url = auth.base_url.rstrip("/")

    def request_raw(
        self,
        endpoint: str,
        method: str = "GET",
        params: Optional[dict[str, Any]] = None,
        json_data: Any = None,
        raw_data: Optional[bytes] = None,
        content_type: str = "application/json",
        custom_headers: Optional[dict[str, str]] = None,
    ) -> Tuple[int, bytes, Dict[str, str]]:
        """Perform an HTTP request and return (status_code, raw_bytes, response_headers)."""
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        if params:
            sep = "&" if "?" in url else "?"
            url = f"{url}{sep}{urllib.parse.urlencode(params)}"

        body: Optional[bytes] = None
        if json_data is not None:
            body = json.dumps(json_data).encode("utf-8")
        elif raw_data is not None:
            body = raw_data

        if custom_headers:
            headers = custom_headers
        else:
            headers = self.auth.headers(content_type=content_type if body is not None else "")

        if self.verbose:
            print(f"[flowhcm] {method} {url}", file=sys.stderr)

        req = urllib.request.Request(url, data=body, method=method, headers=headers)

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = resp.read()
                if data.startswith(b"\x1f\x8b"):
                    data = gzip.decompress(data)
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                return resp.status, data, resp_headers

        except urllib.error.HTTPError as e:
            raw_err = e.read()
            if raw_err.startswith(b"\x1f\x8b"):
                raw_err = gzip.decompress(raw_err)
            text_err = raw_err.decode("utf-8", errors="replace")
            try:
                parsed_err: Any = json.loads(text_err)
            except json.JSONDecodeError:
                parsed_err = text_err

            if e.code == 401:
                raise TokenExpiredError(
                    "FlowHCM token is expired or unauthorized (HTTP 401).\n"
                    "Refresh automatically in your browser:\n"
                    "  flowhcm auth refresh\n"
                    "Or manually via:\n"
                    "  flowhcm auth set-curl \"<copied-curl>\"\n"
                    "  flowhcm auth set-token <token>",
                    status_code=401,
                    response_data=parsed_err,
                )
            raise FlowHCMAPIError(
                f"FlowHCM API HTTP {e.code} error: {parsed_err}",
                status_code=e.code,
                response_data=parsed_err,
            )

        except urllib.error.URLError as e:
            raise FlowHCMAPIError(f"Network error connecting to FlowHCM ({e.reason})")

    def request(
        self,
        endpoint: str,
        method: str = "GET",
        params: Optional[dict[str, Any]] = None,
        json_data: Any = None,
        raw_data: Optional[bytes] = None,
        content_type: str = "application/json",
        custom_headers: Optional[dict[str, str]] = None,
    ) -> Tuple[int, Any]:
        """Perform an HTTP request with automatic gzip decompression and JSON decoding."""
        status, data, _ = self.request_raw(
            endpoint=endpoint,
            method=method,
            params=params,
            json_data=json_data,
            raw_data=raw_data,
            content_type=content_type,
            custom_headers=custom_headers,
        )
        text = data.decode("utf-8", errors="replace")
        try:
            parsed = json.loads(text)
        except json.JSONDecodeError:
            parsed = text
        return status, parsed

    def get(self, endpoint: str, params: Optional[dict[str, Any]] = None) -> Any:
        _, data = self.request(endpoint, method="GET", params=params)
        return data

    def post(
        self,
        endpoint: str,
        json_data: Any = None,
        params: Optional[dict[str, Any]] = None,
        raw_data: Optional[bytes] = None,
    ) -> Any:
        _, data = self.request(endpoint, method="POST", params=params, json_data=json_data, raw_data=raw_data)
        return data

    def download_file(
        self,
        endpoint: str,
        method: str = "POST",
        params: Optional[dict[str, Any]] = None,
        json_data: Any = None,
        raw_data: Optional[bytes] = None,
        out_path: Optional[str | Path] = None,
    ) -> Tuple[bytes, Optional[Path], Dict[str, Any]]:
        """Download a file from a FlowHCM Download* endpoint.

        Supports both direct binary streams (e.g. PDF arraybuffer from DownloadPayslipReport)
        and FlowHCM's JSON ``{ "reportBytes": "<base64>" }`` envelope.
        """
        status, data, resp_headers = self.request_raw(
            endpoint=endpoint,
            method=method,
            params=params,
            json_data=json_data,
            raw_data=raw_data,
        )

        file_bytes = data
        meta: Dict[str, Any] = {"status": status, "content_type": resp_headers.get("content-type", "")}

        is_binary_magic = data.startswith((b"%PDF-", b"PK\x03\x04", b"\x89PNG", b"\xff\xd8\xff"))
        if not is_binary_magic:
            try:
                parsed = json.loads(data.decode("utf-8"))
                if isinstance(parsed, dict):
                    meta["response"] = {k: v for k, v in parsed.items() if k != "reportBytes"}
                    b64 = parsed.get("reportBytes")
                    if isinstance(b64, str) and b64.strip():
                        file_bytes = base64.b64decode(b64.strip())
                    elif b64 is None and parsed.get("code") not in (200, None):
                        raise FlowHCMAPIError(
                            parsed.get("message", "Download failed with empty reportBytes"),
                            status_code=status,
                            response_data=parsed,
                        )
                    elif b64 == "" or b64 is None:
                        raise FlowHCMAPIError(
                            parsed.get("message", "No file bytes returned by FlowHCM"),
                            status_code=status,
                            response_data=parsed,
                        )
            except (UnicodeDecodeError, json.JSONDecodeError):
                pass

        written_path: Optional[Path] = None
        if out_path is not None:
            written_path = Path(out_path).expanduser().resolve()
            written_path.parent.mkdir(parents=True, exist_ok=True)
            written_path.write_bytes(file_bytes)

        return file_bytes, written_path, meta

    @staticmethod
    def encode_attachment(file_path: str | Path) -> Tuple[str, str, str]:
        """Read a local file and return (base64_data, extension, filename) for FlowHCM uploads."""
        p = Path(file_path).expanduser().resolve()
        if not p.is_file():
            raise FileNotFoundError(f"Attachment file not found: {file_path}")
        raw = p.read_bytes()
        b64 = base64.b64encode(raw).decode("ascii")
        ext = p.suffix.lstrip(".").lower()
        return b64, ext, p.name

    def check_token_expiry(self, timezone: Optional[str] = None) -> dict[str, Any]:
        """Verify token validity using the User/CheckTokenExpiry endpoint."""
        tz = timezone or self.auth.timezone or "UTC"
        endpoint = f"User/CheckTokenExpiry?timeZone={urllib.parse.quote(tz)}&token={urllib.parse.quote(self.auth.token)}"
        status, data = self.request(endpoint, method="POST", raw_data=b"")
        return data if isinstance(data, dict) else {"status": status, "raw": data}

    @staticmethod
    def login(
        email: str,
        password: str,
        client_id: str,
        base_url: str,
        origin: str = "",
    ) -> Dict[str, Any]:
        """Directly authenticate against FlowHCM /User/Login to obtain a session token."""
        if not base_url or not client_id:
            raise ValueError("base_url and client_id are required to log in.")
        url = f"{base_url.rstrip('/')}/User/Login"
        payload = {
            "email": email,
            "password": password,
            "isLoginFromMobile": False,
            "mobileToken": "",
            "screenResolution": "1920x1080",
            "webFCMToken": "",
            "selectedLanguage": "en",
        }
        headers = {
            "accept": "application/json, text/plain, */*",
            "client_id": client_id,
            "content-type": "application/json",
            "user-agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
            ),
        }
        if origin:
            headers["origin"] = origin
            headers["referer"] = f"{origin.rstrip('/')}/"
        req = urllib.request.Request(url, data=json.dumps(payload).encode("utf-8"), method="POST", headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = resp.read()
                if data.startswith(b"\x1f\x8b"):
                    data = gzip.decompress(data)
                return json.loads(data.decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as e:
            raw_err = e.read()
            if raw_err.startswith(b"\x1f\x8b"):
                raw_err = gzip.decompress(raw_err)
            parsed = json.loads(raw_err.decode("utf-8", errors="replace"))
            msg = parsed.get("message") or str(parsed)
            errors = parsed.get("errors", [])
            if errors and isinstance(errors[0], dict):
                msg = errors[0].get("message", msg)
            raise FlowHCMAPIError(f"Login failed (HTTP {e.code}): {msg}", status_code=e.code, response_data=parsed)

    @staticmethod
    def verify_otp(
        otp: str,
        token: str,
        client_id: str,
        base_url: str,
        origin: str = "",
    ) -> Dict[str, Any]:
        """Verify an OTP code via /User/VerifyOTP."""
        if not base_url or not client_id:
            raise ValueError("base_url and client_id are required to verify OTP.")
        params = urllib.parse.urlencode({"otp": otp, "token": token})
        url = f"{base_url.rstrip('/')}/User/VerifyOTP?{params}"
        headers = {
            "accept": "application/json, text/plain, */*",
            "client_id": client_id,
            "content-type": "application/json",
            "user-agent": "Mozilla/5.0",
        }
        if origin:
            headers["origin"] = origin
            headers["referer"] = f"{origin.rstrip('/')}/"
        req = urllib.request.Request(url, data=b"", method="POST", headers=headers)
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
            if data.startswith(b"\x1f\x8b"):
                data = gzip.decompress(data)
            return json.loads(data.decode("utf-8", errors="replace"))

    @staticmethod
    def resend_otp(
        email: str,
        token: str,
        client_id: str,
        base_url: str,
        origin: str = "",
    ) -> Dict[str, Any]:
        """Resend login OTP via /User/ResendOTP."""
        if not base_url or not client_id:
            raise ValueError("base_url and client_id are required to resend OTP.")
        params = urllib.parse.urlencode({"email": email, "token": token})
        url = f"{base_url.rstrip('/')}/User/ResendOTP?{params}"
        headers = {
            "accept": "application/json, text/plain, */*",
            "client_id": client_id,
            "content-type": "application/json",
            "user-agent": "Mozilla/5.0",
        }
        if origin:
            headers["origin"] = origin
            headers["referer"] = f"{origin.rstrip('/')}/"
        req = urllib.request.Request(url, data=b"", method="POST", headers=headers)
        with urllib.request.urlopen(req, timeout=30) as resp:
            data = resp.read()
            if data.startswith(b"\x1f\x8b"):
                data = gzip.decompress(data)
            return json.loads(data.decode("utf-8", errors="replace"))

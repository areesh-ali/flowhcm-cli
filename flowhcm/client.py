"""FlowHCM API Client with automated gzip decompression, session headers, and error handling."""

from __future__ import annotations

import gzip
import json
import urllib.error
import urllib.parse
import urllib.request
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
    pass


class FlowHCMClient:
    """HTTP Client for interacting with FlowHCM REST endpoints."""

    def __init__(self, auth: AuthConfig, timeout: int = 30):
        self.auth = auth
        self.timeout = timeout
        self.base_url = auth.base_url.rstrip("/")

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
        url = f"{self.base_url}/{endpoint.lstrip('/')}"
        if params:
            url = f"{url}?{urllib.parse.urlencode(params)}"

        body: Optional[bytes] = None
        if json_data is not None:
            body = json.dumps(json_data).encode("utf-8")
        elif raw_data is not None:
            body = raw_data

        if custom_headers:
            headers = custom_headers
        else:
            headers = self.auth.headers(content_type=content_type if body is not None else "")

        req = urllib.request.Request(url, data=body, method=method, headers=headers)

        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = resp.read()
                if data.startswith(b"\x1f\x8b"):
                    data = gzip.decompress(data)
                text = data.decode("utf-8", errors="replace")
                try:
                    parsed = json.loads(text)
                except json.JSONDecodeError:
                    parsed = text
                return resp.status, parsed

        except urllib.error.HTTPError as e:
            raw_err = e.read()
            if raw_err.startswith(b"\x1f\x8b"):
                raw_err = gzip.decompress(raw_err)
            text_err = raw_err.decode("utf-8", errors="replace")
            try:
                parsed_err = json.loads(text_err)
            except json.JSONDecodeError:
                parsed_err = text_err

            if e.code == 401:
                raise TokenExpiredError(
                    "FlowHCM token is expired or unauthorized (HTTP 401).\n"
                    "Please log into FlowHCM web app and run:\n"
                    "  flowhcm auth set-curl \"<copied-curl>\"\n"
                    "or:\n"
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

    def get(self, endpoint: str, params: Optional[dict[str, Any]] = None) -> Any:
        _, data = self.request(endpoint, method="GET", params=params)
        return data

    def post(self, endpoint: str, json_data: Any = None, params: Optional[dict[str, Any]] = None, raw_data: Optional[bytes] = None) -> Any:
        _, data = self.request(endpoint, method="POST", params=params, json_data=json_data, raw_data=raw_data)
        return data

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

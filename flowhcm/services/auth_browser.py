"""Browser-assisted authentication and token refresh via Chrome DevTools Protocol."""

from __future__ import annotations

import json
import shutil
import time
from pathlib import Path
from typing import Any, Dict, Optional
from urllib.parse import urlparse

from ..config import config_dir
from ..core.cdp import (
    CDPWebSocket,
    close_cdp_browser,
    launch_cdp_browser,
    normalize_portal_origin,
)

# Endpoints that can return HTTP 200 even when the user is unauthenticated or logging out.
_NON_AUTH_API_SUFFIXES = (
    "/user/checktokenexpiry",
    "/user/login",
    "/user/logout",
    "/account/login",
)

_STORAGE_INSPECT_JS = """
(() => {
    try {
        const curRaw = window.localStorage.getItem('currentUser');
        const token = window.localStorage.getItem('token') || '';
        const cfg = window.serviceConfig || {};
        return JSON.stringify({
            token: token,
            currentUser: curRaw ? JSON.parse(curRaw) : null,
            devURL: cfg.devURL && cfg.devURL.value ? cfg.devURL.value : '',
            clientID: cfg.clientID && cfg.clientID.value ? cfg.clientID.value : ''
        });
    } catch (e) {
        return JSON.stringify({ error: String(e) });
    }
})()
""".strip()


def extract_base_api_url(request_url: str) -> str:
    """Return the API base URL ending at ``/api`` from an observed FlowHCM API URL."""
    parsed = urlparse(request_url.strip())
    if not parsed.scheme or not parsed.netloc:
        return ""
    path = parsed.path or ""
    idx = path.lower().find("/api")
    if idx == -1:
        return f"{parsed.scheme}://{parsed.netloc}"
    prefix = path[: idx + 4]
    return f"{parsed.scheme}://{parsed.netloc}{prefix}"


def _header_ci(headers: Dict[str, Any], name: str) -> str:
    target = name.lower()
    for k, v in headers.items():
        if str(k).lower() == target and v is not None:
            return str(v).strip()
    return ""


def _is_usable_token(token: str) -> bool:
    if not token:
        return False
    lower = token.lower()
    return lower not in ("undefined", "null", "none")


def extract_credentials_from_request(
    url: str,
    headers: Dict[str, Any],
    origin: str,
) -> Optional[Dict[str, str]]:
    """Extract FlowHCM ``FLOWHCM_*`` credentials from a captured API request's headers."""
    if not url or "/api/" not in url.lower():
        return None
    lower_url = url.lower().split("?", 1)[0]
    if any(lower_url.endswith(suffix) for suffix in _NON_AUTH_API_SUFFIXES):
        return None

    token = _header_ci(headers, "token")
    client_id = _header_ci(headers, "client_id")
    if not _is_usable_token(token) or not client_id:
        return None

    creds: Dict[str, str] = {
        "FLOWHCM_TOKEN": token,
        "FLOWHCM_CLIENT_ID": client_id,
        "FLOWHCM_BASE_URL": extract_base_api_url(url),
        "FLOWHCM_ORIGIN": origin.rstrip("/"),
    }

    current_user = _header_ci(headers, "currentuser")
    if current_user and current_user.lower() not in ("undefined", "null"):
        creds["FLOWHCM_CURRENT_USER"] = current_user

    auth_hdr = _header_ci(headers, "authorization")
    if auth_hdr and "undefined" not in auth_hdr.lower():
        creds["FLOWHCM_BASIC_AUTH"] = auth_hdr

    return creds


def parse_storage_snapshot(raw_json_str: str) -> Dict[str, str]:
    """Parse the FlowHCM ``localStorage`` + ``serviceConfig`` JSON snapshot."""
    if not raw_json_str:
        return {}
    try:
        payload = json.loads(raw_json_str)
    except (ValueError, TypeError):
        return {}
    if not isinstance(payload, dict) or payload.get("error"):
        return {}

    out: Dict[str, str] = {}
    token = str(payload.get("token") or "").strip()
    if _is_usable_token(token):
        out["FLOWHCM_TOKEN"] = token

    dev_url = str(payload.get("devURL") or "").strip()
    if dev_url:
        out["FLOWHCM_BASE_URL"] = dev_url.rstrip("/")

    client_id = str(payload.get("clientID") or "").strip()
    if client_id:
        out["FLOWHCM_CLIENT_ID"] = client_id

    cu = payload.get("currentUser")
    if isinstance(cu, dict):
        emp_id = cu.get("pkEmployeeID") or cu.get("employeeID") or cu.get("EmployeeID")
        if emp_id is not None and str(emp_id).strip():
            out["FLOWHCM_EMPLOYEE_ID"] = str(emp_id).strip()

        emp_name = cu.get("employeeName") or cu.get("EmployeeName") or cu.get("fullName")
        if emp_name and str(emp_name).strip():
            out["FLOWHCM_EMPLOYEE_NAME"] = str(emp_name).strip()

        rights = cu.get("userRights")
        if isinstance(rights, list):
            out["FLOWHCM_CURRENT_USER"] = str(len(rights))

    return out


def _read_storage_credentials(ws: CDPWebSocket, timeout: float = 4.0) -> Dict[str, str]:
    """Run ``Runtime.evaluate`` inside the page and ignore interleaved CDP events."""
    cmd_id = ws.send_command(
        "Runtime.evaluate",
        {"expression": _STORAGE_INSPECT_JS, "returnByValue": True},
    )
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        remaining = max(0.2, deadline - time.monotonic())
        msg = ws.recv_json(timeout=min(remaining, 1.0))
        if msg is None:
            continue
        if msg.get("id") == cmd_id:
            if msg.get("error"):
                return {}
            val = msg.get("result", {}).get("result", {}).get("value")
            if isinstance(val, str):
                return parse_storage_snapshot(val)
            return {}
    return {}


def default_browser_profile_dir(profile_name: Optional[str] = None) -> Path:
    """Return persistent browser profile directory under FlowHCM config dir."""
    suffix = f"browser-profile-{profile_name}" if profile_name else "browser-profile"
    return config_dir() / suffix


def capture_browser_auth(
    domain_or_url: str,
    *,
    profile_dir: Optional[Path] = None,
    timeout_seconds: float = 300.0,
    existing_token: str = "",
    force_new_login: bool = False,
) -> Dict[str, str]:
    """Open the FlowHCM portal in Chrome, capture authenticated API credentials, and close Chrome.

    Parameters
    ----------
    domain_or_url:
        FlowHCM portal domain or URL (e.g. ``futurenostics.flowhcm.com``).
    profile_dir:
        Chrome ``--user-data-dir`` path. Defaults to persistent profile under config dir.
    timeout_seconds:
        Max wait time for the user to finish signing in.
    existing_token:
        Optional previously known expired token; if seen, wait for a fresh token when
        ``force_new_login`` is True, or still accept a valid HTTP 200 response if the
        server validates it.
    force_new_login:
        If True, clear the browser profile directory before launching so cookies/localStorage
        start fresh and prompt for a full login.
    """
    origin = normalize_portal_origin(domain_or_url)
    target_profile = profile_dir or default_browser_profile_dir()
    if force_new_login and target_profile.exists():
        shutil.rmtree(target_profile, ignore_errors=True)
    target_profile.mkdir(parents=True, exist_ok=True)

    proc = None
    ws: Optional[CDPWebSocket] = None
    pending_requests: Dict[str, Dict[str, str]] = {}

    try:
        proc, ws_url = launch_cdp_browser(origin, target_profile)
        ws = CDPWebSocket(ws_url, timeout=2.0)
        ws.call("Network.enable", {}, timeout=5.0)
        ws.call("Page.enable", {}, timeout=5.0)

        deadline = time.monotonic() + timeout_seconds
        while time.monotonic() < deadline:
            if proc.poll() is not None:
                raise RuntimeError("Browser window was closed before login completed.")

            msg = ws.recv_json(timeout=1.0)
            if not msg:
                continue

            method = msg.get("method")
            params = msg.get("params") or {}

            if method == "Network.requestWillBeSent":
                req = params.get("request") or {}
                req_id = params.get("requestId")
                creds = extract_credentials_from_request(
                    req.get("url", ""),
                    req.get("headers") or {},
                    origin,
                )
                if req_id and creds:
                    if force_new_login and existing_token and creds["FLOWHCM_TOKEN"] == existing_token:
                        continue
                    pending_requests[str(req_id)] = creds

            elif method == "Network.responseReceived":
                req_id = str(params.get("requestId") or "")
                creds = pending_requests.pop(req_id, None)
                if not creds:
                    continue
                status = int((params.get("response") or {}).get("status") or 0)
                if 200 <= status < 300:
                    storage_creds = _read_storage_credentials(ws)
                    merged = dict(storage_creds)
                    merged.update(creds)
                    merged.setdefault("FLOWHCM_ORIGIN", origin.rstrip("/"))
                    return merged

            elif method == "Network.loadingFailed":
                req_id = str(params.get("requestId") or "")
                pending_requests.pop(req_id, None)

        raise TimeoutError(
            f"Timed out after {int(timeout_seconds)}s waiting for authenticated FlowHCM request."
        )
    finally:
        if proc is not None:
            close_cdp_browser(proc, ws)
        elif ws is not None:
            ws.close()

"""Configuration loader and multi-profile credential manager for FlowHCM."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any, List, Optional

DEFAULT_TIMEZONE = "UTC"
DEFAULT_SHIFT_IN = "09:00:00"
DEFAULT_SHIFT_OUT = "18:00:00"
DEFAULT_SHIFT_OVERNIGHT = False


@dataclass
class AuthConfig:
    token: str
    client_id: str = ""
    current_user: str = ""
    employee_id: int = 0
    employee_name: str = ""
    basic_auth: str = "undefined"
    base_url: str = ""
    origin: str = ""
    timezone: str = DEFAULT_TIMEZONE
    shift_in: str = DEFAULT_SHIFT_IN
    shift_out: str = DEFAULT_SHIFT_OUT
    shift_overnight: bool = DEFAULT_SHIFT_OVERNIGHT
    env_file: Optional[Path] = None

    def headers(self, content_type: str = "application/json") -> dict[str, str]:
        hdrs: dict[str, str] = {
            "accept": "application/json, text/plain, */*",
            "client_id": self.client_id,
            "currentuser": str(self.current_user),
            "token": self.token,
            "user-agent": (
                "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36"
            ),
        }
        if self.origin:
            hdrs["origin"] = self.origin
            hdrs["referer"] = f"{self.origin.rstrip('/')}/"
        if self.basic_auth and self.basic_auth.lower() != "undefined":
            hdrs["authorization"] = f"Basic {self.basic_auth}"
        else:
            hdrs["authorization"] = "Basic undefined"
        if content_type:
            hdrs["content-type"] = content_type
        return hdrs


def config_dir() -> Path:
    """Return XDG-compatible FlowHCM config directory."""
    xdg = os.environ.get("XDG_CONFIG_HOME", "").strip()
    base = Path(xdg).expanduser() if xdg else Path.home() / ".config"
    return base / "flowhcm"


def profiles_dir() -> Path:
    """Return directory storing named FlowHCM environment profiles."""
    return config_dir() / "profiles"


def profile_env_path(profile_name: str) -> Path:
    """Return the .env path for a named profile."""
    clean = re.sub(r"[^a-zA-Z0-9._-]", "_", profile_name.strip())
    if not clean:
        raise ValueError("Profile name must not be empty.")
    return profiles_dir() / f"{clean}.env"


def list_profiles() -> List[str]:
    """List saved named profiles under ~/.config/flowhcm/profiles/."""
    pdir = profiles_dir()
    if not pdir.is_dir():
        return []
    return sorted(p.stem for p in pdir.glob("*.env") if p.is_file())


def get_active_profile_name() -> Optional[str]:
    """Read active profile name if configured via ~/.config/flowhcm/active_profile."""
    marker = config_dir() / "active_profile"
    if marker.is_file():
        name = marker.read_text(encoding="utf-8").strip()
        if name:
            return name
    return None


def set_active_profile(profile_name: Optional[str]) -> None:
    """Set or clear the active named profile."""
    marker = config_dir() / "active_profile"
    if not profile_name:
        if marker.exists():
            marker.unlink()
        return
    marker.parent.mkdir(parents=True, exist_ok=True)
    marker.write_text(profile_name.strip() + "\n", encoding="utf-8")


def find_env_file(
    explicit_path: Optional[str | Path] = None,
    profile: Optional[str] = None,
) -> Path:
    """Find the .env file in standard locations, named profile, or explicit path."""
    if explicit_path:
        return Path(explicit_path).expanduser().resolve()

    if profile:
        return profile_env_path(profile)

    active = get_active_profile_name()
    if active:
        active_path = profile_env_path(active)
        if active_path.is_file():
            return active_path

    repo_root = Path(__file__).parent.parent
    search_paths = [
        Path.cwd() / ".env",
        repo_root / ".env",
        config_dir() / ".env",
    ]
    for sp in search_paths:
        if sp.is_file():
            return sp

    # For new setups: write to ./.env if running inside a source checkout, else XDG config dir
    if (Path.cwd() / "flowhcm").is_dir():
        return Path.cwd() / ".env"
    if (repo_root / "pyproject.toml").is_file() and os.access(repo_root, os.W_OK):
        return repo_root / ".env"
    return config_dir() / ".env"


def load_env_file(path: Path) -> dict[str, str]:
    """Parse key=value pairs from a .env file without mutating global os.environ."""
    out: dict[str, str] = {}
    if not path.is_file():
        return out

    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, val = line.partition("=")
        key = key.strip()
        val = val.strip().strip("'").strip('"')
        if key:
            out[key] = val
    return out


def save_env_file(path: Path, updates: dict[str, str]) -> None:
    """Safely update or append key=value entries in a .env file with restrictive permissions."""
    path.parent.mkdir(parents=True, exist_ok=True)
    existing_lines = path.read_text(encoding="utf-8").splitlines() if path.is_file() else []
    new_lines: list[str] = []
    seen = set()

    for line in existing_lines:
        trimmed = line.strip()
        if trimmed and not trimmed.startswith("#") and "=" in trimmed:
            k, _, _ = trimmed.partition("=")
            k = k.strip()
            if k in updates:
                new_lines.append(f"{k}={updates[k]}")
                seen.add(k)
                continue
        new_lines.append(line)

    for k, v in updates.items():
        if k not in seen:
            new_lines.append(f"{k}={v}")

    path.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    try:
        os.chmod(path, 0o600)
    except OSError:
        pass


def parse_curl_command(curl_text: str) -> dict[str, str]:
    """Extract FlowHCM credentials and server configuration from a raw cURL command."""
    extracted: dict[str, str] = {}
    hdr_prefix = r"(?:-H|--header)\s*['\"]"

    # Extract Token: -H 'token: ...'
    m_token = re.search(hdr_prefix + r"token:\s*([^'\"]+)['\"]", curl_text, re.IGNORECASE)
    if m_token:
        extracted["FLOWHCM_TOKEN"] = m_token.group(1).strip()

    # Extract Current User: -H 'currentuser: ...'
    m_user = re.search(hdr_prefix + r"currentuser:\s*([^'\"]+)['\"]", curl_text, re.IGNORECASE)
    if m_user:
        extracted["FLOWHCM_CURRENT_USER"] = m_user.group(1).strip()

    # Extract Client ID: -H 'client_id: ...'
    m_client = re.search(hdr_prefix + r"client_id:\s*([^'\"]+)['\"]", curl_text, re.IGNORECASE)
    if m_client:
        extracted["FLOWHCM_CLIENT_ID"] = m_client.group(1).strip()

    # Extract Authorization: -H 'authorization: Basic ...'
    m_auth = re.search(hdr_prefix + r"authorization:\s*Basic\s+([^'\"]+)['\"]", curl_text, re.IGNORECASE)
    if m_auth:
        val = m_auth.group(1).strip()
        if val.lower() != "undefined":
            extracted["FLOWHCM_BASIC_AUTH"] = val

    # Extract Origin / Referer
    m_origin = re.search(hdr_prefix + r"origin:\s*([^'\"]+)['\"]", curl_text, re.IGNORECASE)
    if m_origin:
        extracted["FLOWHCM_ORIGIN"] = m_origin.group(1).strip().rstrip("/")
    else:
        m_ref = re.search(hdr_prefix + r"referer:\s*([^'\"]+)['\"]", curl_text, re.IGNORECASE)
        if m_ref:
            extracted["FLOWHCM_ORIGIN"] = m_ref.group(1).strip().rstrip("/")

    # Extract Base API URL from curl target URL (e.g. https://apiXX.flowhcm.com/api/...)
    m_url = re.search(r"(?:curl\s+(?:--url\s+)?|['\"])(https?://[^/'\"]+(?:/api)?)", curl_text)
    if m_url:
        base = m_url.group(1).rstrip("/")
        if not base.endswith("/api"):
            base = f"{base}/api"
        extracted["FLOWHCM_BASE_URL"] = base

    return extracted


def _parse_bool(val: str, default: bool = False) -> bool:
    if not val:
        return default
    return val.strip().lower() in ("1", "true", "yes", "y", "on")


def resolve_auth_config(
    explicit_env: Optional[str | Path] = None,
    profile: Optional[str] = None,
    token: Optional[str] = None,
    client_id: Optional[str] = None,
    current_user: Optional[str] = None,
    employee_id: Optional[int | str] = None,
    employee_name: Optional[str] = None,
    basic_auth: Optional[str] = None,
    base_url: Optional[str] = None,
    origin: Optional[str] = None,
    timezone: Optional[str] = None,
) -> AuthConfig:
    """Resolve configuration from CLI flags -> explicit env/profile or OS env -> .env -> defaults."""
    env_file = find_env_file(explicit_env, profile=profile)
    file_env = load_env_file(env_file)
    prefer_file = bool(explicit_env or profile)

    def pick(flag_val: Any, env_key: str, default: str = "") -> str:
        if flag_val is not None and str(flag_val).strip() != "":
            return str(flag_val).strip()
        if prefer_file:
            if env_key in file_env and file_env[env_key].strip() != "":
                return file_env[env_key].strip()
            if env_key in os.environ and os.environ[env_key].strip() != "":
                return os.environ[env_key].strip()
        else:
            if env_key in os.environ and os.environ[env_key].strip() != "":
                return os.environ[env_key].strip()
            if env_key in file_env and file_env[env_key].strip() != "":
                return file_env[env_key].strip()
        return default

    res_token = pick(token, "FLOWHCM_TOKEN")
    res_client_id = pick(client_id, "FLOWHCM_CLIENT_ID")
    res_current_user = pick(current_user, "FLOWHCM_CURRENT_USER")
    emp_id_raw = pick(employee_id, "FLOWHCM_EMPLOYEE_ID", "0")
    res_emp_id = int(emp_id_raw) if emp_id_raw.isdigit() else 0
    res_emp_name = pick(employee_name, "FLOWHCM_EMPLOYEE_NAME", "")
    res_basic_auth = pick(basic_auth, "FLOWHCM_BASIC_AUTH", "undefined")
    res_base_url = pick(base_url, "FLOWHCM_BASE_URL")
    res_origin = pick(origin, "FLOWHCM_ORIGIN")
    res_timezone = pick(timezone, "FLOWHCM_TIMEZONE", DEFAULT_TIMEZONE)
    res_shift_in = pick(None, "FLOWHCM_SHIFT_IN", DEFAULT_SHIFT_IN)
    res_shift_out = pick(None, "FLOWHCM_SHIFT_OUT", DEFAULT_SHIFT_OUT)
    res_shift_overnight = _parse_bool(pick(None, "FLOWHCM_SHIFT_OVERNIGHT", "false"), DEFAULT_SHIFT_OVERNIGHT)

    missing = []
    if not res_base_url:
        missing.append("FLOWHCM_BASE_URL")
    if not res_token:
        missing.append("FLOWHCM_TOKEN")
    if not res_client_id:
        missing.append("FLOWHCM_CLIENT_ID")

    if missing:
        raise ValueError(
            f"Missing required FlowHCM configuration: {', '.join(missing)}.\n"
            "Run the interactive setup wizard:\n"
            "  flowhcm init\n"
            "Or import directly from a browser DevTools cURL command:\n"
            "  flowhcm auth set-curl \"<copied-curl>\""
        )

    return AuthConfig(
        token=res_token,
        client_id=res_client_id,
        current_user=res_current_user,
        employee_id=res_emp_id,
        employee_name=res_emp_name,
        basic_auth=res_basic_auth,
        base_url=res_base_url,
        origin=res_origin,
        timezone=res_timezone,
        shift_in=res_shift_in,
        shift_out=res_shift_out,
        shift_overnight=res_shift_overnight,
        env_file=env_file,
    )

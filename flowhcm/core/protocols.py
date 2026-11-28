"""Dependency-inversion protocols for FlowHCM transport and authentication."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, Optional, Protocol, Tuple, runtime_checkable


@runtime_checkable
class FlowHCMTransport(Protocol):
    """Abstract transport interface implemented by FlowHCMClient and test doubles."""

    auth: Any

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
        """Perform an HTTP request and return (status_code, decoded_json_or_text)."""
        ...

    def get(self, endpoint: str, params: Optional[dict[str, Any]] = None) -> Any:
        """Perform an HTTP GET request and return decoded response."""
        ...

    def post(
        self,
        endpoint: str,
        json_data: Any = None,
        params: Optional[dict[str, Any]] = None,
        raw_data: Optional[bytes] = None,
    ) -> Any:
        """Perform an HTTP POST request and return decoded response."""
        ...

    def download_file(
        self,
        endpoint: str,
        method: str = "POST",
        params: Optional[dict[str, Any]] = None,
        json_data: Any = None,
        raw_data: Optional[bytes] = None,
        out_path: Optional[str | Path] = None,
    ) -> Tuple[bytes, Optional[Path], Dict[str, Any]]:
        """Download a binary/base64 report or attachment."""
        ...

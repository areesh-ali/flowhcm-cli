"""Zero-dependency Chrome DevTools Protocol (CDP) launcher and RFC 6455 WebSocket client."""

from __future__ import annotations

import base64
import hashlib
import json
import os
import shutil
import socket
import struct
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_WS_GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


def normalize_portal_origin(domain_or_url: str) -> str:
    """Normalize a portal domain or URL (e.g. 'futurenostics.flowhcm.com') into 'https://host'."""
    raw = (domain_or_url or "").strip()
    if not raw:
        raise ValueError("Portal domain or URL must not be empty.")
    if "://" not in raw:
        raw = f"https://{raw}"
    parsed = urllib.parse.urlparse(raw)
    hostname = parsed.hostname or ""
    if (
        not parsed.netloc
        or not hostname
        or any(ch.isspace() for ch in parsed.netloc)
        or (hostname != "localhost" and "." not in hostname)
        or any(ch in parsed.netloc for ch in "!@#$%^&*()")
    ):
        raise ValueError(f"Invalid portal domain or URL: '{domain_or_url}'")
    scheme = parsed.scheme if parsed.scheme in ("http", "https") else "https"
    return f"{scheme}://{parsed.netloc}".rstrip("/")


def find_browser_executable() -> Optional[Path]:
    """Locate an installed Chromium-based browser supporting Chrome DevTools Protocol."""
    candidates: List[Path] = []
    if sys.platform == "darwin":
        candidates.extend([
            Path("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"),
            Path("/Applications/Chromium.app/Contents/MacOS/Chromium"),
            Path("/Applications/Brave Browser.app/Contents/MacOS/Brave Browser"),
            Path("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"),
            Path.home() / "Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        ])
    elif sys.platform.startswith("win"):
        for env_key in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            base = os.environ.get(env_key, "")
            if base:
                bpath = Path(base)
                candidates.extend([
                    bpath / "Google/Chrome/Application/chrome.exe",
                    bpath / "Microsoft/Edge/Application/msedge.exe",
                    bpath / "BraveSoftware/Brave-Browser/Application/brave.exe",
                ])
    for exe_name in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "brave-browser", "microsoft-edge"):
        found = shutil.which(exe_name)
        if found:
            candidates.append(Path(found))

    for path in candidates:
        if path.is_file():
            return path
    return None


def _pick_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class CDPWebSocket:
    """Minimal RFC 6455 WebSocket client over stdlib socket for local CDP communication."""

    def __init__(self, ws_url: str, timeout: float = 5.0):
        parsed = urllib.parse.urlparse(ws_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 80
        path = parsed.path or "/"
        if parsed.query:
            path = f"{path}?{parsed.query}"

        self._sock = socket.create_connection((host, port), timeout=timeout)
        self._sock.settimeout(timeout)
        self._buf = bytearray()
        self._next_id = 1
        self._handshake(host, port, path)

    def _handshake(self, host: str, port: int, path: str) -> None:
        key = base64.b64encode(os.urandom(16)).decode("ascii")
        req = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        ).encode("ascii")
        self._sock.sendall(req)

        while b"\r\n\r\n" not in self._buf:
            chunk = self._sock.recv(4096)
            if not chunk:
                raise ConnectionError("CDP WebSocket closed during handshake.")
            self._buf.extend(chunk)

        sep = self._buf.index(b"\r\n\r\n") + 4
        hdr_bytes = bytes(self._buf[:sep])
        del self._buf[:sep]

        hdr_text = hdr_bytes.decode("latin1")
        if " 101 " not in hdr_text.splitlines()[0]:
            raise ConnectionError(f"CDP WebSocket handshake rejected: {hdr_text.splitlines()[0]}")
        expected_accept = base64.b64encode(hashlib.sha1((key + _WS_GUID).encode("ascii")).digest()).decode("ascii")
        if expected_accept not in hdr_text:
            raise ConnectionError("Invalid Sec-WebSocket-Accept from CDP endpoint.")

    def _read_exact(self, n: int) -> bytes:
        while len(self._buf) < n:
            chunk = self._sock.recv(max(4096, n - len(self._buf)))
            if not chunk:
                raise EOFError("CDP WebSocket connection closed.")
            self._buf.extend(chunk)
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def _send_frame(self, opcode: int, payload: bytes) -> None:
        mask = os.urandom(4)
        length = len(payload)
        header = bytearray([0x80 | opcode])
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", length))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", length))
        header.extend(mask)
        masked = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
        self._sock.sendall(bytes(header) + masked)

    def send_command(self, method: str, params: Optional[Dict[str, Any]] = None) -> int:
        cmd_id = self._next_id
        self._next_id += 1
        msg = json.dumps({"id": cmd_id, "method": method, "params": params or {}}).encode("utf-8")
        self._send_frame(0x1, msg)
        return cmd_id

    def recv_json(self, timeout: Optional[float] = None) -> Optional[Dict[str, Any]]:
        if timeout is not None:
            self._sock.settimeout(timeout)
        fragments = bytearray()
        while True:
            try:
                b1, b2 = self._read_exact(2)
            except socket.timeout:
                return None
            fin = (b1 & 0x80) != 0
            opcode = b1 & 0x0F
            masked = (b2 & 0x80) != 0
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._read_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._read_exact(8))[0]
            mask_key = self._read_exact(4) if masked else b""
            payload = self._read_exact(length)
            if masked:
                payload = bytes(b ^ mask_key[i % 4] for i, b in enumerate(payload))

            if opcode == 0x8:  # close
                raise EOFError("CDP WebSocket closed by browser.")
            if opcode == 0x9:  # ping
                self._send_frame(0xA, payload)
                continue
            if opcode == 0xA:  # pong
                continue
            if opcode in (0x1, 0x0):
                fragments.extend(payload)
                if fin:
                    return json.loads(fragments.decode("utf-8"))

    def call(self, method: str, params: Optional[Dict[str, Any]] = None, timeout: float = 5.0) -> Dict[str, Any]:
        """Send a CDP command and wait for its matching response (buffering nothing)."""
        cmd_id = self.send_command(method, params)
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            msg = self.recv_json(timeout=max(0.1, deadline - time.monotonic()))
            if msg and msg.get("id") == cmd_id:
                return msg
        raise TimeoutError(f"Timed out waiting for CDP response to {method}")

    def close(self) -> None:
        try:
            self._send_frame(0x8, b"")
        except Exception:
            pass
        try:
            self._sock.close()
        except Exception:
            pass


def launch_cdp_browser(
    url: str,
    profile_dir: Path,
    *,
    startup_timeout: float = 15.0,
) -> Tuple[subprocess.Popen, str]:
    """Launch a Chromium browser with remote debugging enabled and return (proc, page_ws_url)."""
    exe = find_browser_executable()
    if exe is None:
        raise RuntimeError(
            "No Chromium-based browser (Chrome, Chromium, Brave, Edge) found. "
            "Install Chrome or use `flowhcm auth set-curl` instead."
        )

    profile_dir.mkdir(parents=True, exist_ok=True)
    port = _pick_free_port()
    cmd = [
        str(exe),
        f"--remote-debugging-port={port}",
        f"--user-data-dir={profile_dir}",
        "--no-first-run",
        "--no-default-browser-check",
        "--new-window",
        url,
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    deadline = time.monotonic() + startup_timeout
    list_url = f"http://127.0.0.1:{port}/json/list"
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            raise RuntimeError("Browser exited unexpectedly before exposing DevTools endpoint.")
        try:
            with urllib.request.urlopen(list_url, timeout=1.0) as resp:
                targets = json.loads(resp.read().decode("utf-8"))
            for t in targets:
                if t.get("type") == "page" and t.get("webSocketDebuggerUrl"):
                    return proc, str(t["webSocketDebuggerUrl"])
        except (urllib.error.URLError, json.JSONDecodeError, OSError):
            time.sleep(0.2)

    close_cdp_browser(proc)
    raise RuntimeError("Timed out waiting for Chrome DevTools Protocol endpoint.")


def close_cdp_browser(proc: subprocess.Popen, ws: Optional[CDPWebSocket] = None) -> None:
    """Gracefully close a CDP-launched browser instance."""
    if ws is not None:
        try:
            ws.send_command("Browser.close")
        except Exception:
            pass
        ws.close()
    if proc.poll() is None:
        try:
            proc.wait(timeout=2.5)
        except subprocess.TimeoutExpired:
            proc.terminate()
            try:
                proc.wait(timeout=2.5)
            except subprocess.TimeoutExpired:
                proc.kill()

"""Zero-dependency stdio JSON-RPC 2.0 MCP server for FlowHCM."""

from __future__ import annotations

import json
import sys
from typing import Any, Callable, Dict, Optional, TextIO

from flowhcm import __version__
from flowhcm.client import FlowHCMClient
from flowhcm.config import resolve_auth_config
from flowhcm.mcp.registry import MCPToolRegistry, build_default_registry

PROTOCOL_VERSION = "2024-11-05"


class FlowHCMMCPServer:
    """Stdio JSON-RPC 2.0 server implementing MCP tools for FlowHCM."""

    def __init__(
        self,
        explicit_env: Optional[str] = None,
        profile: Optional[str] = None,
        client_factory: Optional[Callable[[], FlowHCMClient]] = None,
        registry: Optional[MCPToolRegistry] = None,
    ):
        self.explicit_env = explicit_env
        self.profile = profile
        self._client_factory = client_factory
        self._registry = registry or build_default_registry()

    def _get_client(self) -> FlowHCMClient:
        if self._client_factory is not None:
            return self._client_factory()
        auth = resolve_auth_config(explicit_env=self.explicit_env, profile=self.profile)
        return FlowHCMClient(auth)

    def call_tool(self, name: str, arguments: Optional[Dict[str, Any]] = None) -> Any:
        return self._registry.dispatch(name, self._get_client(), arguments)

    def handle_message(self, req: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """Handle a single JSON-RPC 2.0 request/notification."""
        method = req.get("method", "")
        req_id = req.get("id")
        params = req.get("params") or {}

        if method == "notifications/initialized" or req_id is None:
            return None

        if method == "initialize":
            return {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": PROTOCOL_VERSION,
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "flowhcm", "version": __version__},
                },
            }

        if method == "ping":
            return {"jsonrpc": "2.0", "id": req_id, "result": {}}

        if method == "tools/list":
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": self._registry.schemas()}}

        if method == "tools/call":
            tool_name = params.get("name", "")
            tool_args = params.get("arguments") or {}
            try:
                res = self.call_tool(tool_name, tool_args)
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": json.dumps(res, indent=2, default=str)}],
                        "isError": False,
                    },
                }
            except Exception as exc:
                return {
                    "jsonrpc": "2.0",
                    "id": req_id,
                    "result": {
                        "content": [{"type": "text", "text": str(exc)}],
                        "isError": True,
                    },
                }

        return {
            "jsonrpc": "2.0",
            "id": req_id,
            "error": {"code": -32601, "message": f"Method not found: {method}"},
        }

    def serve_stdio(self, stdin: Optional[TextIO] = None, stdout: Optional[TextIO] = None) -> int:
        """Run blocking stdio JSON-RPC loop until EOF."""
        in_stream = stdin or sys.stdin
        out_stream = stdout or sys.stdout
        for raw_line in in_stream:
            line = raw_line.strip()
            if not line:
                continue
            try:
                req = json.loads(line)
            except json.JSONDecodeError as exc:
                err = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": f"Parse error: {exc}"}}
                out_stream.write(json.dumps(err) + "\n")
                out_stream.flush()
                continue
            resp = self.handle_message(req)
            if resp is not None:
                out_stream.write(json.dumps(resp, default=str) + "\n")
                out_stream.flush()
        return 0

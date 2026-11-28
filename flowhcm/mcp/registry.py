"""Declarative MCP tool registry following the Open/Closed Principle."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable, Dict, Iterable, List, Optional

from flowhcm.core.protocols import FlowHCMTransport

MCPHandler = Callable[[FlowHCMTransport, Dict[str, Any]], Any]


@dataclass(frozen=True)
class MCPTool:
    """Self-describing MCP tool binding schema metadata directly to its handler."""

    name: str
    description: str
    properties: Dict[str, Any]
    handler: MCPHandler
    required: List[str] = field(default_factory=list)
    read_only: bool = True

    def to_schema(self) -> Dict[str, Any]:
        """Serialize tool metadata into MCP tools/list JSON schema format."""
        return {
            "name": self.name,
            "description": self.description,
            "inputSchema": {
                "type": "object",
                "properties": self.properties,
                "required": list(self.required),
            },
            "annotations": {
                "readOnlyHint": self.read_only,
                "destructiveHint": False,
            },
        }


class MCPToolRegistry:
    """Registry mapping MCP tool names to schemas and execution handlers."""

    def __init__(self) -> None:
        self._tools: Dict[str, MCPTool] = {}

    def register(self, tool: MCPTool) -> None:
        self._tools[tool.name] = tool

    def register_many(self, tools: Iterable[MCPTool]) -> None:
        for t in tools:
            self.register(t)

    def schemas(self) -> List[Dict[str, Any]]:
        return [t.to_schema() for t in self._tools.values()]

    def dispatch(self, name: str, client: FlowHCMTransport, arguments: Optional[Dict[str, Any]] = None) -> Any:
        tool = self._tools.get(name)
        if tool is None:
            raise ValueError(f"Unknown MCP tool: {name}")
        return tool.handler(client, arguments or {})


def build_default_registry() -> MCPToolRegistry:
    """Construct the complete FlowHCM MCP tool registry."""
    from flowhcm.mcp.tools_admin import get_admin_and_dashboard_tools
    from flowhcm.mcp.tools_ess import get_ess_tools

    reg = MCPToolRegistry()
    reg.register_many(get_ess_tools())
    reg.register_many(get_admin_and_dashboard_tools())
    return reg


def get_mcp_tools() -> List[Dict[str, Any]]:
    """Return all MCP tool specifications exposed by FlowHCM."""
    return build_default_registry().schemas()

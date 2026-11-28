"""MCP (Model Context Protocol) package for FlowHCM."""

from flowhcm.mcp.registry import MCPTool, MCPToolRegistry, build_default_registry, get_mcp_tools
from flowhcm.mcp.server import PROTOCOL_VERSION, FlowHCMMCPServer

__all__ = [
    "PROTOCOL_VERSION",
    "MCPTool",
    "MCPToolRegistry",
    "build_default_registry",
    "get_mcp_tools",
    "FlowHCMMCPServer",
]

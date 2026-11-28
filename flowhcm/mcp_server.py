"""Backward-compatible facade for the FlowHCM stdio MCP server."""

from flowhcm.mcp import PROTOCOL_VERSION, FlowHCMMCPServer, get_mcp_tools

__all__ = ["PROTOCOL_VERSION", "FlowHCMMCPServer", "get_mcp_tools"]

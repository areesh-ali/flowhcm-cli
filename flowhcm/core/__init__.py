"""Core abstractions, protocols, and shared response utilities for FlowHCM."""

from flowhcm.core.protocols import FlowHCMTransport
from flowhcm.core.response import (
    execute_action,
    extract_approval_route,
    extract_response_message,
    extract_table_rows,
    is_api_success,
)

__all__ = [
    "FlowHCMTransport",
    "is_api_success",
    "extract_response_message",
    "extract_table_rows",
    "extract_approval_route",
    "execute_action",
]

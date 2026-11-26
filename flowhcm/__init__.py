"""FlowHCM Python SDK and CLI package."""

__version__ = "1.1.0"

from flowhcm.approvals import get_pending_approvals
from flowhcm.client import FlowHCMAPIError, FlowHCMClient, TokenExpiredError
from flowhcm.config import AuthConfig, resolve_auth_config
from flowhcm.expense import list_expenses, submit_expense
from flowhcm.ticket import list_tickets, submit_ticket

__all__ = [
    "FlowHCMClient",
    "AuthConfig",
    "resolve_auth_config",
    "FlowHCMAPIError",
    "TokenExpiredError",
    "list_expenses",
    "submit_expense",
    "list_tickets",
    "submit_ticket",
    "get_pending_approvals",
]


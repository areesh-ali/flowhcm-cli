"""Zero-dependency stdio Model Context Protocol (MCP) server for FlowHCM."""

from __future__ import annotations

import json
import sys
from datetime import date, datetime
from typing import Any, Callable, Dict, List, Optional, TextIO

from flowhcm import __version__
from flowhcm.approvals import (
    process_attendance_approval,
    process_employee_approval,
    process_expense_approval,
    process_leave_approval,
    process_training_approval,
)
from flowhcm.attendance import (
    get_attendance_flags,
    get_missing_attendance_days,
    punch_attendance,
    submit_attendance_batch,
    submit_remote_work,
)
from flowhcm.client import FlowHCMClient
from flowhcm.cockpit import get_today_snapshot, get_unified_inbox
from flowhcm.config import resolve_auth_config
from flowhcm.expense import list_expenses
from flowhcm.leave import get_leave_balances, get_leave_day_count, get_leave_requests, resolve_leave_quota, submit_leave_request
from flowhcm.models import ShiftConfig, parse_date
from flowhcm.notifications import get_notifications, mark_notifications_read
from flowhcm.payroll import get_payslip_records
from flowhcm.profile import get_employee_assets
from flowhcm.team import get_team_members
from flowhcm.ticket import list_tickets, submit_ticket

PROTOCOL_VERSION = "2024-11-05"


def _tool_def(
    name: str,
    description: str,
    properties: Dict[str, Any],
    required: Optional[List[str]] = None,
    read_only: bool = True,
) -> Dict[str, Any]:
    return {
        "name": name,
        "description": description,
        "inputSchema": {
            "type": "object",
            "properties": properties,
            "required": required or [],
        },
        "annotations": {
            "readOnlyHint": read_only,
            "destructiveHint": False,
        },
    }


def get_mcp_tools() -> List[Dict[str, Any]]:
    """Return all MCP tool specifications exposed by FlowHCM."""
    return [
        _tool_def("flowhcm_today", "Get consolidated daily FlowHCM cockpit snapshot (profile, missing days, leave balances, unread notifications, pending approvals).", {
            "year": {"type": "integer"},
            "month": {"type": "integer"},
        }),
        _tool_def("flowhcm_auth_status", "Verify current FlowHCM session token validity.", {}),
        _tool_def("flowhcm_attendance_status", "Get monthly attendance calendar flags and worked hours.", {
            "year": {"type": "integer"},
            "month": {"type": "integer"},
        }),
        _tool_def("flowhcm_attendance_missing", "List absent days in a month without an active attendance request.", {
            "year": {"type": "integer"},
            "month": {"type": "integer"},
        }),
        _tool_def("flowhcm_leave_balance", "Get current leave quotas and remaining balances.", {}),
        _tool_def("flowhcm_leave_check_days", "Preview effective leave days and sandwich-day rules before submitting.", {
            "leave_type": {"type": "string"},
            "from_date": {"type": "string", "description": "YYYY-MM-DD"},
            "to_date": {"type": "string", "description": "YYYY-MM-DD"},
        }, required=["leave_type", "from_date"]),
        _tool_def("flowhcm_leave_list", "List recent submitted leave requests.", {
            "page_size": {"type": "integer", "default": 20},
        }),
        _tool_def("flowhcm_expense_list", "List submitted expense reimbursement claims.", {
            "page_size": {"type": "integer", "default": 20},
        }),
        _tool_def("flowhcm_ticket_list", "List HelpDesk support tickets.", {
            "page_size": {"type": "integer", "default": 20},
        }),
        _tool_def("flowhcm_inbox", "Get unified actionable inbox (pending approvals across modules plus unread notifications).", {}),
        _tool_def("flowhcm_notifications_list", "List FlowHCM notifications.", {
            "include_all": {"type": "boolean", "default": False},
        }),
        _tool_def("flowhcm_payroll_list", "List available monthly payslip metadata.", {}),
        _tool_def("flowhcm_team_list", "List active team members.", {}),
        _tool_def("flowhcm_profile_assets", "List company assets assigned to the employee.", {}),
        _tool_def(
            "flowhcm_attendance_punch",
            "Clock in or clock out on FlowHCM web attendance. Defaults to dry_run=true for safety.",
            {
                "punch_type": {"type": "string", "enum": ["in", "out"], "default": "in"},
                "remarks": {"type": "string", "default": "Web Clock Punch"},
                "work_from": {"type": "string", "default": "Office"},
                "dry_run": {"type": "boolean", "default": True},
            },
            read_only=False,
        ),
        _tool_def(
            "flowhcm_attendance_remote",
            "Submit a Remote Work / WFH log. Defaults to dry_run=true for safety.",
            {
                "work_date": {"type": "string", "description": "YYYY-MM-DD (defaults to today)"},
                "remarks": {"type": "string", "default": "Work from home"},
                "dry_run": {"type": "boolean", "default": True},
            },
            read_only=False,
        ),
        _tool_def(
            "flowhcm_attendance_auto_fill",
            "Auto-fill missing absent days for a month using configured shift. Defaults to dry_run=true for safety.",
            {
                "year": {"type": "integer"},
                "month": {"type": "integer"},
                "reason": {"type": "string", "default": ""},
                "dry_run": {"type": "boolean", "default": True},
            },
            read_only=False,
        ),
        _tool_def(
            "flowhcm_leave_submit",
            "Submit a leave request with automatic quota resolution. Defaults to dry_run=true for safety.",
            {
                "leave_type": {"type": "string"},
                "from_date": {"type": "string"},
                "to_date": {"type": "string"},
                "reason": {"type": "string"},
                "dry_run": {"type": "boolean", "default": True},
            },
            required=["leave_type", "from_date"],
            read_only=False,
        ),
        _tool_def(
            "flowhcm_ticket_submit",
            "Create a new HelpDesk support ticket. Defaults to dry_run=true for safety.",
            {
                "title": {"type": "string"},
                "description": {"type": "string"},
                "category_id": {"type": "integer", "default": 0},
                "priority_id": {"type": "integer", "default": 1},
                "dry_run": {"type": "boolean", "default": True},
            },
            required=["title", "description"],
            read_only=False,
        ),
        _tool_def(
            "flowhcm_approval_decide",
            "Approve or reject a pending request (attendance, leave, expense, training, employee). Defaults to dry_run=true for safety.",
            {
                "request_type": {"type": "string", "enum": ["attendance", "leave", "expense", "training", "employee"]},
                "request_id": {"type": "integer"},
                "action": {"type": "string", "enum": ["Approved", "Rejected"]},
                "comments": {"type": "string", "default": "Processed via FlowHCM MCP"},
                "dry_run": {"type": "boolean", "default": True},
            },
            required=["request_type", "request_id", "action"],
            read_only=False,
        ),
        _tool_def(
            "flowhcm_notification_mark_read",
            "Mark notification IDs as read. Defaults to dry_run=true for safety.",
            {
                "notification_ids": {"type": "array", "items": {"type": "integer"}},
                "dry_run": {"type": "boolean", "default": True},
            },
            required=["notification_ids"],
            read_only=False,
        ),
    ]


class FlowHCMMCPServer:
    """Stdio JSON-RPC 2.0 server implementing MCP tools for FlowHCM."""

    def __init__(
        self,
        explicit_env: Optional[str] = None,
        profile: Optional[str] = None,
        client_factory: Optional[Callable[[], FlowHCMClient]] = None,
    ):
        self.explicit_env = explicit_env
        self.profile = profile
        self._client_factory = client_factory

    def _get_client(self) -> FlowHCMClient:
        if self._client_factory is not None:
            return self._client_factory()
        auth = resolve_auth_config(explicit_env=self.explicit_env, profile=self.profile)
        return FlowHCMClient(auth)

    def call_tool(self, name: str, arguments: Optional[Dict[str, Any]] = None) -> Any:
        args = arguments or {}
        client = self._get_client()
        now = datetime.now()

        if name == "flowhcm_today":
            return get_today_snapshot(client, year=args.get("year"), month=args.get("month"))
        if name == "flowhcm_auth_status":
            return client.check_token_expiry()
        if name == "flowhcm_attendance_status":
            yr = int(args.get("year") or now.year)
            mo = int(args.get("month") or now.month)
            return [f.raw_item for f in get_attendance_flags(client, yr, mo)]
        if name == "flowhcm_attendance_missing":
            yr = int(args.get("year") or now.year)
            mo = int(args.get("month") or now.month)
            missing, _ = get_missing_attendance_days(client, yr, mo)
            return {"year": yr, "month": mo, "missing_dates": [d.strftime("%Y-%m-%d") for d in missing]}
        if name == "flowhcm_leave_balance":
            return [b.raw_data for b in get_leave_balances(client)]
        if name == "flowhcm_leave_check_days":
            quota = resolve_leave_quota(client, str(args["leave_type"]))
            if not quota:
                raise ValueError(f"Unknown leave type: {args['leave_type']}")
            res = get_leave_day_count(
                client,
                from_date=args["from_date"],
                to_date=args.get("to_date"),
                leave_type_id=quota.leave_type_id,
            )
            return {
                "leave_type": quota.leave_type_name,
                "balance": quota.balance,
                "club_count": res.club_count,
                "sandwich_count": res.sandwich_count,
                "message": res.message,
            }
        if name == "flowhcm_leave_list":
            return [r.raw_data for r in get_leave_requests(client, page_size=int(args.get("page_size") or 20))]
        if name == "flowhcm_expense_list":
            return [r.raw_data for r in list_expenses(client, page_size=int(args.get("page_size") or 20))]
        if name == "flowhcm_ticket_list":
            return [r.raw_data for r in list_tickets(client, page_size=int(args.get("page_size") or 20))]
        if name == "flowhcm_inbox":
            inbox = get_unified_inbox(client)
            return {
                "total_items": inbox["total_items"],
                "approvals": {k: [i.__dict__ for i in v] for k, v in inbox["approvals"].items()},
                "notifications": [n.__dict__ for n in inbox["notifications"]],
                "warnings": inbox["warnings"],
            }
        if name == "flowhcm_notifications_list":
            return [n.__dict__ for n in get_notifications(client, include_all=bool(args.get("include_all", False)))]
        if name == "flowhcm_payroll_list":
            return [p.raw_data for p in get_payslip_records(client)]
        if name == "flowhcm_team_list":
            return [m.raw_data for m in get_team_members(client)]
        if name == "flowhcm_profile_assets":
            return [a.__dict__ for a in get_employee_assets(client)]
        if name == "flowhcm_attendance_punch":
            dry = bool(args.get("dry_run", True))
            ok, msg = punch_attendance(
                client,
                punch_type=str(args.get("punch_type", "in")),
                remarks=str(args.get("remarks", "Web Clock Punch")),
                work_from=str(args.get("work_from", "Office")),
                dry_run=dry,
            )
            return {"ok": ok, "dry_run": dry, "message": msg}
        if name == "flowhcm_attendance_remote":
            dry = bool(args.get("dry_run", True))
            wd = parse_date(args["work_date"]) if args.get("work_date") else date.today()
            ok, msg = submit_remote_work(client, work_day=wd, remarks=str(args.get("remarks", "Work from home")), dry_run=dry)
            return {"ok": ok, "dry_run": dry, "message": msg}
        if name == "flowhcm_attendance_auto_fill":
            dry = bool(args.get("dry_run", True))
            yr = int(args.get("year") or now.year)
            mo = int(args.get("month") or now.month)
            missing, _ = get_missing_attendance_days(client, yr, mo)
            shift = ShiftConfig.from_auth(client.auth)
            ok_cnt, fail_cnt = submit_attendance_batch(
                client,
                missing,
                shift,
                reason=str(args.get("reason", "")),
                dry_run=dry,
            )
            return {"dry_run": dry, "missing_count": len(missing), "succeeded": ok_cnt, "failed": fail_cnt}
        if name == "flowhcm_leave_submit":
            dry = bool(args.get("dry_run", True))
            ok, msg, lid = submit_leave_request(
                client,
                leave_type_query=str(args["leave_type"]),
                from_date=str(args["from_date"]),
                to_date=args.get("to_date"),
                reason=args.get("reason"),
                dry_run=dry,
            )
            return {"ok": ok, "dry_run": dry, "leave_id": lid, "message": msg}
        if name == "flowhcm_ticket_submit":
            dry = bool(args.get("dry_run", True))
            ok, msg, tid = submit_ticket(
                client,
                title=str(args["title"]),
                description=str(args["description"]),
                category_id=int(args.get("category_id") or 0),
                priority_id=int(args.get("priority_id") or 1),
                dry_run=dry,
            )
            return {"ok": ok, "dry_run": dry, "ticket_id": tid, "message": msg}
        if name == "flowhcm_approval_decide":
            dry = bool(args.get("dry_run", True))
            rtype = str(args["request_type"]).lower()
            rid = int(args["request_id"])
            action = str(args["action"])
            comments = str(args.get("comments", "Processed via FlowHCM MCP"))
            if rtype == "leave":
                ok, msg = process_leave_approval(client, rid, action=action, comments=comments, dry_run=dry)
            elif rtype == "attendance":
                ok, msg = process_attendance_approval(client, rid, action=action, comments=comments, dry_run=dry)
            elif rtype == "expense":
                ok, msg = process_expense_approval(client, rid, action=action, comments=comments, dry_run=dry)
            elif rtype == "training":
                ok, msg = process_training_approval(client, rid, action=action, comments=comments, dry_run=dry)
            else:
                ok, msg = process_employee_approval(client, rid, action=action, comments=comments, dry_run=dry)
            return {"ok": ok, "dry_run": dry, "message": msg}
        if name == "flowhcm_notification_mark_read":
            dry = bool(args.get("dry_run", True))
            ids = [int(x) for x in args.get("notification_ids", [])]
            ok, msg = mark_notifications_read(client, ids, dry_run=dry)
            return {"ok": ok, "dry_run": dry, "message": msg}

        raise ValueError(f"Unknown MCP tool: {name}")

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
            return {"jsonrpc": "2.0", "id": req_id, "result": {"tools": get_mcp_tools()}}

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

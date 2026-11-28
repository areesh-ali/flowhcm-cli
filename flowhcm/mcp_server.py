"""Zero-dependency stdio Model Context Protocol (MCP) server for FlowHCM."""

from __future__ import annotations

import json
import sys
from datetime import date, datetime
from typing import Any, Callable, Dict, List, Optional, TextIO

from flowhcm import __version__
from flowhcm.admin import (
    get_employee_detail,
    list_amend_attendance,
    list_attendance_close,
    list_day_close,
    list_departments,
    list_employees,
    list_gazetted_holidays,
    list_holidays,
    list_month_close,
    list_system_logs,
    send_absent_days_email,
    send_missing_attendance_email,
    unblock_user,
    update_leave_quota,
)
from flowhcm.approvals import (
    process_attendance_approval,
    process_employee_approval,
    process_expense_approval,
    process_leave_approval,
    process_payroll_approval,
    process_performance_approval,
    process_recruitment_approval,
    process_training_approval,
)
from flowhcm.attendance import (
    get_attendance_flags,
    get_current_shift,
    get_missing_attendance_days,
    list_exemption_requests,
    list_remote_work_requests,
    list_shift_requests,
    punch_attendance,
    submit_attendance_batch,
    submit_exemption_request,
    submit_remote_work,
)
from flowhcm.client import FlowHCMClient
from flowhcm.cockpit import get_today_snapshot, get_unified_inbox
from flowhcm.config import resolve_auth_config
from flowhcm.dashboard import (
    fetch_dashboard_panel,
    get_helpdesk_dashboard,
    get_payroll_stats_dashboard,
    get_recruitment_dashboard,
    list_dashboard_panels,
)
from flowhcm.expense import list_expenses
from flowhcm.leave import get_leave_balances, get_leave_day_count, get_leave_requests, resolve_leave_quota, submit_leave_request
from flowhcm.models import ShiftConfig, parse_date
from flowhcm.notifications import get_notifications, mark_notifications_read
from flowhcm.payroll import get_payslip_records
from flowhcm.payroll_requests import (
    cancel_payroll_request,
    get_advance_salary_history,
    get_loan_balance,
    get_overtime_hours_data,
    list_advance_salary_requests,
    list_loan_adjustments,
    list_loan_requests,
    list_overtime_requests,
    submit_advance_salary_request,
    submit_loan_request,
    submit_overtime_request,
)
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
        _tool_def("flowhcm_attendance_exemption_list", "List submitted attendance exemption requests.", {
            "page_size": {"type": "integer", "default": 30},
        }),
        _tool_def("flowhcm_attendance_shift_list", "List submitted shift requests.", {
            "page_size": {"type": "integer", "default": 30},
        }),
        _tool_def("flowhcm_attendance_shift_current", "Get current assigned employee shift.", {
            "employee_id": {"type": "integer"},
        }),
        _tool_def("flowhcm_attendance_remote_list", "List submitted remote work requests.", {
            "page_size": {"type": "integer", "default": 30},
        }),
        _tool_def("flowhcm_overtime_list", "List submitted overtime requests.", {
            "page_size": {"type": "integer", "default": 50},
            "employee_id": {"type": "integer"},
        }),
        _tool_def("flowhcm_overtime_hours", "Calculate eligible overtime hours and day type (weekday/holiday/gazetted/special) for a date.", {
            "ot_date": {"type": "string", "description": "YYYY-MM-DD or DD/Mon/YYYY"},
            "employee_id": {"type": "integer"},
        }, required=["ot_date"]),
        _tool_def("flowhcm_payroll_advance_list", "List advance salary requests.", {
            "page_size": {"type": "integer", "default": 30},
            "employee_id": {"type": "integer"},
        }),
        _tool_def("flowhcm_payroll_advance_history", "Get advance salary history for an employee.", {
            "employee_id": {"type": "integer"},
        }),
        _tool_def("flowhcm_payroll_loan_list", "List loan requests.", {
            "page_size": {"type": "integer", "default": 30},
            "employee_id": {"type": "integer"},
        }),
        _tool_def("flowhcm_payroll_loan_balance", "Get current loan balance for an employee.", {
            "employee_id": {"type": "integer"},
        }),
        _tool_def("flowhcm_payroll_loan_adjustments", "List loan adjustment / payment exemption requests.", {
            "page_size": {"type": "integer", "default": 30},
            "employee_id": {"type": "integer"},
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
        # --- Dashboard Tools ---
        _tool_def("flowhcm_dashboard_catalog", "List all 50+ supported ESS, company attendance, HelpDesk, recruitment, and payroll dashboard panels.", {}),
        _tool_def("flowhcm_dashboard_panel", "Fetch any FlowHCM dashboard panel by slug (see flowhcm_dashboard_catalog).", {
            "panel": {"type": "string", "description": "Dashboard panel slug e.g. company-attendance, quick-view, helpdesk, employee-matrices"},
            "date": {"type": "string", "description": "YYYY-MM-DD"},
            "from_date": {"type": "string", "description": "YYYY-MM-DD"},
            "to_date": {"type": "string", "description": "YYYY-MM-DD"},
            "month": {"type": "integer"},
            "year": {"type": "integer"},
            "department_id": {"type": "integer"},
            "station_id": {"type": "integer"},
            "employee_id": {"type": "integer"},
            "page": {"type": "integer", "default": 1},
        }, required=["panel"]),
        _tool_def("flowhcm_dashboard_helpdesk", "Get HelpDesk dashboard analytics (overview or grouped by station/department/subdept/group/category/type/agent).", {
            "breakdown": {"type": "string", "enum": ["overview", "station", "department", "subdept", "group", "category", "type", "agent"], "default": "overview"},
            "from_date": {"type": "string"},
            "to_date": {"type": "string"},
            "department_id": {"type": "integer"},
            "station_id": {"type": "integer"},
        }),
        _tool_def("flowhcm_dashboard_recruitment", "Get aggregated recruitment dashboard (job requests, hiring, job posts, interviews, evaluations).", {
            "month": {"type": "integer"},
            "year": {"type": "integer"},
            "department_id": {"type": "integer"},
            "station_id": {"type": "integer"},
        }),
        _tool_def("flowhcm_dashboard_payroll_stats", "Get aggregated company payroll analytics (station/department/designation spend & salary brackets).", {
            "month": {"type": "integer"},
            "year": {"type": "integer"},
            "department_id": {"type": "integer"},
            "station_id": {"type": "integer"},
        }),
        # --- Admin / HR Tools ---
        _tool_def("flowhcm_admin_employees", "Search and list employees in the company directory.", {
            "page": {"type": "integer", "default": 1},
            "page_size": {"type": "integer", "default": 30},
            "name": {"type": "string", "default": ""},
            "code": {"type": "string", "default": ""},
            "department_id": {"type": "integer", "default": 0},
            "station_id": {"type": "integer", "default": 0},
        }),
        _tool_def("flowhcm_admin_employee_detail", "Get full employee detail record by employee ID.", {
            "employee_id": {"type": "integer"},
        }, required=["employee_id"]),
        _tool_def("flowhcm_admin_departments", "List company departments.", {
            "name": {"type": "string", "default": ""},
            "page": {"type": "integer", "default": 1},
            "page_size": {"type": "integer", "default": 50},
        }),
        _tool_def("flowhcm_admin_holidays", "List company holidays / off-days.", {
            "year": {"type": "integer", "default": 0},
            "month": {"type": "integer", "default": 0},
        }),
        _tool_def("flowhcm_admin_gazetted_holidays", "List gazetted public holidays.", {
            "year": {"type": "integer", "default": 0},
            "month": {"type": "integer", "default": 0},
        }),
        _tool_def("flowhcm_admin_logs", "Query FlowHCM system logs (login, data, or exception).", {
            "log_type": {"type": "string", "enum": ["login", "data", "exception"], "default": "login"},
            "page": {"type": "integer", "default": 1},
            "page_size": {"type": "integer", "default": 30},
            "start_date": {"type": "string", "default": ""},
            "end_date": {"type": "string", "default": ""},
        }),
        _tool_def("flowhcm_admin_closing_status", "Inspect day-close, month-close, attendance-close, or amend-attendance grids.", {
            "kind": {"type": "string", "enum": ["day", "month", "attendance", "amend"], "default": "day"},
            "year": {"type": "integer", "default": 0},
            "month": {"type": "integer", "default": 0},
            "page_size": {"type": "integer", "default": 30},
        }),
        # --- Mutating Tools (default dry_run=True for safety) ---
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
            "flowhcm_attendance_exemption_submit",
            "Submit an attendance exemption request. Defaults to dry_run=true for safety.",
            {
                "exemption_date": {"type": "string", "description": "YYYY-MM-DD or DD/Mon/YYYY"},
                "reason": {"type": "string"},
                "flag_id": {"type": "integer", "default": 0},
                "reason_type_id": {"type": "integer", "default": 0},
                "dry_run": {"type": "boolean", "default": True},
            },
            required=["exemption_date", "reason"],
            read_only=False,
        ),
        _tool_def(
            "flowhcm_overtime_submit",
            "Submit an overtime request (auto-detects weekday/holiday/gazetted/special and hours if omitted). Defaults to dry_run=true for safety.",
            {
                "ot_date": {"type": "string", "description": "YYYY-MM-DD or DD/Mon/YYYY"},
                "title": {"type": "string"},
                "description": {"type": "string", "default": ""},
                "overtime_type": {"type": "string", "enum": ["weekday", "holiday", "gazetted", "special"]},
                "hours": {"type": "number"},
                "dry_run": {"type": "boolean", "default": True},
            },
            required=["ot_date", "title"],
            read_only=False,
        ),
        _tool_def(
            "flowhcm_payroll_advance_submit",
            "Submit an advance salary request. Defaults to dry_run=true for safety.",
            {
                "title": {"type": "string"},
                "amount": {"type": "number"},
                "request_date": {"type": "string"},
                "description": {"type": "string", "default": ""},
                "dry_run": {"type": "boolean", "default": True},
            },
            required=["title", "amount"],
            read_only=False,
        ),
        _tool_def(
            "flowhcm_payroll_loan_submit",
            "Submit a loan request. Defaults to dry_run=true for safety.",
            {
                "title": {"type": "string"},
                "amount": {"type": "number"},
                "installments": {"type": "integer"},
                "loan_type_id": {"type": "integer"},
                "loan_date": {"type": "string"},
                "description": {"type": "string", "default": ""},
                "dry_run": {"type": "boolean", "default": True},
            },
            required=["title", "amount", "installments", "loan_type_id"],
            read_only=False,
        ),
        _tool_def(
            "flowhcm_payroll_cancel",
            "Cancel a submitted payroll request (overtime, advance salary, loan). Defaults to dry_run=true for safety.",
            {
                "request_id": {"type": "integer"},
                "route_type_id": {"type": "integer", "default": 3},
                "route_type_name": {"type": "string", "default": "Overtime Request"},
                "comments": {"type": "string", "default": "Cancelled by user"},
                "dry_run": {"type": "boolean", "default": True},
            },
            required=["request_id"],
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
            "Approve or reject a pending request (attendance, leave, expense, training, employee, payroll, performance, recruitment). Defaults to dry_run=true for safety.",
            {
                "request_type": {"type": "string", "enum": ["attendance", "leave", "expense", "training", "employee", "payroll", "performance", "recruitment"]},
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
        _tool_def(
            "flowhcm_admin_unblock_user",
            "Unblock a locked-out employee user account. Defaults to dry_run=true for safety.",
            {
                "employee_id": {"type": "integer"},
                "dry_run": {"type": "boolean", "default": True},
            },
            required=["employee_id"],
            read_only=False,
        ),
        _tool_def(
            "flowhcm_admin_send_reminder_email",
            "Send missing-attendance or absent-days reminder email. Defaults to dry_run=true for safety.",
            {
                "kind": {"type": "string", "enum": ["missing", "absent"]},
                "employee_email": {"type": "string"},
                "employee_name": {"type": "string"},
                "date": {"type": "string"},
                "attendance_id": {"type": "integer", "default": 0},
                "dry_run": {"type": "boolean", "default": True},
            },
            required=["kind", "employee_email", "employee_name", "date"],
            read_only=False,
        ),
        _tool_def(
            "flowhcm_admin_update_leave_quota",
            "Trigger leave quota recalculation/update for a year. Defaults to dry_run=true for safety.",
            {
                "year_id": {"type": "integer"},
                "employee_ids": {"type": "string", "default": ""},
                "dry_run": {"type": "boolean", "default": True},
            },
            required=["year_id"],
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
        if name == "flowhcm_attendance_exemption_list":
            return list_exemption_requests(client, page_size=int(args.get("page_size") or 30))
        if name == "flowhcm_attendance_shift_list":
            return list_shift_requests(client, page_size=int(args.get("page_size") or 30))
        if name == "flowhcm_attendance_shift_current":
            return get_current_shift(client, employee_id=args.get("employee_id"))
        if name == "flowhcm_attendance_remote_list":
            return list_remote_work_requests(client, page_size=int(args.get("page_size") or 30))
        if name == "flowhcm_overtime_list":
            return list_overtime_requests(client, page_size=int(args.get("page_size") or 50), employee_id=args.get("employee_id"))
        if name == "flowhcm_overtime_hours":
            return get_overtime_hours_data(client, str(args["ot_date"]), employee_id=args.get("employee_id"))
        if name == "flowhcm_payroll_advance_list":
            return list_advance_salary_requests(client, page_size=int(args.get("page_size") or 30), employee_id=args.get("employee_id"))
        if name == "flowhcm_payroll_advance_history":
            return get_advance_salary_history(client, employee_id=args.get("employee_id"))
        if name == "flowhcm_payroll_loan_list":
            return list_loan_requests(client, page_size=int(args.get("page_size") or 30), employee_id=args.get("employee_id"))
        if name == "flowhcm_payroll_loan_balance":
            return get_loan_balance(client, employee_id=args.get("employee_id"))
        if name == "flowhcm_payroll_loan_adjustments":
            return list_loan_adjustments(client, page_size=int(args.get("page_size") or 30), employee_id=args.get("employee_id"))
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
        if name == "flowhcm_dashboard_catalog":
            return list_dashboard_panels()
        if name == "flowhcm_dashboard_panel":
            panel = str(args["panel"])
            filters = {k: v for k, v in args.items() if k != "panel" and v is not None}
            return fetch_dashboard_panel(client, panel, **filters)
        if name == "flowhcm_dashboard_helpdesk":
            breakdown = str(args.get("breakdown") or "overview")
            filters = {k: v for k, v in args.items() if k != "breakdown" and v is not None}
            return get_helpdesk_dashboard(client, breakdown=breakdown, **filters)
        if name == "flowhcm_dashboard_recruitment":
            return get_recruitment_dashboard(client, **{k: v for k, v in args.items() if v is not None})
        if name == "flowhcm_dashboard_payroll_stats":
            return get_payroll_stats_dashboard(client, **{k: v for k, v in args.items() if v is not None})
        if name == "flowhcm_admin_employees":
            return list_employees(
                client,
                page=int(args.get("page") or 1),
                page_size=int(args.get("page_size") or 30),
                name=str(args.get("name") or ""),
                code=str(args.get("code") or ""),
                department_id=int(args.get("department_id") or 0),
                station_id=int(args.get("station_id") or 0),
            )
        if name == "flowhcm_admin_employee_detail":
            return get_employee_detail(client, int(args["employee_id"]))
        if name == "flowhcm_admin_departments":
            return list_departments(
                client,
                name=str(args.get("name") or ""),
                page=int(args.get("page") or 1),
                page_size=int(args.get("page_size") or 50),
            )
        if name == "flowhcm_admin_holidays":
            return list_holidays(client, year=int(args.get("year") or 0), month=int(args.get("month") or 0))
        if name == "flowhcm_admin_gazetted_holidays":
            return list_gazetted_holidays(client, year=int(args.get("year") or 0), month=int(args.get("month") or 0))
        if name == "flowhcm_admin_logs":
            return list_system_logs(
                client,
                log_type=str(args.get("log_type") or "login"),
                page=int(args.get("page") or 1),
                page_size=int(args.get("page_size") or 30),
                start_date=str(args.get("start_date") or ""),
                end_date=str(args.get("end_date") or ""),
            )
        if name == "flowhcm_admin_closing_status":
            kind = str(args.get("kind") or "day").lower()
            yr = int(args.get("year") or 0)
            mo = int(args.get("month") or 0)
            ps = int(args.get("page_size") or 30)
            if kind == "day":
                return list_day_close(client, page_size=ps)
            if kind == "month":
                return list_month_close(client, page_size=ps, year=yr, month=mo)
            if kind == "attendance":
                return list_attendance_close(client, page_size=ps, year=yr, month=mo)
            return list_amend_attendance(client)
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
        if name == "flowhcm_attendance_exemption_submit":
            dry = bool(args.get("dry_run", True))
            ok, msg, rid = submit_exemption_request(
                client,
                exemption_date=str(args["exemption_date"]),
                reason=str(args["reason"]),
                flag_id=int(args.get("flag_id") or 0),
                reason_type_id=int(args.get("reason_type_id") or 0),
                dry_run=dry,
            )
            return {"ok": ok, "dry_run": dry, "request_id": rid, "message": msg}
        if name == "flowhcm_overtime_submit":
            dry = bool(args.get("dry_run", True))
            ok, msg, rid, payload = submit_overtime_request(
                client,
                ot_date=str(args["ot_date"]),
                title=str(args["title"]),
                description=str(args.get("description") or ""),
                overtime_type=args.get("overtime_type"),
                hours=float(args["hours"]) if args.get("hours") is not None else None,
                dry_run=dry,
            )
            return {"ok": ok, "dry_run": dry, "request_id": rid, "message": msg, "payload": payload}
        if name == "flowhcm_payroll_advance_submit":
            dry = bool(args.get("dry_run", True))
            ok, msg, rid = submit_advance_salary_request(
                client,
                name=str(args["title"]),
                amount=float(args["amount"]),
                request_date=args.get("request_date"),
                description=str(args.get("description") or ""),
                dry_run=dry,
            )
            return {"ok": ok, "dry_run": dry, "request_id": rid, "message": msg}
        if name == "flowhcm_payroll_loan_submit":
            dry = bool(args.get("dry_run", True))
            ok, msg, rid = submit_loan_request(
                client,
                title=str(args["title"]),
                amount=float(args["amount"]),
                installments=int(args["installments"]),
                loan_type_id=int(args["loan_type_id"]),
                loan_date=args.get("loan_date"),
                description=str(args.get("description") or ""),
                dry_run=dry,
            )
            return {"ok": ok, "dry_run": dry, "request_id": rid, "message": msg}
        if name == "flowhcm_payroll_cancel":
            dry = bool(args.get("dry_run", True))
            ok, msg = cancel_payroll_request(
                client,
                int(args["request_id"]),
                payroll_route_type_id=int(args.get("route_type_id") or 3),
                route_type_name=str(args.get("route_type_name") or "Overtime Request"),
                comments=str(args.get("comments") or "Cancelled by user"),
                dry_run=dry,
            )
            return {"ok": ok, "dry_run": dry, "message": msg}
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
            dispatch = {
                "leave": lambda: process_leave_approval(client, rid, action=action, comments=comments, dry_run=dry),
                "attendance": lambda: process_attendance_approval(client, rid, action=action, comments=comments, dry_run=dry),
                "expense": lambda: process_expense_approval(client, rid, action=action, comments=comments, dry_run=dry),
                "training": lambda: process_training_approval(client, rid, action=action, comments=comments, dry_run=dry),
                "payroll": lambda: process_payroll_approval(client, rid, action=action, comments=comments, dry_run=dry),
                "performance": lambda: process_performance_approval(client, rid, action=action, comments=comments, dry_run=dry),
                "recruitment": lambda: process_recruitment_approval(client, rid, action=action, comments=comments, dry_run=dry),
                "employee": lambda: process_employee_approval(client, rid, action=action, comments=comments, dry_run=dry),
            }
            if rtype not in dispatch:
                raise ValueError(f"Unknown approval request_type: {rtype}")
            ok, msg = dispatch[rtype]()
            return {"ok": ok, "dry_run": dry, "message": msg}
        if name == "flowhcm_notification_mark_read":
            dry = bool(args.get("dry_run", True))
            ids = [int(x) for x in args.get("notification_ids", [])]
            ok, msg = mark_notifications_read(client, ids, dry_run=dry)
            return {"ok": ok, "dry_run": dry, "message": msg}
        if name == "flowhcm_admin_unblock_user":
            dry = bool(args.get("dry_run", True))
            ok, msg = unblock_user(client, int(args["employee_id"]), dry_run=dry)
            return {"ok": ok, "dry_run": dry, "message": msg}
        if name == "flowhcm_admin_send_reminder_email":
            dry = bool(args.get("dry_run", True))
            kind = str(args["kind"]).lower()
            if kind == "missing":
                ok, msg = send_missing_attendance_email(
                    client,
                    str(args["employee_email"]),
                    str(args["employee_name"]),
                    str(args["date"]),
                    attendance_id=int(args.get("attendance_id") or 0),
                    dry_run=dry,
                )
            else:
                ok, msg = send_absent_days_email(
                    client,
                    str(args["employee_email"]),
                    str(args["employee_name"]),
                    str(args["date"]),
                    dry_run=dry,
                )
            return {"ok": ok, "dry_run": dry, "message": msg}
        if name == "flowhcm_admin_update_leave_quota":
            dry = bool(args.get("dry_run", True))
            ok, msg = update_leave_quota(client, int(args["year_id"]), employee_ids=str(args.get("employee_ids") or ""), dry_run=dry)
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

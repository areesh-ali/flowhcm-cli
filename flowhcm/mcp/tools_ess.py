"""MCP tools for Employee Self-Service (Attendance, Overtime, Payroll, Leave, Expense, Tickets, Cockpit)."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Dict, List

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
from flowhcm.cockpit import get_today_snapshot, get_unified_inbox
from flowhcm.core.protocols import FlowHCMTransport
from flowhcm.expense import list_expenses
from flowhcm.leave import (
    get_leave_balances,
    get_leave_day_count,
    get_leave_requests,
    resolve_leave_quota,
    submit_leave_request,
)
from flowhcm.mcp.registry import MCPTool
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


def _yr_mo(args: Dict[str, Any]) -> tuple[int, int]:
    now = datetime.now()
    return int(args.get("year") or now.year), int(args.get("month") or now.month)


def _handle_missing_days(client: FlowHCMTransport, args: Dict[str, Any]) -> Dict[str, Any]:
    yr, mo = _yr_mo(args)
    missing, _ = get_missing_attendance_days(client, yr, mo)
    return {"year": yr, "month": mo, "missing_dates": [d.strftime("%Y-%m-%d") for d in missing]}


def _handle_leave_check(client: FlowHCMTransport, args: Dict[str, Any]) -> Dict[str, Any]:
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


def _handle_inbox(client: FlowHCMTransport, _args: Dict[str, Any]) -> Dict[str, Any]:
    inbox = get_unified_inbox(client)
    return {
        "total_items": inbox["total_items"],
        "approvals": {k: [i.__dict__ for i in v] for k, v in inbox["approvals"].items()},
        "notifications": [n.__dict__ for n in inbox["notifications"]],
        "warnings": inbox["warnings"],
    }


def _handle_auto_fill(client: FlowHCMTransport, args: Dict[str, Any]) -> Dict[str, Any]:
    dry = bool(args.get("dry_run", True))
    yr, mo = _yr_mo(args)
    missing, _ = get_missing_attendance_days(client, yr, mo)
    shift = ShiftConfig.from_auth(client.auth)
    ok_cnt, fail_cnt = submit_attendance_batch(client, missing, shift, reason=str(args.get("reason", "")), dry_run=dry)
    return {"dry_run": dry, "missing_count": len(missing), "succeeded": ok_cnt, "failed": fail_cnt}


def _handle_overtime_submit(client: FlowHCMTransport, args: Dict[str, Any]) -> Dict[str, Any]:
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


def get_ess_tools() -> List[MCPTool]:
    """Return all Employee Self-Service MCP tools."""
    return [
        MCPTool(
            "flowhcm_today",
            "Get consolidated daily FlowHCM cockpit snapshot (profile, missing days, leave balances, unread notifications, pending approvals).",
            {"year": {"type": "integer"}, "month": {"type": "integer"}},
            lambda c, a: get_today_snapshot(c, year=a.get("year"), month=a.get("month")),
        ),
        MCPTool("flowhcm_auth_status", "Verify current FlowHCM session token validity.", {}, lambda c, _a: c.check_token_expiry()),
        MCPTool(
            "flowhcm_attendance_status",
            "Get monthly attendance calendar flags and worked hours.",
            {"year": {"type": "integer"}, "month": {"type": "integer"}},
            lambda c, a: [f.raw_item for f in get_attendance_flags(c, *_yr_mo(a))],
        ),
        MCPTool(
            "flowhcm_attendance_missing",
            "List absent days in a month without an active attendance request.",
            {"year": {"type": "integer"}, "month": {"type": "integer"}},
            _handle_missing_days,
        ),
        MCPTool(
            "flowhcm_attendance_exemption_list",
            "List submitted attendance exemption requests.",
            {"page_size": {"type": "integer", "default": 30}},
            lambda c, a: list_exemption_requests(c, page_size=int(a.get("page_size") or 30)),
        ),
        MCPTool(
            "flowhcm_attendance_shift_list",
            "List submitted shift requests.",
            {"page_size": {"type": "integer", "default": 30}},
            lambda c, a: list_shift_requests(c, page_size=int(a.get("page_size") or 30)),
        ),
        MCPTool(
            "flowhcm_attendance_shift_current",
            "Get current assigned employee shift.",
            {"employee_id": {"type": "integer"}},
            lambda c, a: get_current_shift(c, employee_id=a.get("employee_id")),
        ),
        MCPTool(
            "flowhcm_attendance_remote_list",
            "List submitted remote work requests.",
            {"page_size": {"type": "integer", "default": 30}},
            lambda c, a: list_remote_work_requests(c, page_size=int(a.get("page_size") or 30)),
        ),
        MCPTool(
            "flowhcm_overtime_list",
            "List submitted overtime requests.",
            {"page_size": {"type": "integer", "default": 50}, "employee_id": {"type": "integer"}},
            lambda c, a: list_overtime_requests(c, page_size=int(a.get("page_size") or 50), employee_id=a.get("employee_id")),
        ),
        MCPTool(
            "flowhcm_overtime_hours",
            "Calculate eligible overtime hours and day type (weekday/holiday/gazetted/special) for a date.",
            {"ot_date": {"type": "string", "description": "YYYY-MM-DD or DD/Mon/YYYY"}, "employee_id": {"type": "integer"}},
            lambda c, a: get_overtime_hours_data(c, str(a["ot_date"]), employee_id=a.get("employee_id")),
            required=["ot_date"],
        ),
        MCPTool(
            "flowhcm_payroll_advance_list",
            "List advance salary requests.",
            {"page_size": {"type": "integer", "default": 30}, "employee_id": {"type": "integer"}},
            lambda c, a: list_advance_salary_requests(c, page_size=int(a.get("page_size") or 30), employee_id=a.get("employee_id")),
        ),
        MCPTool(
            "flowhcm_payroll_advance_history",
            "Get advance salary history for an employee.",
            {"employee_id": {"type": "integer"}},
            lambda c, a: get_advance_salary_history(c, employee_id=a.get("employee_id")),
        ),
        MCPTool(
            "flowhcm_payroll_loan_list",
            "List loan requests.",
            {"page_size": {"type": "integer", "default": 30}, "employee_id": {"type": "integer"}},
            lambda c, a: list_loan_requests(c, page_size=int(a.get("page_size") or 30), employee_id=a.get("employee_id")),
        ),
        MCPTool(
            "flowhcm_payroll_loan_balance",
            "Get current loan balance for an employee.",
            {"employee_id": {"type": "integer"}},
            lambda c, a: get_loan_balance(c, employee_id=a.get("employee_id")),
        ),
        MCPTool(
            "flowhcm_payroll_loan_adjustments",
            "List loan adjustment / payment exemption requests.",
            {"page_size": {"type": "integer", "default": 30}, "employee_id": {"type": "integer"}},
            lambda c, a: list_loan_adjustments(c, page_size=int(a.get("page_size") or 30), employee_id=a.get("employee_id")),
        ),
        MCPTool("flowhcm_leave_balance", "Get current leave quotas and remaining balances.", {}, lambda c, _a: [b.raw_data for b in get_leave_balances(c)]),
        MCPTool(
            "flowhcm_leave_check_days",
            "Preview effective leave days and sandwich-day rules before submitting.",
            {"leave_type": {"type": "string"}, "from_date": {"type": "string", "description": "YYYY-MM-DD"}, "to_date": {"type": "string", "description": "YYYY-MM-DD"}},
            _handle_leave_check,
            required=["leave_type", "from_date"],
        ),
        MCPTool("flowhcm_leave_list", "List recent submitted leave requests.", {"page_size": {"type": "integer", "default": 20}}, lambda c, a: [r.raw_data for r in get_leave_requests(c, page_size=int(a.get("page_size") or 20))]),
        MCPTool("flowhcm_expense_list", "List submitted expense reimbursement claims.", {"page_size": {"type": "integer", "default": 20}}, lambda c, a: [r.raw_data for r in list_expenses(c, page_size=int(a.get("page_size") or 20))]),
        MCPTool("flowhcm_ticket_list", "List HelpDesk support tickets.", {"page_size": {"type": "integer", "default": 20}}, lambda c, a: [r.raw_data for r in list_tickets(c, page_size=int(a.get("page_size") or 20))]),
        MCPTool("flowhcm_inbox", "Get unified actionable inbox (pending approvals across modules plus unread notifications).", {}, _handle_inbox),
        MCPTool("flowhcm_notifications_list", "List FlowHCM notifications.", {"include_all": {"type": "boolean", "default": False}}, lambda c, a: [n.__dict__ for n in get_notifications(c, include_all=bool(a.get("include_all", False)))]),
        MCPTool("flowhcm_payroll_list", "List available monthly payslip metadata.", {}, lambda c, _a: [p.raw_data for p in get_payslip_records(c)]),
        MCPTool("flowhcm_team_list", "List active team members.", {}, lambda c, _a: [m.raw_data for m in get_team_members(c)]),
        MCPTool("flowhcm_profile_assets", "List company assets assigned to the employee.", {}, lambda c, _a: [a.__dict__ for a in get_employee_assets(c)]),
        # --- Mutating ESS tools (all default dry_run=True) ---
        MCPTool(
            "flowhcm_attendance_punch",
            "Clock in or clock out on FlowHCM web attendance. Defaults to dry_run=true for safety.",
            {"punch_type": {"type": "string", "enum": ["in", "out"], "default": "in"}, "remarks": {"type": "string", "default": "Web Clock Punch"}, "work_from": {"type": "string", "default": "Office"}, "dry_run": {"type": "boolean", "default": True}},
            lambda c, a: (lambda dry: (lambda ok, msg: {"ok": ok, "dry_run": dry, "message": msg})(*punch_attendance(c, punch_type=str(a.get("punch_type", "in")), remarks=str(a.get("remarks", "Web Clock Punch")), work_from=str(a.get("work_from", "Office")), dry_run=dry)))(bool(a.get("dry_run", True))),
            read_only=False,
        ),
        MCPTool(
            "flowhcm_attendance_remote",
            "Submit a Remote Work / WFH log. Defaults to dry_run=true for safety.",
            {"work_date": {"type": "string", "description": "YYYY-MM-DD (defaults to today)"}, "remarks": {"type": "string", "default": "Work from home"}, "dry_run": {"type": "boolean", "default": True}},
            lambda c, a: (lambda dry, wd: (lambda ok, msg: {"ok": ok, "dry_run": dry, "message": msg})(*submit_remote_work(c, work_day=wd, remarks=str(a.get("remarks", "Work from home")), dry_run=dry)))(bool(a.get("dry_run", True)), parse_date(a["work_date"]) if a.get("work_date") else date.today()),
            read_only=False,
        ),
        MCPTool(
            "flowhcm_attendance_auto_fill",
            "Auto-fill missing absent days for a month using configured shift. Defaults to dry_run=true for safety.",
            {"year": {"type": "integer"}, "month": {"type": "integer"}, "reason": {"type": "string", "default": ""}, "dry_run": {"type": "boolean", "default": True}},
            _handle_auto_fill,
            read_only=False,
        ),
        MCPTool(
            "flowhcm_attendance_exemption_submit",
            "Submit an attendance exemption request. Defaults to dry_run=true for safety.",
            {"exemption_date": {"type": "string", "description": "YYYY-MM-DD or DD/Mon/YYYY"}, "reason": {"type": "string"}, "flag_id": {"type": "integer", "default": 0}, "reason_type_id": {"type": "integer", "default": 0}, "dry_run": {"type": "boolean", "default": True}},
            lambda c, a: (lambda dry: (lambda ok, msg, rid: {"ok": ok, "dry_run": dry, "request_id": rid, "message": msg})(*submit_exemption_request(c, str(a["exemption_date"]), str(a["reason"]), flag_id=int(a.get("flag_id") or 0), reason_type_id=int(a.get("reason_type_id") or 0), dry_run=dry)))(bool(a.get("dry_run", True))),
            required=["exemption_date", "reason"],
            read_only=False,
        ),
        MCPTool(
            "flowhcm_overtime_submit",
            "Submit an overtime request (auto-detects weekday/holiday/gazetted/special and hours if omitted). Defaults to dry_run=true for safety.",
            {"ot_date": {"type": "string", "description": "YYYY-MM-DD or DD/Mon/YYYY"}, "title": {"type": "string"}, "description": {"type": "string", "default": ""}, "overtime_type": {"type": "string", "enum": ["weekday", "holiday", "gazetted", "special"]}, "hours": {"type": "number"}, "dry_run": {"type": "boolean", "default": True}},
            _handle_overtime_submit,
            required=["ot_date", "title"],
            read_only=False,
        ),
        MCPTool(
            "flowhcm_payroll_advance_submit",
            "Submit an advance salary request. Defaults to dry_run=true for safety.",
            {"title": {"type": "string"}, "amount": {"type": "number"}, "request_date": {"type": "string"}, "description": {"type": "string", "default": ""}, "dry_run": {"type": "boolean", "default": True}},
            lambda c, a: (lambda dry: (lambda ok, msg, rid: {"ok": ok, "dry_run": dry, "request_id": rid, "message": msg})(*submit_advance_salary_request(c, name=str(a["title"]), amount=float(a["amount"]), request_date=a.get("request_date"), description=str(a.get("description") or ""), dry_run=dry)))(bool(a.get("dry_run", True))),
            required=["title", "amount"],
            read_only=False,
        ),
        MCPTool(
            "flowhcm_payroll_loan_submit",
            "Submit a loan request. Defaults to dry_run=true for safety.",
            {"title": {"type": "string"}, "amount": {"type": "number"}, "installments": {"type": "integer"}, "loan_type_id": {"type": "integer"}, "loan_date": {"type": "string"}, "description": {"type": "string", "default": ""}, "dry_run": {"type": "boolean", "default": True}},
            lambda c, a: (lambda dry: (lambda ok, msg, rid: {"ok": ok, "dry_run": dry, "request_id": rid, "message": msg})(*submit_loan_request(c, title=str(a["title"]), amount=float(a["amount"]), installments=int(a["installments"]), loan_type_id=int(a["loan_type_id"]), loan_date=a.get("loan_date"), description=str(a.get("description") or ""), dry_run=dry)))(bool(a.get("dry_run", True))),
            required=["title", "amount", "installments", "loan_type_id"],
            read_only=False,
        ),
        MCPTool(
            "flowhcm_payroll_cancel",
            "Cancel a submitted payroll request (overtime, advance salary, loan). Defaults to dry_run=true for safety.",
            {"request_id": {"type": "integer"}, "route_type_id": {"type": "integer", "default": 3}, "route_type_name": {"type": "string", "default": "Overtime Request"}, "comments": {"type": "string", "default": "Cancelled by user"}, "dry_run": {"type": "boolean", "default": True}},
            lambda c, a: (lambda dry: (lambda ok, msg: {"ok": ok, "dry_run": dry, "message": msg})(*cancel_payroll_request(c, int(a["request_id"]), payroll_route_type_id=int(a.get("route_type_id") or 3), route_type_name=str(a.get("route_type_name") or "Overtime Request"), comments=str(a.get("comments") or "Cancelled by user"), dry_run=dry)))(bool(a.get("dry_run", True))),
            required=["request_id"],
            read_only=False,
        ),
        MCPTool(
            "flowhcm_leave_submit",
            "Submit a leave request with automatic quota resolution. Defaults to dry_run=true for safety.",
            {"leave_type": {"type": "string"}, "from_date": {"type": "string"}, "to_date": {"type": "string"}, "reason": {"type": "string"}, "dry_run": {"type": "boolean", "default": True}},
            lambda c, a: (lambda dry: (lambda ok, msg, lid: {"ok": ok, "dry_run": dry, "leave_id": lid, "message": msg})(*submit_leave_request(c, leave_type_query=str(a["leave_type"]), from_date=str(a["from_date"]), to_date=a.get("to_date"), reason=a.get("reason"), dry_run=dry)))(bool(a.get("dry_run", True))),
            required=["leave_type", "from_date"],
            read_only=False,
        ),
        MCPTool(
            "flowhcm_ticket_submit",
            "Create a new HelpDesk support ticket. Defaults to dry_run=true for safety.",
            {"title": {"type": "string"}, "description": {"type": "string"}, "category_id": {"type": "integer", "default": 0}, "priority_id": {"type": "integer", "default": 1}, "dry_run": {"type": "boolean", "default": True}},
            lambda c, a: (lambda dry: (lambda ok, msg, tid: {"ok": ok, "dry_run": dry, "ticket_id": tid, "message": msg})(*submit_ticket(c, title=str(a["title"]), description=str(a["description"]), category_id=int(a.get("category_id") or 0), priority_id=int(a.get("priority_id") or 1), dry_run=dry)))(bool(a.get("dry_run", True))),
            required=["title", "description"],
            read_only=False,
        ),
        MCPTool(
            "flowhcm_notification_mark_read",
            "Mark notification IDs as read. Defaults to dry_run=true for safety.",
            {"notification_ids": {"type": "array", "items": {"type": "integer"}}, "dry_run": {"type": "boolean", "default": True}},
            lambda c, a: (lambda dry: (lambda ok, msg: {"ok": ok, "dry_run": dry, "message": msg})(*mark_notifications_read(c, [int(x) for x in a.get("notification_ids", [])], dry_run=dry)))(bool(a.get("dry_run", True))),
            required=["notification_ids"],
            read_only=False,
        ),
    ]

"""MCP tools for Dashboards, Admin/HR operations, and Managerial Approvals."""

from __future__ import annotations

from typing import Any, Dict, List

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
from flowhcm.approvals import dispatch_approval
from flowhcm.core.protocols import FlowHCMTransport
from flowhcm.dashboard import (
    fetch_dashboard_panel,
    get_helpdesk_dashboard,
    get_payroll_stats_dashboard,
    get_recruitment_dashboard,
    list_dashboard_panels,
)
from flowhcm.mcp.registry import MCPTool


def _handle_closing(client: FlowHCMTransport, args: Dict[str, Any]) -> List[Dict[str, Any]]:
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


def _handle_approval(client: FlowHCMTransport, args: Dict[str, Any]) -> Dict[str, Any]:
    dry = bool(args.get("dry_run", True))
    ok, msg = dispatch_approval(
        client,
        str(args["request_type"]),
        int(args["request_id"]),
        action=str(args["action"]),
        comments=str(args.get("comments", "Processed via FlowHCM MCP")),
        dry_run=dry,
    )
    return {"ok": ok, "dry_run": dry, "message": msg}


def _handle_reminder_email(client: FlowHCMTransport, args: Dict[str, Any]) -> Dict[str, Any]:
    dry = bool(args.get("dry_run", True))
    if str(args["kind"]).lower() == "missing":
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


def get_admin_and_dashboard_tools() -> List[MCPTool]:
    """Return all Dashboard, Admin, and Manager Approval MCP tools."""
    return [
        MCPTool("flowhcm_dashboard_catalog", "List all 50+ supported ESS, company attendance, HelpDesk, recruitment, and payroll dashboard panels.", {}, lambda _c, _a: list_dashboard_panels()),
        MCPTool(
            "flowhcm_dashboard_panel",
            "Fetch any FlowHCM dashboard panel by slug (see flowhcm_dashboard_catalog).",
            {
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
            },
            lambda c, a: fetch_dashboard_panel(c, str(a["panel"]), **{k: v for k, v in a.items() if k != "panel" and v is not None}),
            required=["panel"],
        ),
        MCPTool(
            "flowhcm_dashboard_helpdesk",
            "Get HelpDesk dashboard analytics (overview or grouped by station/department/subdept/group/category/type/agent).",
            {
                "breakdown": {"type": "string", "enum": ["overview", "station", "department", "subdept", "group", "category", "type", "agent"], "default": "overview"},
                "from_date": {"type": "string"},
                "to_date": {"type": "string"},
                "department_id": {"type": "integer"},
                "station_id": {"type": "integer"},
            },
            lambda c, a: get_helpdesk_dashboard(c, breakdown=str(a.get("breakdown") or "overview"), **{k: v for k, v in a.items() if k != "breakdown" and v is not None}),
        ),
        MCPTool(
            "flowhcm_dashboard_recruitment",
            "Get aggregated recruitment dashboard (job requests, hiring, job posts, interviews, evaluations).",
            {"month": {"type": "integer"}, "year": {"type": "integer"}, "department_id": {"type": "integer"}, "station_id": {"type": "integer"}},
            lambda c, a: get_recruitment_dashboard(c, **{k: v for k, v in a.items() if v is not None}),
        ),
        MCPTool(
            "flowhcm_dashboard_payroll_stats",
            "Get aggregated company payroll analytics (station/department/designation spend & salary brackets).",
            {"month": {"type": "integer"}, "year": {"type": "integer"}, "department_id": {"type": "integer"}, "station_id": {"type": "integer"}},
            lambda c, a: get_payroll_stats_dashboard(c, **{k: v for k, v in a.items() if v is not None}),
        ),
        MCPTool(
            "flowhcm_admin_employees",
            "Search and list employees in the company directory.",
            {"page": {"type": "integer", "default": 1}, "page_size": {"type": "integer", "default": 30}, "name": {"type": "string", "default": ""}, "code": {"type": "string", "default": ""}, "department_id": {"type": "integer", "default": 0}, "station_id": {"type": "integer", "default": 0}},
            lambda c, a: list_employees(c, page=int(a.get("page") or 1), page_size=int(a.get("page_size") or 30), name=str(a.get("name") or ""), code=str(a.get("code") or ""), department_id=int(a.get("department_id") or 0), station_id=int(a.get("station_id") or 0)),
        ),
        MCPTool(
            "flowhcm_admin_employee_detail",
            "Get full employee detail record by employee ID.",
            {"employee_id": {"type": "integer"}},
            lambda c, a: get_employee_detail(c, int(a["employee_id"])),
            required=["employee_id"],
        ),
        MCPTool(
            "flowhcm_admin_departments",
            "List company departments.",
            {"name": {"type": "string", "default": ""}, "page": {"type": "integer", "default": 1}, "page_size": {"type": "integer", "default": 50}},
            lambda c, a: list_departments(c, name=str(a.get("name") or ""), page=int(a.get("page") or 1), page_size=int(a.get("page_size") or 50)),
        ),
        MCPTool(
            "flowhcm_admin_holidays",
            "List company holidays / off-days.",
            {"year": {"type": "integer", "default": 0}, "month": {"type": "integer", "default": 0}},
            lambda c, a: list_holidays(c, year=int(a.get("year") or 0), month=int(a.get("month") or 0)),
        ),
        MCPTool(
            "flowhcm_admin_gazetted_holidays",
            "List gazetted public holidays.",
            {"year": {"type": "integer", "default": 0}, "month": {"type": "integer", "default": 0}},
            lambda c, a: list_gazetted_holidays(c, year=int(a.get("year") or 0), month=int(a.get("month") or 0)),
        ),
        MCPTool(
            "flowhcm_admin_logs",
            "Query FlowHCM system logs (login, data, or exception).",
            {"log_type": {"type": "string", "enum": ["login", "data", "exception"], "default": "login"}, "page": {"type": "integer", "default": 1}, "page_size": {"type": "integer", "default": 30}, "start_date": {"type": "string", "default": ""}, "end_date": {"type": "string", "default": ""}},
            lambda c, a: list_system_logs(c, log_type=str(a.get("log_type") or "login"), page=int(a.get("page") or 1), page_size=int(a.get("page_size") or 30), start_date=str(a.get("start_date") or ""), end_date=str(a.get("end_date") or "")),
        ),
        MCPTool(
            "flowhcm_admin_closing_status",
            "Inspect day-close, month-close, attendance-close, or amend-attendance grids.",
            {"kind": {"type": "string", "enum": ["day", "month", "attendance", "amend"], "default": "day"}, "year": {"type": "integer", "default": 0}, "month": {"type": "integer", "default": 0}, "page_size": {"type": "integer", "default": 30}},
            _handle_closing,
        ),
        MCPTool(
            "flowhcm_approval_decide",
            "Approve or reject a pending request (attendance, leave, expense, training, employee, payroll, performance, recruitment). Defaults to dry_run=true for safety.",
            {
                "request_type": {"type": "string", "enum": ["attendance", "leave", "expense", "training", "employee", "payroll", "performance", "recruitment"]},
                "request_id": {"type": "integer"},
                "action": {"type": "string", "enum": ["Approved", "Rejected"]},
                "comments": {"type": "string", "default": "Processed via FlowHCM MCP"},
                "dry_run": {"type": "boolean", "default": True},
            },
            _handle_approval,
            required=["request_type", "request_id", "action"],
            read_only=False,
        ),
        MCPTool(
            "flowhcm_admin_unblock_user",
            "Unblock a locked-out employee user account. Defaults to dry_run=true for safety.",
            {"employee_id": {"type": "integer"}, "dry_run": {"type": "boolean", "default": True}},
            lambda c, a: (lambda dry: (lambda ok, msg: {"ok": ok, "dry_run": dry, "message": msg})(*unblock_user(c, int(a["employee_id"]), dry_run=dry)))(bool(a.get("dry_run", True))),
            required=["employee_id"],
            read_only=False,
        ),
        MCPTool(
            "flowhcm_admin_send_reminder_email",
            "Send missing-attendance or absent-days reminder email. Defaults to dry_run=true for safety.",
            {"kind": {"type": "string", "enum": ["missing", "absent"]}, "employee_email": {"type": "string"}, "employee_name": {"type": "string"}, "date": {"type": "string"}, "attendance_id": {"type": "integer", "default": 0}, "dry_run": {"type": "boolean", "default": True}},
            _handle_reminder_email,
            required=["kind", "employee_email", "employee_name", "date"],
            read_only=False,
        ),
        MCPTool(
            "flowhcm_admin_update_leave_quota",
            "Trigger leave quota recalculation/update for a year. Defaults to dry_run=true for safety.",
            {"year_id": {"type": "integer"}, "employee_ids": {"type": "string", "default": ""}, "dry_run": {"type": "boolean", "default": True}},
            lambda c, a: (lambda dry: (lambda ok, msg: {"ok": ok, "dry_run": dry, "message": msg})(*update_leave_quota(c, int(a["year_id"]), employee_ids=str(a.get("employee_ids") or ""), dry_run=dry)))(bool(a.get("dry_run", True))),
            required=["year_id"],
            read_only=False,
        ),
    ]

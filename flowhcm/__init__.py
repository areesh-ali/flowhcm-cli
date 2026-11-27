"""FlowHCM Python SDK and CLI package."""

__version__ = "1.2.0"

from flowhcm.approvals import (
    get_pending_approvals,
    get_pending_attendance_approvals,
    get_pending_expense_approvals,
    process_attendance_approval,
    process_employee_approval,
    process_expense_approval,
    process_leave_approval,
    process_training_approval,
)
from flowhcm.attendance import (
    cancel_attendance_request,
    get_attendance_flags,
    get_attendance_requests,
    get_missing_attendance_days,
    punch_attendance,
    submit_attendance_batch,
    submit_remote_work,
)
from flowhcm.client import FlowHCMAPIError, FlowHCMClient, TokenExpiredError
from flowhcm.cockpit import get_today_snapshot, get_unified_inbox
from flowhcm.config import AuthConfig, resolve_auth_config
from flowhcm.dashboard import get_celebrations, get_full_dashboard, get_user_profile
from flowhcm.expense import get_expense_detail, list_expenses, submit_expense
from flowhcm.leave import (
    cancel_leave_request,
    get_leave_balances,
    get_leave_day_count,
    get_leave_requests,
    submit_leave_request,
)
from flowhcm.models import ShiftConfig
from flowhcm.notifications import get_notifications, mark_notifications_read
from flowhcm.payroll import (
    build_payslip_viewer_url,
    download_payslip_pdf,
    download_tax_certificate,
    get_payslip_records,
    get_salary_breakdown,
)
from flowhcm.performance import get_employee_kpis, list_performance_evaluations
from flowhcm.profile import (
    get_employee_assets,
    get_employee_dependents,
    get_employee_documents,
    get_employee_schedule,
)
from flowhcm.reports import download_report, run_report
from flowhcm.team import get_company_news, get_hr_policies, get_managers, get_team_members
from flowhcm.ticket import list_tickets, submit_ticket
from flowhcm.training import list_training_requests, submit_training_request
from flowhcm.workplace import get_org_chart, get_polls, list_desk_requests, vote_poll

__all__ = [
    "__version__",
    "FlowHCMClient",
    "AuthConfig",
    "resolve_auth_config",
    "FlowHCMAPIError",
    "TokenExpiredError",
    "ShiftConfig",
    "get_today_snapshot",
    "get_unified_inbox",
    "get_attendance_flags",
    "get_attendance_requests",
    "get_missing_attendance_days",
    "submit_attendance_batch",
    "cancel_attendance_request",
    "punch_attendance",
    "submit_remote_work",
    "get_leave_balances",
    "get_leave_day_count",
    "get_leave_requests",
    "submit_leave_request",
    "cancel_leave_request",
    "list_expenses",
    "get_expense_detail",
    "submit_expense",
    "list_tickets",
    "submit_ticket",
    "get_pending_approvals",
    "get_pending_attendance_approvals",
    "get_pending_expense_approvals",
    "process_leave_approval",
    "process_attendance_approval",
    "process_expense_approval",
    "process_training_approval",
    "process_employee_approval",
    "get_payslip_records",
    "build_payslip_viewer_url",
    "download_payslip_pdf",
    "download_tax_certificate",
    "get_salary_breakdown",
    "get_notifications",
    "mark_notifications_read",
    "get_team_members",
    "get_managers",
    "get_company_news",
    "get_hr_policies",
    "get_full_dashboard",
    "get_user_profile",
    "get_celebrations",
    "get_employee_assets",
    "get_employee_dependents",
    "get_employee_documents",
    "get_employee_schedule",
    "list_performance_evaluations",
    "get_employee_kpis",
    "list_training_requests",
    "submit_training_request",
    "get_polls",
    "vote_poll",
    "list_desk_requests",
    "get_org_chart",
    "run_report",
    "download_report",
]

"""Backward-compatible facade for FlowHCM Dashboard, Profile, and Analytics services."""

from flowhcm.services.dashboard.service import (
    DASHBOARD_PANELS,
    fetch_dashboard_panel,
    get_attendance_dashboard_summary,
    get_celebrations,
    get_company_attendance_summary,
    get_company_quick_view,
    get_full_dashboard,
    get_helpdesk_dashboard,
    get_payroll_stats_dashboard,
    get_recruitment_dashboard,
    get_team_dashboard,
    get_user_profile,
    list_dashboard_panels,
)

__all__ = [
    "DASHBOARD_PANELS",
    "list_dashboard_panels",
    "fetch_dashboard_panel",
    "get_full_dashboard",
    "get_user_profile",
    "get_celebrations",
    "get_attendance_dashboard_summary",
    "get_team_dashboard",
    "get_company_attendance_summary",
    "get_company_quick_view",
    "get_helpdesk_dashboard",
    "get_recruitment_dashboard",
    "get_payroll_stats_dashboard",
]

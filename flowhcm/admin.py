"""Backward-compatible facade for FlowHCM Admin, HR Organization, and Closing services."""

from flowhcm.services.admin import (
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

__all__ = [
    "list_employees",
    "get_employee_detail",
    "unblock_user",
    "list_departments",
    "list_holidays",
    "list_gazetted_holidays",
    "list_system_logs",
    "list_day_close",
    "list_month_close",
    "list_attendance_close",
    "list_amend_attendance",
    "send_missing_attendance_email",
    "send_absent_days_email",
    "update_leave_quota",
]

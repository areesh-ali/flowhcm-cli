"""Attendance service package for FlowHCM."""

from flowhcm.services.attendance.calendar import (
    get_absent_deductions,
    get_attendance_compare_data,
    get_attendance_detail_data,
    get_attendance_flags,
    get_last_sync_time,
    get_missing_attendance_days,
    get_today_attendance,
)
from flowhcm.services.attendance.punches import (
    punch_attendance,
    submit_remote_work,
    validate_manual_attendance,
)
from flowhcm.services.attendance.requests import (
    build_attendance_payload,
    cancel_attendance_request,
    get_attendance_approval_route,
    get_attendance_requests,
    submit_attendance_batch,
    submit_attendance_day,
)
from flowhcm.services.attendance.subdomains import (
    cancel_exemption_request,
    cancel_remote_work_request,
    cancel_shift_request,
    get_current_shift,
    get_exemption_approval_route,
    get_exemption_dropdowns,
    get_remote_work_approval_route,
    get_shift_approval_route,
    list_exemption_requests,
    list_remote_work_requests,
    list_shift_requests,
    submit_exemption_request,
)

__all__ = [
    "get_attendance_flags",
    "get_absent_deductions",
    "get_today_attendance",
    "get_last_sync_time",
    "validate_manual_attendance",
    "get_attendance_detail_data",
    "get_attendance_compare_data",
    "get_attendance_requests",
    "get_missing_attendance_days",
    "build_attendance_payload",
    "submit_attendance_day",
    "submit_attendance_batch",
    "cancel_attendance_request",
    "get_attendance_approval_route",
    "punch_attendance",
    "submit_remote_work",
    "get_exemption_dropdowns",
    "list_exemption_requests",
    "submit_exemption_request",
    "cancel_exemption_request",
    "get_exemption_approval_route",
    "list_shift_requests",
    "get_current_shift",
    "cancel_shift_request",
    "get_shift_approval_route",
    "list_remote_work_requests",
    "cancel_remote_work_request",
    "get_remote_work_approval_route",
]

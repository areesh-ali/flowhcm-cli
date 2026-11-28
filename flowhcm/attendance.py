"""Backward-compatible facade for FlowHCM Attendance services."""

from __future__ import annotations

from datetime import date
from typing import List, Tuple

from flowhcm.core.protocols import FlowHCMTransport
from flowhcm.models import DayAttendanceStatus
from flowhcm.services.attendance import (
    build_attendance_payload,
    cancel_attendance_request,
    cancel_exemption_request,
    cancel_remote_work_request,
    cancel_shift_request,
    get_absent_deductions,
    get_attendance_approval_route,
    get_attendance_compare_data,
    get_attendance_detail_data,
    get_attendance_flags,
    get_attendance_requests,
    get_current_shift,
    get_exemption_approval_route,
    get_exemption_dropdowns,
    get_last_sync_time,
    get_missing_attendance_days as _get_missing_attendance_days_impl,
    get_remote_work_approval_route,
    get_shift_approval_route,
    get_today_attendance,
    list_exemption_requests,
    list_remote_work_requests,
    list_shift_requests,
    punch_attendance,
    submit_attendance_batch,
    submit_attendance_day,
    submit_exemption_request,
    submit_remote_work,
    validate_manual_attendance,
)


def get_missing_attendance_days(
    client: FlowHCMTransport,
    year: int,
    month: int,
) -> Tuple[List[date], List[DayAttendanceStatus]]:
    """Detect absent days without an active request (supports module-level patching)."""
    return _get_missing_attendance_days_impl(
        client,
        year,
        month,
        flags_fn=get_attendance_flags,
        requests_fn=get_attendance_requests,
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

"""Attendance calendar flags, missing-day detection, and punch detail queries."""

from __future__ import annotations

import calendar
from datetime import date, timedelta
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from flowhcm.core.protocols import FlowHCMTransport
from flowhcm.models import (
    DATE_FMT_API,
    AttendanceRequestRecord,
    DayAttendanceStatus,
    parse_date,
)
from flowhcm.services.attendance.requests import get_attendance_requests

_RESOLVED_ATTENDANCE_STATUSES = {
    "approved",
    "valid request",
    "forcefully approved",
    "pending",
    "in progress",
    "inprogress",
}


def get_attendance_flags(client: FlowHCMTransport, year: int, month: int) -> List[DayAttendanceStatus]:
    """Retrieve full month calendar flags and worked hour logs."""
    month_name = calendar.month_name[month]
    endpoint = (
        f"EssDashboard/GetAttendanceFlagSummaryData?"
        f"WorkedBTWShift=0&aftMonth={month_name}&aftYear={year}&"
        f"employeeId={client.auth.employee_id}&isCurrentMonth=1&isInit=0&"
        f"month={month}&year={year}"
    )
    data = client.get(endpoint)
    if not isinstance(data, dict):
        return []

    flag_items = data.get("attendanceFlagSummaryData", [[]])[0]
    results: List[DayAttendanceStatus] = []

    for item in flag_items:
        d_str = item.get("ScheduleInDate", "")
        in_t = item.get("ActualInTime", "--")
        out_t = item.get("ActualOutTime", "--")
        if isinstance(in_t, int) and in_t > 0:
            in_t = str(timedelta(seconds=in_t))
        if isinstance(out_t, int) and out_t > 0:
            out_t = str(timedelta(seconds=out_t))

        dt = date(year, month, 1)
        weekday = ""
        try:
            dt = date(year, month, int(d_str.split("-")[0]))
            weekday = dt.strftime("%a")
        except Exception:
            pass

        results.append(
            DayAttendanceStatus(
                date_val=dt,
                day_str=d_str,
                weekday_str=weekday,
                flag_name=item.get("FlagName", "Unknown"),
                flag_category_id=item.get("fkFlagCategoryId", 0),
                actual_in=str(in_t),
                actual_out=str(out_t),
                worked_hours=str(item.get("Workedhour", "--")),
                raw_item=item,
            )
        )
    return results


def get_absent_deductions(client: FlowHCMTransport) -> List[dict[str, str]]:
    """Retrieve absent deduction days from ESS dashboard."""
    data = client.get("EssDashboard/GetAbsentDashBoardData")
    return data.get("absentDeduction", []) if isinstance(data, dict) else []


def get_today_attendance(client: FlowHCMTransport) -> Dict[str, Any]:
    """Retrieve today's live attendance/punch status from ESS dashboard."""
    data = client.get("EssDashboard/GetAttendanceDataForDashboard")
    return data if isinstance(data, dict) else {}


def get_last_sync_time(client: FlowHCMTransport) -> Dict[str, Any]:
    """Retrieve biometric/attendance last sync timestamp."""
    data = client.get("EssDashboard/GetLastSyncTime")
    return data if isinstance(data, dict) else {}


def get_attendance_detail_data(client: FlowHCMTransport, attendance_date: date | str) -> Dict[str, Any]:
    """Retrieve existing punch & shift details for a specific date."""
    dt = parse_date(attendance_date)
    data = client.get(
        "attendanceRequest/GetAttendanceData",
        params={"employeeID": int(client.auth.employee_id or 0), "attendanceDate": dt.strftime(DATE_FMT_API)},
    )
    return data if isinstance(data, dict) else {}


def get_attendance_compare_data(client: FlowHCMTransport, request_id: int) -> Dict[str, Any]:
    """Compare original vs requested attendance times for a submitted request."""
    data = client.get("attendanceRequest/GetAttendanceRequestCompareData", params={"attendanceRequestID": request_id})
    return data if isinstance(data, dict) else {}


def get_missing_attendance_days(
    client: FlowHCMTransport,
    year: int,
    month: int,
    *,
    flags_fn: Optional[Callable[[FlowHCMTransport, int, int], List[DayAttendanceStatus]]] = None,
    requests_fn: Optional[Callable[..., List[AttendanceRequestRecord]]] = None,
) -> Tuple[List[date], List[DayAttendanceStatus]]:
    """Detect calendar absent days that do not have an active (pending/approved) request logged."""
    fetch_flags = flags_fn or get_attendance_flags
    fetch_reqs = requests_fn or get_attendance_requests

    flags = fetch_flags(client, year, month)
    absent_statuses = [f for f in flags if f.is_absent]
    absent_dates = [f.date_val for f in absent_statuses]

    start_str = f"{year}-{month:02d}-01"
    end_str = f"{year}-{month:02d}-{calendar.monthrange(year, month)[1]:02d}"
    requests = fetch_reqs(client, from_date=start_str, to_date=end_str, page_size=100)

    logged_dates: Set[date] = set()
    for req in requests:
        st_lower = (req.status or "").strip().lower()
        if st_lower and st_lower not in _RESOLVED_ATTENDANCE_STATUSES:
            if any(bad in st_lower for bad in ("reject", "cancel", "fail")):
                continue
        try:
            logged_dates.add(parse_date(req.attendance_date))
        except Exception:
            pass

    missing = [d for d in absent_dates if d not in logged_dates]
    return missing, absent_statuses

"""Web attendance clock-in/out punches, remote work logs, and manual eligibility."""

from __future__ import annotations

from datetime import date, datetime, timedelta
from typing import Optional, Tuple

from flowhcm.core.protocols import FlowHCMTransport
from flowhcm.core.response import execute_action, extract_response_message, is_api_success
from flowhcm.models import format_time_12h


def validate_manual_attendance(client: FlowHCMTransport) -> Tuple[bool, str]:
    """Check manual attendance eligibility via attendanceAnalysis/ValidateManualattendance."""
    data = client.get("attendanceAnalysis/ValidateManualattendance")
    if isinstance(data, dict):
        msg, _ = extract_response_message(data, default_msg="Validated")
        return data.get("code") in (200, None), msg
    return False, str(data)


def punch_attendance(
    client: FlowHCMTransport,
    punch_type: str = "in",
    remarks: str = "Web Clock Punch",
    work_from: str = "Office",
    latitude: float = 0.0,
    longitude: float = 0.0,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Punch web attendance (Clock In / Clock Out)."""
    now = datetime.now()
    att_type = 1 if punch_type.lower() in ("in", "clock-in", "signin") else 2
    time_str = now.strftime("%I:%M:%S %p")
    date_str = now.strftime("%d-%b-%Y")

    payload = {
        "attendanceType": att_type,
        "yearId": now.year,
        "monthId": now.month,
        "attendanceId": 0,
        "schInDate": date_str,
        "schOutDate": date_str,
        "breakTypeId": 0,
        "longitude": longitude,
        "latitude": latitude,
        "shiftCompanyStartTime": time_str,
        "shiftCompanyEndTime": time_str,
        "remarks": remarks,
        "workFrom": work_from,
    }
    ok, msg, _ = execute_action(
        client,
        "attendanceAnalysis/InsertAttendance",
        json_data=payload,
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would punch {punch_type} at {time_str} ({work_from})",
        default_msg="Attendance punch processed",
    )
    return ok, msg


def submit_remote_work(
    client: FlowHCMTransport,
    work_day: Optional[date] = None,
    remarks: str = "Work from home",
    latitude: float = 0.0,
    longitude: float = 0.0,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Submit Remote Work (WFH) log using configured shift hours."""
    day = work_day or date.today()
    out_day = day + timedelta(days=1) if client.auth.shift_overnight else day
    in_date_str = day.strftime("%d-%b-%Y")
    out_date_str = out_day.strftime("%d-%b-%Y")
    start_12h = format_time_12h(client.auth.shift_in)
    end_12h = format_time_12h(client.auth.shift_out)

    payload = {
        "attendanceType": 1,
        "yearId": day.year,
        "monthId": day.month,
        "remoteId": 0,
        "schInDate": in_date_str,
        "schOutDate": out_date_str,
        "breakTypeId": 0,
        "longitude": longitude,
        "latitude": latitude,
        "shiftCompanyStartTime": start_12h,
        "shiftCompanyEndTime": end_12h,
        "remarks": remarks,
    }
    if dry_run:
        return True, f"DRY-RUN: Would submit remote work for {in_date_str} ({start_12h} -> {end_12h})"

    status, resp = client.request("attendanceAnalysis/InsertRemoteWork", method="POST", json_data=payload)
    success = is_api_success(status, resp)
    msg = resp.get("message", "Remote work submitted") if isinstance(resp, dict) else str(resp)
    return success, msg

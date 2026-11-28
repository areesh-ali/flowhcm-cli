"""Manual attendance request submission, listing, cancellation, and routing."""

from __future__ import annotations

import time
from datetime import date, timedelta
from typing import Any, Callable, Dict, List, Optional, Tuple

from flowhcm.core.protocols import FlowHCMTransport
from flowhcm.core.response import (
    execute_action,
    extract_approval_route,
    extract_response_message,
    extract_table_rows,
    is_api_success,
)
from flowhcm.models import DATE_FMT_API, AttendanceRequestRecord, ShiftConfig


def get_attendance_requests(
    client: FlowHCMTransport,
    from_date: Optional[str] = None,
    to_date: Optional[str] = None,
    page_size: int = 50,
) -> List[AttendanceRequestRecord]:
    """Fetch submitted attendance requests from attendanceRequest/FillGrid."""
    grid_param = {
        "pageIndex": 1,
        "pageSize": page_size,
        "fkEmployeeId": str(client.auth.employee_id),
        "empCode": "",
        "approvalStatusId": 0,
        "attendanceFromDate": from_date or "",
        "attendanceToDate": to_date or "",
        "employeeName": "",
        "requestId": 0,
        "flagmark": 0,
        "dmarkvalue": 0,
        "attendanceReasonTypeID": 0,
    }
    data = client.post("attendanceRequest/FillGrid", json_data=grid_param)
    rows = extract_table_rows(data, "attendanceRequest")
    return [
        AttendanceRequestRecord(
            request_id=row.get("pkAttendanceRequestID", 0),
            attendance_date=row.get("attendanceDate", ""),
            status=row.get("approvalStatus") or row.get("approvalStatusName") or row.get("status") or "Pending",
            reason=row.get("reason", "") or "--",
            reason_type=row.get("attendanceReasonType", "") or "",
            raw_data=row,
        )
        for row in rows
    ]


def build_attendance_payload(
    work_day: date,
    client: FlowHCMTransport,
    shift: ShiftConfig,
    reason: str = "",
    reason_type_id: str = "4",
) -> dict[str, Any]:
    """Construct the payload required by InsertAttendanceRequest."""
    sign_out_day = work_day + timedelta(days=1) if shift.overnight else work_day
    day_s = work_day.strftime(DATE_FMT_API)
    out_s = sign_out_day.strftime(DATE_FMT_API)

    def _entry(status: str, req_date: str, req_time: str) -> dict[str, Any]:
        return {
            "pkAttendanceRequestID": "",
            "fkEmployeeID": client.auth.employee_id,
            "attendanceDate": day_s,
            "reason": reason,
            "status": status,
            "requestDate": req_date,
            "requestTime": req_time,
            "isDeleted": False,
            "isMachineLog": False,
            "fkAttendanceReasonTypeID": str(reason_type_id),
            "isBreakLog": False,
            "isUpdate": False,
        }

    return {
        "CreateAttendanceRequestMasterRequest": [
            _entry("SignIn", day_s, shift.sign_in),
            _entry("SignOut", out_s, shift.sign_out),
        ],
        "changeType": "",
        "employeeName": client.auth.employee_name,
        "isCallFromDashboard": 0,
        "isSignInExist": False,
        "companyStartTime": shift.company_start,
        "companyEndTime": shift.company_end,
        "companyOutStartTime": shift.company_out_start,
        "companyOutEndTime": shift.company_out_end,
        "isMultipleDayShift": "1" if shift.overnight else "0",
        "isShiftStartFromPrev": "0",
        "isMultiDevice": "false",
    }


def submit_attendance_day(
    client: FlowHCMTransport,
    work_day: date,
    shift: ShiftConfig,
    reason: str = "",
    reason_type_id: str = "4",
    dry_run: bool = False,
) -> Tuple[bool, str, Optional[int]]:
    """Submit attendance request for a single day."""
    payload = build_attendance_payload(work_day, client, shift, reason, reason_type_id)
    if dry_run:
        return True, "DRY-RUN (simulated)", None
    status, resp = client.request("attendanceRequest/InsertAttendanceRequest", method="POST", json_data=payload)
    ok = is_api_success(status, resp, strict_code_200=True)
    msg, req_id = extract_response_message(resp, default_msg="Request completed", id_keys=("attendanceRequestID",))
    return ok, msg, req_id


def submit_attendance_batch(
    client: FlowHCMTransport,
    dates: List[date],
    shift: ShiftConfig,
    reason: str = "",
    reason_type_id: str = "4",
    delay: float = 3.0,
    dry_run: bool = False,
    progress_callback: Optional[Callable[[date, bool, str, Optional[int]], None]] = None,
) -> Tuple[int, int]:
    """Submit attendance requests for multiple dates with a configurable pause between calls."""
    ok = 0
    fail = 0

    for i, work_day in enumerate(dates):
        success, msg, req_id = submit_attendance_day(
            client,
            work_day,
            shift,
            reason=reason,
            reason_type_id=reason_type_id,
            dry_run=dry_run,
        )
        if success:
            ok += 1
        else:
            fail += 1

        if progress_callback:
            progress_callback(work_day, success, msg, req_id)

        if i < len(dates) - 1 and delay > 0 and not dry_run:
            time.sleep(delay)

    return ok, fail


def cancel_attendance_request(
    client: FlowHCMTransport,
    request_id: int,
    comments: str = "Cancelled by user",
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Cancel a previously submitted attendance request."""
    ok, msg, _ = execute_action(
        client,
        "attendanceRequest/CancelAttendanceRequest",
        params={
            "attendanceRequestID": request_id,
            "employeeID": client.auth.employee_id,
            "employeeName": client.auth.employee_name,
            "comments": comments,
        },
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would cancel attendance request #{request_id}",
        strict_code_200=True,
    )
    return ok, msg


def get_attendance_approval_route(client: FlowHCMTransport, request_id: int) -> List[dict[str, Any]]:
    """Retrieve the approval hierarchy and pending approvers for an attendance request."""
    status, resp = client.request(
        "attendanceRequest/AttendanceApprovalRouteData",
        method="POST",
        params={"attendanceRequestID": request_id},
        raw_data=b"",
    )
    return extract_approval_route(status, resp)

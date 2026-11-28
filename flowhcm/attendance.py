"""Attendance management service for FlowHCM."""

from __future__ import annotations

import calendar
import time
from datetime import date, datetime, timedelta
from typing import Any, Callable, Dict, List, Optional, Set, Tuple

from flowhcm.client import FlowHCMClient
from flowhcm.models import (
    DATE_FMT_API,
    AttendanceRequestRecord,
    DayAttendanceStatus,
    ShiftConfig,
    format_time_12h,
    parse_date,
)

_RESOLVED_ATTENDANCE_STATUSES = {
    "approved",
    "valid request",
    "forcefully approved",
    "pending",
    "in progress",
    "inprogress",
}


def get_attendance_flags(client: FlowHCMClient, year: int, month: int) -> List[DayAttendanceStatus]:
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
        d_str = item.get("ScheduleInDate", "")  # e.g. "01-Nov"
        flag = item.get("FlagName", "Unknown")
        cat_id = item.get("fkFlagCategoryId", 0)
        in_t = item.get("ActualInTime", "--")
        out_t = item.get("ActualOutTime", "--")
        worked = item.get("Workedhour", "--")

        if isinstance(in_t, int) and in_t > 0:
            in_t = str(timedelta(seconds=in_t))
        if isinstance(out_t, int) and out_t > 0:
            out_t = str(timedelta(seconds=out_t))

        dt = date(year, month, 1)
        weekday = ""
        try:
            day_num = int(d_str.split("-")[0])
            dt = date(year, month, day_num)
            weekday = dt.strftime("%a")
        except Exception:
            pass

        results.append(
            DayAttendanceStatus(
                date_val=dt,
                day_str=d_str,
                weekday_str=weekday,
                flag_name=flag,
                flag_category_id=cat_id,
                actual_in=str(in_t),
                actual_out=str(out_t),
                worked_hours=str(worked),
                raw_item=item,
            )
        )
    return results


def get_absent_deductions(client: FlowHCMClient) -> List[dict[str, str]]:
    """Retrieve absent deduction days from ESS dashboard."""
    data = client.get("EssDashboard/GetAbsentDashBoardData")
    if isinstance(data, dict):
        return data.get("absentDeduction", [])
    return []


def get_today_attendance(client: FlowHCMClient) -> Dict[str, Any]:
    """Retrieve today's live attendance/punch status from ESS dashboard."""
    data = client.get("EssDashboard/GetAttendanceDataForDashboard")
    return data if isinstance(data, dict) else {}


def get_last_sync_time(client: FlowHCMClient) -> Dict[str, Any]:
    """Retrieve biometric/attendance last sync timestamp."""
    data = client.get("EssDashboard/GetLastSyncTime")
    return data if isinstance(data, dict) else {}


def validate_manual_attendance(client: FlowHCMClient) -> Tuple[bool, str]:
    """Check manual attendance eligibility via attendanceAnalysis/ValidateManualattendance."""
    data = client.get("attendanceAnalysis/ValidateManualattendance")
    if isinstance(data, dict):
        infos = data.get("informations", [])
        msg = infos[0].get("message", "") if infos and isinstance(infos[0], dict) else data.get("message", "")
        ok = data.get("code") in (200, None)
        return ok, msg or "Validated"
    return False, str(data)


def get_attendance_detail_data(client: FlowHCMClient, attendance_date: date | str) -> Dict[str, Any]:
    """Retrieve existing punch & shift details for a specific date."""
    dt = parse_date(attendance_date)
    params = {
        "employeeID": int(client.auth.employee_id or 0),
        "attendanceDate": dt.strftime(DATE_FMT_API),
    }
    data = client.get("attendanceRequest/GetAttendanceData", params=params)
    return data if isinstance(data, dict) else {}


def get_attendance_compare_data(client: FlowHCMClient, request_id: int) -> Dict[str, Any]:
    """Compare original vs requested attendance times for a submitted request."""
    data = client.get("attendanceRequest/GetAttendanceRequestCompareData", params={"attendanceRequestID": request_id})
    return data if isinstance(data, dict) else {}


def get_attendance_requests(
    client: FlowHCMClient,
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
    records: List[AttendanceRequestRecord] = []
    if isinstance(data, dict):
        att_list = data.get("attendanceRequest", [{}])
        table = att_list[0].get("Table", []) if att_list and isinstance(att_list[0], dict) else []
        for row in table:
            records.append(
                AttendanceRequestRecord(
                    request_id=row.get("pkAttendanceRequestID", 0),
                    attendance_date=row.get("attendanceDate", ""),
                    status=row.get("approvalStatus") or row.get("approvalStatusName") or row.get("status") or "Pending",
                    reason=row.get("reason", "") or "--",
                    reason_type=row.get("attendanceReasonType", "") or "",
                    raw_data=row,
                )
            )
    return records


def get_missing_attendance_days(
    client: FlowHCMClient,
    year: int,
    month: int,
) -> Tuple[List[date], List[DayAttendanceStatus]]:
    """Detect calendar absent days that do not have an active (pending/approved) request logged."""
    flags = get_attendance_flags(client, year, month)
    absent_statuses = [f for f in flags if f.is_absent]
    absent_dates = [f.date_val for f in absent_statuses]

    start_str = f"{year}-{month:02d}-01"
    end_str = f"{year}-{month:02d}-{calendar.monthrange(year, month)[1]:02d}"
    requests = get_attendance_requests(client, from_date=start_str, to_date=end_str, page_size=100)

    logged_dates: Set[date] = set()
    for req in requests:
        st_lower = (req.status or "").strip().lower()
        if st_lower and st_lower not in _RESOLVED_ATTENDANCE_STATUSES:
            # Rejected/Cancelled/Failed requests should not hide missing days
            if any(bad in st_lower for bad in ("reject", "cancel", "fail")):
                continue
        try:
            d = parse_date(req.attendance_date)
            logged_dates.add(d)
        except Exception:
            pass

    missing = [d for d in absent_dates if d not in logged_dates]
    return missing, absent_statuses


def build_attendance_payload(
    work_day: date,
    client: FlowHCMClient,
    shift: ShiftConfig,
    reason: str = "",
    reason_type_id: str = "4",
) -> dict[str, Any]:
    """Construct the payload required by InsertAttendanceRequest."""
    sign_out_day = work_day + timedelta(days=1) if shift.overnight else work_day
    day_s = work_day.strftime(DATE_FMT_API)
    out_s = sign_out_day.strftime(DATE_FMT_API)

    return {
        "CreateAttendanceRequestMasterRequest": [
            {
                "pkAttendanceRequestID": "",
                "fkEmployeeID": client.auth.employee_id,
                "attendanceDate": day_s,
                "reason": reason,
                "status": "SignIn",
                "requestDate": day_s,
                "requestTime": shift.sign_in,
                "isDeleted": False,
                "isMachineLog": False,
                "fkAttendanceReasonTypeID": str(reason_type_id),
                "isBreakLog": False,
                "isUpdate": False,
            },
            {
                "pkAttendanceRequestID": "",
                "fkEmployeeID": client.auth.employee_id,
                "attendanceDate": day_s,
                "reason": reason,
                "status": "SignOut",
                "requestDate": out_s,
                "requestTime": shift.sign_out,
                "isDeleted": False,
                "isMachineLog": False,
                "fkAttendanceReasonTypeID": str(reason_type_id),
                "isBreakLog": False,
                "isUpdate": False,
            },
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
    client: FlowHCMClient,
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
    success = status == 200 and isinstance(resp, dict) and resp.get("code") == 200
    msg = ""
    req_id = None

    if isinstance(resp, dict):
        infos = resp.get("informations", [{}])
        info = infos[0] if infos and isinstance(infos[0], dict) else {}
        msg = info.get("message") or resp.get("message", "Request completed")
        req_id = info.get("attendanceRequestID")
    else:
        msg = str(resp)

    return success, msg, req_id


def submit_attendance_batch(
    client: FlowHCMClient,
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
    client: FlowHCMClient,
    request_id: int,
    comments: str = "Cancelled by user",
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Cancel a previously submitted attendance request."""
    if dry_run:
        return True, f"DRY-RUN: Would cancel attendance request #{request_id}"
    params = {
        "attendanceRequestID": request_id,
        "employeeID": client.auth.employee_id,
        "employeeName": client.auth.employee_name,
        "comments": comments,
    }
    status, resp = client.request("attendanceRequest/CancelAttendanceRequest", method="POST", params=params, raw_data=b"")
    success = status == 200 and isinstance(resp, dict) and resp.get("code") == 200
    msg = resp.get("message", str(resp)) if isinstance(resp, dict) else str(resp)
    return success, msg


def get_attendance_approval_route(client: FlowHCMClient, request_id: int) -> List[dict[str, Any]]:
    """Retrieve the approval hierarchy and pending approvers for an attendance request."""
    params = {"attendanceRequestID": request_id}
    status, resp = client.request("attendanceRequest/AttendanceApprovalRouteData", method="POST", params=params, raw_data=b"")
    if status == 200 and isinstance(resp, dict):
        return resp.get("leaveApprovalRoute", [])
    return []


def punch_attendance(
    client: FlowHCMClient,
    punch_type: str = "in",  # "in" or "out"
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
    if dry_run:
        return True, f"DRY-RUN: Would punch {punch_type} at {time_str} ({work_from})"

    status, resp = client.request("attendanceAnalysis/InsertAttendance", method="POST", json_data=payload)
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", "Attendance punch processed") if isinstance(resp, dict) else str(resp)
    return success, msg


def submit_remote_work(
    client: FlowHCMClient,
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
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", "Remote work submitted") if isinstance(resp, dict) else str(resp)
    return success, msg


# ---------------------------------------------------------------------------
# Exemption, Shift, and Remote Work Request Management
# ---------------------------------------------------------------------------

def get_exemption_dropdowns(client: FlowHCMClient) -> Dict[str, Any]:
    """Fetch dropdown options for attendance exemption requests."""
    data = client.get("ExemptionRequest/GetExemptionRequestDropDownData")
    return data if isinstance(data, dict) else {}


def list_exemption_requests(
    client: FlowHCMClient,
    page: int = 1,
    page_size: int = 30,
    exemption_date: str = "",
    approval_status_id: int = 0,
) -> List[Dict[str, Any]]:
    """List submitted attendance exemption requests via ExemptionRequest/FillGrid."""
    query = {
        "pageIndex": page,
        "pageSize": page_size,
        "fkEmployeeIds": str(client.auth.employee_id),
        "flageTypeId": 0,
        "requestId": 1,
        "employeeName": "",
        "employeeCode": "",
        "exemptionDate": exemption_date,
        "approvalStatusId": approval_status_id,
        "exemptionreasontypeid": 0,
        "flagmark": 0,
    }
    data = client.post("ExemptionRequest/FillGrid", json_data=query)
    if isinstance(data, dict):
        rows = data.get("exemptionRequest") or []
        if rows and isinstance(rows[0], dict) and "Table" in rows[0]:
            return [r for r in rows[0]["Table"] if isinstance(r, dict)]
        return [r for r in rows if isinstance(r, dict)]
    return []


def submit_exemption_request(
    client: FlowHCMClient,
    exemption_date: date | str,
    reason: str,
    flag_id: int = 0,
    reason_type_id: int = 0,
    dry_run: bool = False,
) -> Tuple[bool, str, Optional[int]]:
    """Submit an attendance exemption request via ExemptionRequest/InsertExemption."""
    dt = parse_date(exemption_date)
    payload = {
        "fkAttendanceFlagId": int(flag_id),
        "exemptionDate": dt.strftime(DATE_FMT_API),
        "fkEmployeeId": int(client.auth.employee_id),
        "reason": reason,
        "fkExemptionReasonTypeId": int(reason_type_id),
    }
    if dry_run:
        return True, f"DRY-RUN: Would submit exemption request for {payload['exemptionDate']}", None

    status, resp = client.request(
        "ExemptionRequest/InsertExemption",
        method="POST",
        params={"employeeName": client.auth.employee_name},
        json_data=payload,
    )
    ok = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    infos = resp.get("informations", [{}]) if isinstance(resp, dict) else [{}]
    info0 = infos[0] if infos and isinstance(infos[0], dict) else {}
    msg = info0.get("message") or (resp.get("message") if isinstance(resp, dict) else str(resp))
    rid = info0.get("exemptionRequestID") or info0.get("pkExemptionRequestID")
    return ok, str(msg), int(rid) if rid is not None else None


def cancel_exemption_request(
    client: FlowHCMClient,
    request_id: int,
    comments: str = "Cancelled by user",
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Cancel an exemption request via ExemptionRequest/CancelExemeptRequest."""
    if dry_run:
        return True, f"DRY-RUN: Would cancel exemption request #{request_id}"
    status, resp = client.request(
        "ExemptionRequest/CancelExemeptRequest",
        method="POST",
        params={
            "pkExemptionRequestID": int(request_id),
            "fkEmployeeId": int(client.auth.employee_id),
            "employeeName": client.auth.employee_name,
            "comments": comments,
            "routeTypeName": "Exemption",
        },
        raw_data=b"",
    )
    ok = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", str(resp)) if isinstance(resp, dict) else str(resp)
    return ok, msg


def get_exemption_approval_route(client: FlowHCMClient, request_id: int) -> List[Dict[str, Any]]:
    """Retrieve approval route for an exemption request."""
    status, resp = client.request(
        "ExemptionRequest/ExemptionRequestRouteData",
        method="POST",
        params={"exemptionRequestID": int(request_id)},
        raw_data=b"",
    )
    if status == 200 and isinstance(resp, dict):
        return resp.get("leaveApprovalRoute") or []
    return []


def list_shift_requests(
    client: FlowHCMClient,
    page: int = 1,
    page_size: int = 30,
    request_date: str = "",
    approval_status_id: int = 0,
) -> List[Dict[str, Any]]:
    """List submitted shift change requests via ShiftRequest/FillGrid."""
    query = {
        "pageIndex": page,
        "pageSize": page_size,
        "fkEmployeeIds": str(client.auth.employee_id),
        "empCode": "",
        "approvalStatusId": approval_status_id,
        "reqfilterDate": request_date,
        "employeeName": "",
        "requestId": 1,
        "flagmark": 0,
    }
    data = client.post("ShiftRequest/FillGrid", json_data=query)
    if isinstance(data, dict):
        rows = data.get("shiftRequest") or []
        if rows and isinstance(rows[0], dict) and "Table" in rows[0]:
            return [r for r in rows[0]["Table"] if isinstance(r, dict)]
        return [r for r in rows if isinstance(r, dict)]
    return []


def get_current_shift(client: FlowHCMClient, employee_id: Optional[int] = None) -> Dict[str, Any]:
    """Fetch current shift assignment via ShiftRequest/GetEmployeeCurrentShift."""
    emp_id = int(employee_id or client.auth.employee_id or 0)
    data = client.get("ShiftRequest/GetEmployeeCurrentShift", params={"employeeID": emp_id})
    return data if isinstance(data, dict) else {"raw": data}


def cancel_shift_request(
    client: FlowHCMClient,
    request_id: int,
    comments: str = "Cancelled by user",
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Cancel a shift change request via ShiftRequest/CancelShiftRequest."""
    if dry_run:
        return True, f"DRY-RUN: Would cancel shift request #{request_id}"
    status, resp = client.request(
        "ShiftRequest/CancelShiftRequest",
        method="POST",
        params={
            "pkemployeeShiftRequestID": int(request_id),
            "employeeID": int(client.auth.employee_id),
            "employeeName": client.auth.employee_name,
            "comments": comments,
            "routeTypeName": "Shift Request",
            "attendanceRouteTypeId": 5,
        },
        raw_data=b"",
    )
    ok = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", str(resp)) if isinstance(resp, dict) else str(resp)
    return ok, msg


def get_shift_approval_route(client: FlowHCMClient, request_id: int) -> List[Dict[str, Any]]:
    """Retrieve approval route for a shift request."""
    data = client.get("ShiftRequest/ShiftApprovalRouteData", params={"pkEmpShiftRequestID": int(request_id)})
    if isinstance(data, dict):
        return data.get("leaveApprovalRoute") or []
    return []


def list_remote_work_requests(
    client: FlowHCMClient,
    page: int = 1,
    page_size: int = 30,
    attendance_date: str = "",
    approval_status_id: int = 0,
) -> List[Dict[str, Any]]:
    """List submitted remote work requests via RemoteWorkRequest/FillGrid."""
    query = {
        "pageIndex": page,
        "pageSize": page_size,
        "fkEmployeeId": str(client.auth.employee_id),
        "empCode": "",
        "approvalStatusId": approval_status_id,
        "attendanceDate": attendance_date,
        "employeeName": "",
        "requestId": 1,
        "flagmark": 0,
    }
    data = client.post("RemoteWorkRequest/FillGrid", json_data=query)
    if isinstance(data, dict):
        rows = data.get("remoteWorkRequest") or []
        if rows and isinstance(rows[0], dict) and "Table" in rows[0]:
            return [r for r in rows[0]["Table"] if isinstance(r, dict)]
        return [r for r in rows if isinstance(r, dict)]
    return []


def cancel_remote_work_request(
    client: FlowHCMClient,
    request_id: int,
    comments: str = "Cancelled by user",
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Cancel a remote work request via RemoteWorkRequest/CancelRemoteWorkRequest."""
    if dry_run:
        return True, f"DRY-RUN: Would cancel remote work request #{request_id}"
    status, resp = client.request(
        "RemoteWorkRequest/CancelRemoteWorkRequest",
        method="POST",
        params={
            "pkRemoteWorkMasterID": int(request_id),
            "employeeID": int(client.auth.employee_id),
            "employeeName": client.auth.employee_name,
            "comments": comments,
        },
        raw_data=b"",
    )
    ok = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", str(resp)) if isinstance(resp, dict) else str(resp)
    return ok, msg


def get_remote_work_approval_route(client: FlowHCMClient, request_id: int) -> List[Dict[str, Any]]:
    """Retrieve approval route for a remote work request."""
    status, resp = client.request(
        "RemoteWorkRequest/RemoteWorkApprovalRouteData",
        method="POST",
        params={"remoteWorkMasterId": int(request_id)},
        raw_data=b"",
    )
    if status == 200 and isinstance(resp, dict):
        return resp.get("leaveApprovalRoute") or []
    return []

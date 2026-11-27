"""Leave management service for FlowHCM."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from flowhcm.client import FlowHCMClient
from flowhcm.models import (
    DATE_FMT_API,
    LeaveBalance,
    LeaveDayCountResult,
    LeaveRequestRecord,
    parse_date,
)


def get_leave_balances(client: FlowHCMClient) -> List[LeaveBalance]:
    """Fetch current employee leave balances across all quota categories."""
    endpoint = f"leaveRequest/LeaveBalanceData?employeeID={client.auth.employee_id}"
    data = client.post(endpoint, raw_data=b"")
    results: List[LeaveBalance] = []

    if isinstance(data, dict):
        items = data.get("leaveBalance", [])
        for item in items:
            results.append(
                LeaveBalance(
                    leave_type_id=item.get("pkLeaveTypeID", 0),
                    leave_type_name=item.get("leaveTypeName", "Unknown"),
                    quota_id=item.get("employeeLeaveQuotaID", 0),
                    entitled=float(item.get("leaveEntitled", 0.0)),
                    taken=float(item.get("leaveTaken", 0.0)),
                    pending=float(item.get("leavePending", 0.0)),
                    balance=float(item.get("leavebalance", 0.0)),
                    accrual_id=int(item.get("LeaveAccuralId", 2)),
                    raw_data=item,
                )
            )
    return results


def resolve_leave_quota(client: FlowHCMClient, query: str) -> Optional[LeaveBalance]:
    """Find a leave quota matching a user-provided name (e.g. 'sick', 'annual', 'unpaid')."""
    balances = get_leave_balances(client)
    q = query.strip().lower()

    for b in balances:
        name = b.leave_type_name.lower()
        if q == name or q in name:
            return b

    aliases = {
        "pto": "annual",
        "vacation": "annual",
        "medical": "sick",
        "wedding": "self-wedding",
    }
    target = aliases.get(q)
    if target:
        for b in balances:
            if target in b.leave_type_name.lower():
                return b

    return None


def get_leave_durations(client: FlowHCMClient, leave_type_id: int) -> List[Dict[str, Any]]:
    """Fetch valid leave duration options (Full Day, Half Day, Short Leave) for a leave type."""
    status, resp = client.request(
        "leaveRequest/GetLeaveTypeDurationData",
        method="POST",
        params={"leaveTypeId": leave_type_id},
        raw_data=b"",
    )
    if status == 200 and isinstance(resp, dict):
        return resp.get("leaveTypeDuration", []) or []
    return []


def get_leave_day_count(
    client: FlowHCMClient,
    from_date: date | str,
    to_date: Optional[date | str] = None,
    leave_type_id: int = 0,
    duration_id: int = 702,
) -> LeaveDayCountResult:
    """Preview effective leave days & sandwich-rule impact before submitting."""
    from_dt = parse_date(from_date)
    to_dt = parse_date(to_date) if to_date else from_dt
    params = {
        "fromDate": from_dt.strftime(DATE_FMT_API),
        "toDate": to_dt.strftime(DATE_FMT_API),
        "leaveDuration": duration_id,
        "employeeID": int(client.auth.employee_id or 0),
        "leaveTypeID": leave_type_id,
    }
    status, resp = client.request("leaveRequest/GetLeaveDayCount", method="POST", params=params, raw_data=b"")
    if status == 200 and isinstance(resp, dict):
        infos = resp.get("informations", [{}])
        info = infos[0] if infos and isinstance(infos[0], dict) else {}
        return LeaveDayCountResult(
            club_count=float(info.get("clubCount", 0) or 0),
            sandwich_count=float(info.get("sandwichCount", 0) or 0),
            message=resp.get("message", ""),
            raw_data=resp,
        )
    return LeaveDayCountResult(club_count=0.0, sandwich_count=0.0, message=str(resp))


def get_leave_requests(client: FlowHCMClient, page_size: int = 20) -> List[LeaveRequestRecord]:
    """Retrieve submitted leave requests."""
    grid_param = {
        "pageIndex": 1,
        "pageSize": page_size,
        "employeeid": str(client.auth.employee_id),
        "requestfilterid": 0,
        "leavestatusID": 0,
        "leavetypeid": 0,
        "startDate": "1992-01-01",
        "endDate": "1992-01-01",
        "flagmark": 0,
    }
    data = client.post("leaveRequest/FillGrid", json_data=grid_param)
    results: List[LeaveRequestRecord] = []

    if isinstance(data, dict):
        items = data.get("leaveRequest", [])
        for item in items:
            results.append(
                LeaveRequestRecord(
                    master_id=item.get("pkLeaveRequestMasterID", 0),
                    leave_type_name=item.get("leaveTypeName", "Unknown"),
                    from_date=item.get("fromDate", ""),
                    to_date=item.get("toDate", ""),
                    status=item.get("status") or item.get("leaveStatusName") or "Pending",
                    reason=item.get("reason", "") or "--",
                    leave_type_id=int(item.get("fkLeaveType") or item.get("fkLeaveTypeID") or item.get("leaveTypeID") or 0),
                    raw_data=item,
                )
            )
    return results


def submit_leave_request(
    client: FlowHCMClient,
    leave_type_query: str,
    from_date: date | str,
    to_date: Optional[date | str] = None,
    reason: Optional[str] = None,
    duration_id: int = 702,  # 702 = Full Day
    attachment_path: Optional[str | Path] = None,
    sandwich_days: int = 0,
    dry_run: bool = False,
) -> Tuple[bool, str, Optional[int]]:
    """Submit a leave request with automatic quota resolution, optional attachment, and email dispatch."""
    quota = resolve_leave_quota(client, leave_type_query)
    if not quota:
        all_quotas = get_leave_balances(client)
        available = ", ".join(q.leave_type_name for q in all_quotas)
        return False, f"Unknown leave type '{leave_type_query}'. Available: {available}", None

    from_dt = parse_date(from_date)
    to_dt = parse_date(to_date) if to_date else from_dt
    if to_dt < from_dt:
        return False, "--to date cannot be earlier than --from date", None

    from_s = from_dt.strftime(DATE_FMT_API)
    to_s = to_dt.strftime(DATE_FMT_API)
    req_reason = reason or quota.leave_type_name

    file_data, ext, file_name = ("", "", "")
    if attachment_path:
        file_data, ext, file_name = FlowHCMClient.encode_attachment(attachment_path)

    payload = {
        "fkEmployeeID": client.auth.employee_id,
        "reason": req_reason,
        "fromDate": from_s,
        "toDate": to_s,
        "fkLeaveType": quota.leave_type_id,
        "fkLeaveDurationID": duration_id,
        "leaveAccuralId": quota.accrual_id,
        "fileData": file_data,
        "extension": ext,
        "fileName": file_name,
        "empLeaveQuotaID": quota.quota_id,
        "isStationLeave": 0,
        "StationAddress": "",
    }

    if dry_run:
        attach_note = f" with attachment '{file_name}'" if file_name else ""
        return True, f"DRY-RUN payload for {quota.leave_type_name} ({from_s} to {to_s}){attach_note}", None

    params = {"employeeName": client.auth.employee_name, "sandwitchDays": int(sandwich_days)}
    status, resp = client.request("leaveRequest/InsertLeaveRequest", method="POST", params=params, json_data=payload)

    success = status == 200 and isinstance(resp, dict) and resp.get("code") == 200
    leave_id = None
    msg = ""

    if success and isinstance(resp, dict):
        infos = resp.get("informations", [{}])
        leave_id = infos[0].get("leaveRequestID") if infos and isinstance(infos[0], dict) else None
        msg = f"Leave Request created successfully (id={leave_id})"
        if leave_id:
            try:
                client.request(f"leaveRequest/SendEmail?leaveMasterId={leave_id}", method="POST", raw_data=b"")
            except Exception:
                pass
    else:
        msg = resp.get("message", str(resp)) if isinstance(resp, dict) else str(resp)

    return success, msg, leave_id


def cancel_leave_request(
    client: FlowHCMClient,
    request_id: int,
    leave_type_id: Optional[int] = None,
    comments: str = "Cancelled by user",
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Cancel a previously submitted leave request (auto-resolving leaveTypeID when omitted)."""
    resolved_type_id = leave_type_id
    if resolved_type_id is None:
        try:
            for req in get_leave_requests(client, page_size=50):
                if req.master_id == request_id and req.leave_type_id:
                    resolved_type_id = req.leave_type_id
                    break
        except Exception:
            pass
    if resolved_type_id is None:
        resolved_type_id = 9

    if dry_run:
        return True, f"DRY-RUN: Would cancel leave request #{request_id} (leaveTypeID={resolved_type_id})"

    params = {
        "leaveRequestID": request_id,
        "employeeID": client.auth.employee_id,
        "leaveTypeID": resolved_type_id,
        "employeeName": client.auth.employee_name,
        "comments": comments,
    }
    status, resp = client.request("leaveRequest/CancelLeaveRequest", method="POST", params=params, raw_data=b"")
    success = status == 200 and isinstance(resp, dict) and resp.get("code") == 200
    msg = resp.get("message", str(resp)) if isinstance(resp, dict) else str(resp)
    return success, msg


def get_leave_approval_route(client: FlowHCMClient, request_id: int) -> List[dict[str, Any]]:
    """Retrieve the approval hierarchy and pending approvers for a leave request."""
    params = {"leaveRequestID": request_id, "intfkLeaveRouteType": 1}
    status, resp = client.request("leaveRequest/LeaveApprovalRouteData", method="POST", params=params, raw_data=b"")
    if status == 200 and isinstance(resp, dict):
        return resp.get("leaveApprovalRoute", [])
    return []


def download_leave_attachment(
    client: FlowHCMClient,
    file_name: str,
    leave_request_id: int,
    title: str = "",
    created_on: str = "",
    out_path: Optional[str | Path] = None,
) -> Tuple[bytes, Optional[Path]]:
    """Download an attachment linked to a leave request."""
    params = {
        "fileName": file_name,
        "pkLeaveRequestMasterID": leave_request_id,
        "title": title,
        "createdOn": created_on,
    }
    data, written, _ = client.download_file(
        "leaveRequest/DownloadAttachment",
        method="GET",
        params=params,
        out_path=out_path,
    )
    return data, written

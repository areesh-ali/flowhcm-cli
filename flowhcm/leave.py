"""Leave management service for FlowHCM."""

from __future__ import annotations

from datetime import date
from typing import Any, List, Optional, Tuple

from flowhcm.client import FlowHCMClient
from flowhcm.models import DATE_FMT_API, LeaveBalance, LeaveRequestRecord, parse_date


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

    # Exact or substring match
    for b in balances:
        name = b.leave_type_name.lower()
        if q == name or q in name:
            return b

    # Common aliases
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
    dry_run: bool = False,
) -> Tuple[bool, str, Optional[int]]:
    """Submit a leave request with automatic quota resolution and email dispatch."""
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

    payload = {
        "fkEmployeeID": client.auth.employee_id,
        "reason": req_reason,
        "fromDate": from_s,
        "toDate": to_s,
        "fkLeaveType": quota.leave_type_id,
        "fkLeaveDurationID": duration_id,
        "leaveAccuralId": quota.accrual_id,
        "fileData": "",
        "extension": "",
        "fileName": "",
        "empLeaveQuotaID": quota.quota_id,
        "isStationLeave": 0,
        "StationAddress": "",
    }

    if dry_run:
        return True, f"DRY-RUN payload for {quota.leave_type_name} ({from_s} to {to_s})", None

    params = {"employeeName": client.auth.employee_name, "sandwitchDays": 0}
    status, resp = client.request("leaveRequest/InsertLeaveRequest", method="POST", params=params, json_data=payload)

    success = status == 200 and isinstance(resp, dict) and resp.get("code") == 200
    leave_id = None
    msg = ""

    if success and isinstance(resp, dict):
        leave_id = resp.get("informations", [{}])[0].get("leaveRequestID")
        msg = f"Leave Request created successfully (id={leave_id})"
        # Send confirmation email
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
    leave_type_id: int = 9,
    comments: str = "Cancelled by user",
) -> Tuple[bool, str]:
    """Cancel a previously submitted leave request."""
    params = {
        "leaveRequestID": request_id,
        "employeeID": client.auth.employee_id,
        "leaveTypeID": leave_type_id,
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

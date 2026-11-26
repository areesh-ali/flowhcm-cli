"""Approvals and Manager Workflow service for FlowHCM."""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from flowhcm.client import FlowHCMClient
from flowhcm.models import PendingApprovalItem


def get_pending_approvals(client: FlowHCMClient) -> Dict[str, List[PendingApprovalItem]]:
    """Retrieve all pending approval items across Attendance, Leave, Expense, and Tickets."""
    data = client.get("EssDashboard/GetApprovelsDashBoardData")
    results: Dict[str, List[PendingApprovalItem]] = {
        "attendance": [],
        "leave": [],
        "expense": [],
        "ticket": [],
    }

    if not isinstance(data, dict):
        return results

    # Attendance Approvals
    for item in data.get("approveDasboardAttendance", []):
        results["attendance"].append(
            PendingApprovalItem(
                request_id=item.get("attendanceRequestID") or item.get("requestID") or 0,
                request_type="Attendance",
                employee_name=item.get("employeeName", "--"),
                submission_date=item.get("attendanceDate") or item.get("requestDate") or "--",
                details=f"Reason: {item.get('reason', '--')}",
                raw_data=item,
            )
        )

    # Leave Approvals
    for item in data.get("approveDasboard", []):
        results["leave"].append(
            PendingApprovalItem(
                request_id=item.get("leaveRequestID") or item.get("requestID") or 0,
                request_type="Leave",
                employee_name=item.get("employeeName", "--"),
                submission_date=item.get("fromDate", "--"),
                details=f"Leave: {item.get('leaveType', '--')} ({item.get('daysCount', 1)} days)",
                raw_data=item,
            )
        )

    # Ticket Requests
    for item in data.get("ticketRequestsData", []):
        results["ticket"].append(
            PendingApprovalItem(
                request_id=item.get("pkHelpTicketId", 0),
                request_type="Ticket",
                employee_name=item.get("employeeName", "--"),
                submission_date=item.get("createdOn", "--"),
                details=f"Title: {item.get('title', '--')}",
                raw_data=item,
            )
        )

    return results


def process_leave_approval(
    client: FlowHCMClient,
    request_id: int,
    action: str = "Approved",  # "Approved" or "Rejected"
    comments: str = "Processed via FlowHCM CLI",
    route_type_id: int = 1,
) -> Tuple[bool, str]:
    """Approve or reject a submitted leave request (manager action)."""
    params = {
        "leaveRequestID": request_id,
        "leaveStatusID": 0,
        "employeeID": client.auth.employee_id,
        "action": action,
        "fkLeaveRouteTypeID": route_type_id,
        "comments": comments,
        "forcefullyApproved": 0,
    }
    status, resp = client.request("leaveApproval/ApprovedRejectLeave", method="POST", params=params, raw_data=b"")
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", f"Leave request {action.lower()} successfully") if isinstance(resp, dict) else str(resp)
    return success, msg


def process_employee_approval(
    client: FlowHCMClient,
    request_id: int,
    action: str = "Approved",  # "Approved" or "Rejected"
    comments: str = "Processed via FlowHCM CLI",
    route_type_id: int = 1,
) -> Tuple[bool, str]:
    """Approve or reject an employee profile or general request."""
    params = {
        "multiAppRejRequestID": request_id,
        "employeeID": client.auth.employee_id,
        "action": action,
        "employeeRouteTypeId": route_type_id,
        "comments": comments,
    }
    status, resp = client.request("EmployeeApprovals/ApproveRejectMultipleEmployeeRequests", method="POST", params=params, raw_data=b"")
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", f"Request {action.lower()} successfully") if isinstance(resp, dict) else str(resp)
    return success, msg

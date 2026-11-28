"""Approvals and Manager Workflow service for FlowHCM."""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from flowhcm.client import FlowHCMClient
from flowhcm.models import PendingApprovalItem


def get_pending_approvals(client: FlowHCMClient) -> Dict[str, List[PendingApprovalItem]]:
    """Retrieve pending approval items across Attendance, Leave, Expense, and Tickets."""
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
                approval_status_id=int(item.get("approvalStatusID") or 0),
                route_type_id=int(item.get("attendanceRouteTypeId") or item.get("fkAttendanceRouteTypeID") or 1),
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
                approval_status_id=int(item.get("leaveStatusID") or 0),
                route_type_id=int(item.get("fkLeaveRouteTypeID") or 1),
                raw_data=item,
            )
        )

    # Expense Approvals (when returned by ESS dashboard)
    for item in data.get("approveDasboardExpense", []) or data.get("expenseApproval", []) or []:
        results["expense"].append(
            PendingApprovalItem(
                request_id=item.get("pkExpenseRequestMasterID") or item.get("expenseRequestID") or 0,
                request_type="Expense",
                employee_name=item.get("employeeName", "--"),
                submission_date=item.get("requestedDate") or item.get("createdOn") or "--",
                details=f"{item.get('categoryName', 'Expense')}: {item.get('amount', 0)}",
                approval_status_id=int(item.get("approvalStatusID") or 0),
                route_type_id=int(item.get("expenseRouteTypeId") or 1),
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

    results["payroll"] = []
    results["performance"] = []
    results["recruitment"] = []
    return results


def get_pending_payroll_approvals(
    client: FlowHCMClient,
    page: int = 1,
    page_size: int = 20,
    route_type_id: int = 0,
) -> List[PendingApprovalItem]:
    """Query pending payroll approvals (Overtime, Advance Salary, Loan) from PayrollApprovals/FillGrid."""
    query = {
        "payrollRouteTypeID": route_type_id,
        "approvalStatusID": 1,
        "employeeName": "",
        "empCode": "",
        "employeeid": "0",
        "flagMark": 0,
        "pageIndex": page,
        "pageSize": page_size,
    }
    data = client.post("PayrollApprovals/FillGrid", json_data=query)
    items: List[PendingApprovalItem] = []
    if isinstance(data, dict):
        rows = data.get("payrollApproval") or data.get("payrollApprovals") or []
        if rows and isinstance(rows[0], dict) and "Table" in rows[0]:
            rows = rows[0]["Table"]
        for r in rows:
            if not isinstance(r, dict):
                continue
            items.append(
                PendingApprovalItem(
                    request_id=int(r.get("payrollRequestID") or r.get("pkPayrollRequestID") or r.get("requestID") or 0),
                    request_type="Payroll",
                    employee_name=r.get("employeeName", "--"),
                    submission_date=r.get("requestDate") or r.get("createdOn") or "--",
                    details=f"{r.get('payrollRouteTypeName', 'Payroll')}: {r.get('title') or r.get('description') or '--'}",
                    approval_status_id=int(r.get("approvalStatusID") or r.get("fkApprovalStatusID") or 0),
                    route_type_id=int(r.get("payrollRouteTypeId") or r.get("fkPayrollRouteTypeId") or route_type_id or 3),
                    raw_data=r,
                )
            )
    return items


def get_pending_performance_approvals(
    client: FlowHCMClient,
    page: int = 1,
    page_size: int = 20,
) -> List[PendingApprovalItem]:
    """Query pending performance approvals from PerformanceApproval/FillGrid."""
    query = {
        "pageIndex": page,
        "pageSize": page_size,
        "employeeName": "",
        "empCode": "",
        "employeeID": 0,
        "stationID": 0,
        "performanceSetupId": 0,
        "reviewCategoryId": 0,
        "reviewTitleId": 0,
        "approvalStatusId": 1,
        "routeTypeID": 0,
        "approvalType": 0,
        "flagmark": 0,
    }
    data = client.post("PerformanceApproval/FillGrid", json_data=query)
    items: List[PendingApprovalItem] = []
    if isinstance(data, dict):
        rows = data.get("performanceApproval") or data.get("performanceApprovals") or []
        for r in rows:
            if not isinstance(r, dict):
                continue
            items.append(
                PendingApprovalItem(
                    request_id=int(r.get("pkPerformanceReviewID") or r.get("requestID") or 0),
                    request_type="Performance",
                    employee_name=r.get("employeeName", "--"),
                    submission_date=r.get("submissionDate") or r.get("createdOn") or "--",
                    details=r.get("reviewTitle") or r.get("title") or "--",
                    approval_status_id=int(r.get("approvalStatusID") or 0),
                    route_type_id=int(r.get("routeTypeID") or r.get("fkRouteTypeID") or 1),
                    raw_data=r,
                )
            )
    return items


def get_pending_recruitment_approvals(
    client: FlowHCMClient,
    page: int = 1,
    page_size: int = 20,
) -> List[PendingApprovalItem]:
    """Query pending recruitment approvals from RecruitmentApprovals/FillGrid."""
    query = {
        "pageIndex": page,
        "pageSize": page_size,
        "fkEmployeeIds": "",
        "employeeName": "",
        "employeeCode": "",
        "recruitmentRouteTypeId": 0,
        "approvalType": 0,
        "approvalstatusID": 1,
        "flagmark": 0,
    }
    data = client.post("RecruitmentApprovals/FillGrid", json_data=query)
    items: List[PendingApprovalItem] = []
    if isinstance(data, dict):
        rows = data.get("recruitmentApproval") or data.get("recruitmentApprovals") or []
        for r in rows:
            if not isinstance(r, dict):
                continue
            items.append(
                PendingApprovalItem(
                    request_id=int(r.get("pkRecruitmentRequestID") or r.get("recruitmentRequestID") or r.get("requestID") or 0),
                    request_type="Recruitment",
                    employee_name=r.get("employeeName", "--"),
                    submission_date=r.get("createdOn") or "--",
                    details=r.get("jobTitle") or r.get("title") or "--",
                    approval_status_id=int(r.get("approvalStatusID") or 0),
                    route_type_id=int(r.get("recruitmentRouteTypeId") or 1),
                    raw_data=r,
                )
            )
    return items


def get_pending_attendance_approvals(
    client: FlowHCMClient,
    page: int = 1,
    page_size: int = 20,
) -> List[PendingApprovalItem]:
    """Query pending attendance/timesheet approvals from TimeSheetApprovals/FillGrid."""
    query = {
        "pageIndexFilter": page,
        "pageSizeFilter": page_size,
        "employeeidFilter": 0,
        "approvalstatusIDFilter": 1,
        "attendanceFromDate": "",
        "attendanceToDate": "",
        "flagMark": 0,
    }
    data = client.post("TimeSheetApprovals/FillGrid", json_data=query)
    items: List[PendingApprovalItem] = []
    if isinstance(data, dict):
        rows = data.get("attendanceApproval", []) or data.get("timeSheetApprovals", []) or []
        if rows and isinstance(rows[0], dict) and "Table" in rows[0]:
            rows = rows[0]["Table"]
        for r in rows:
            items.append(
                PendingApprovalItem(
                    request_id=int(r.get("pkAttendanceRequestID") or r.get("attendanceRequestID") or r.get("requestID") or 0),
                    request_type="Attendance",
                    employee_name=r.get("employeeName", "--"),
                    submission_date=r.get("attendanceDate") or r.get("requestDate") or "--",
                    details=r.get("reason", "--"),
                    approval_status_id=int(r.get("approvalStatusID") or 0),
                    route_type_id=int(r.get("attendanceRouteTypeId") or 1),
                    raw_data=r,
                )
            )
    return items


def get_pending_expense_approvals(
    client: FlowHCMClient,
    page: int = 1,
    page_size: int = 20,
) -> List[PendingApprovalItem]:
    """Query pending expense approvals from ExpenseApprovals/FillGrid."""
    query = {
        "pageIndexFilter": page,
        "pageSizeFilter": page_size,
        "requestIDFilter": 0,
        "yearIDFilter": 0,
        "monthIDFilter": 0,
        "employeeidFilter": 0,
        "approvalstatusIDFilter": 1,
        "flagMark": 0,
        "expenseTypeId": 0,
        "categoryId": 0,
        "isPaid": 0,
        "isAdvance": 0,
    }
    data = client.post("ExpenseApprovals/FillGrid", json_data=query)
    items: List[PendingApprovalItem] = []
    if isinstance(data, dict):
        rows = data.get("expenseApproval", []) or data.get("expenseRequest", []) or []
        for r in rows:
            items.append(
                PendingApprovalItem(
                    request_id=int(r.get("pkExpenseRequestMasterID") or r.get("expenseRequestID") or 0),
                    request_type="Expense",
                    employee_name=r.get("employeeName", "--"),
                    submission_date=r.get("requestedDate") or r.get("createdOn") or "--",
                    details=f"{r.get('categoryName', 'Expense')} ({r.get('amount', 0)})",
                    approval_status_id=int(r.get("approvalStatusID") or 0),
                    route_type_id=int(r.get("expenseRouteTypeId") or 1),
                    raw_data=r,
                )
            )
    return items


def process_leave_approval(
    client: FlowHCMClient,
    request_id: int,
    action: str = "Approved",
    comments: str = "Processed via FlowHCM CLI",
    route_type_id: int = 1,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Approve or reject a submitted leave request (manager action)."""
    if dry_run:
        return True, f"DRY-RUN: Would mark leave request #{request_id} as {action}"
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


def process_attendance_approval(
    client: FlowHCMClient,
    request_id: int,
    action: str = "Approved",
    comments: str = "Processed via FlowHCM CLI",
    approval_status_id: int = 0,
    route_type_id: int = 1,
    forcefully_approved: int = 0,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Approve or reject a submitted attendance/timesheet request."""
    if dry_run:
        return True, f"DRY-RUN: Would mark attendance request #{request_id} as {action}"
    params = {
        "attendanceRequestID": request_id,
        "approvalStatusID": approval_status_id,
        "employeeID": client.auth.employee_id,
        "action": action,
        "employeeName": client.auth.employee_name,
        "comments": comments,
        "attendanceRouteTypeId": route_type_id,
        "forcefullyapproved": forcefully_approved,
    }
    status, resp = client.request(
        "TimeSheetApprovals/ApprovedRejectAttendance",
        method="POST",
        params=params,
        raw_data=b"",
    )
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", f"Attendance request {action.lower()} successfully") if isinstance(resp, dict) else str(resp)
    return success, msg


def process_expense_approval(
    client: FlowHCMClient,
    request_id: int,
    action: str = "Approved",
    comments: str = "Processed via FlowHCM CLI",
    approval_status_id: int = 0,
    route_type_id: int = 1,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Approve or reject a submitted expense reimbursement claim."""
    if dry_run:
        return True, f"DRY-RUN: Would mark expense request #{request_id} as {action}"
    params = {
        "expenseRequestID": request_id,
        "approvalStatusID": approval_status_id,
        "employeeID": client.auth.employee_id,
        "action": action,
        "employeeName": client.auth.employee_name,
        "comments": comments,
        "expenseRouteTypeId": route_type_id,
    }
    status, resp = client.request(
        "ExpenseApprovals/ApprovedRejectExpense",
        method="POST",
        params=params,
        raw_data=b"",
    )
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", f"Expense request {action.lower()} successfully") if isinstance(resp, dict) else str(resp)
    return success, msg


def process_training_approval(
    client: FlowHCMClient,
    request_id: int,
    action: str = "Approved",
    comments: str = "Processed via FlowHCM CLI",
    approval_status_id: int = 0,
    route_type_id: int = 1,
    forcefully_approved: int = 0,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Approve or reject a submitted training request."""
    if dry_run:
        return True, f"DRY-RUN: Would mark training request #{request_id} as {action}"
    params = {
        "attendanceRequestID": request_id,
        "approvalStatusID": approval_status_id,
        "employeeID": client.auth.employee_id,
        "action": action,
        "employeeName": client.auth.employee_name,
        "comments": comments,
        "attendanceRouteTypeId": route_type_id,
        "forcefullyapproved": forcefully_approved,
    }
    status, resp = client.request(
        "TrainingApproval/ApprovedRejectTraining",
        method="POST",
        params=params,
        raw_data=b"",
    )
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", f"Training request {action.lower()} successfully") if isinstance(resp, dict) else str(resp)
    return success, msg


def process_employee_approval(
    client: FlowHCMClient,
    request_id: int,
    action: str = "Approved",
    comments: str = "Processed via FlowHCM CLI",
    route_type_id: int = 1,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Approve or reject an employee profile or general request."""
    if dry_run:
        return True, f"DRY-RUN: Would mark employee request #{request_id} as {action}"
    params = {
        "multiAppRejRequestID": request_id,
        "employeeID": client.auth.employee_id,
        "action": action,
        "employeeRouteTypeId": route_type_id,
        "comments": comments,
    }
    status, resp = client.request(
        "EmployeeApprovals/ApproveRejectMultipleEmployeeRequests",
        method="POST",
        params=params,
        raw_data=b"",
    )
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", f"Request {action.lower()} successfully") if isinstance(resp, dict) else str(resp)
    return success, msg


def process_payroll_approval(
    client: FlowHCMClient,
    request_id: int,
    action: str = "Approved",
    comments: str = "Processed via FlowHCM CLI",
    route_type_id: int = 3,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Approve or reject a pending payroll request (3=Overtime, 1=AdvanceSalary, 2=Loan)."""
    if dry_run:
        return True, f"DRY-RUN: Would mark payroll request #{request_id} (route={route_type_id}) as {action}"
    params = {
        "multiAppRejRequestID": request_id,
        "employeeID": client.auth.employee_id,
        "action": action,
        "payrollRouteTypeId": route_type_id,
        "comments": comments,
    }
    status, resp = client.request(
        "PayrollApprovals/ApproveRejectMultiplePayrollRequests",
        method="POST",
        params=params,
        raw_data=b"",
    )
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", f"Payroll request {action.lower()} successfully") if isinstance(resp, dict) else str(resp)
    return success, msg


def process_performance_approval(
    client: FlowHCMClient,
    request_id: int,
    action: str = "Approved",
    comments: str = "Processed via FlowHCM CLI",
    route_type_id: int = 1,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Approve or reject a pending performance evaluation request."""
    if dry_run:
        return True, f"DRY-RUN: Would mark performance request #{request_id} as {action}"
    params = {
        "RequestID": request_id,
        "action": action,
        "routeTypeID": route_type_id,
        "comments": comments,
    }
    status, resp = client.request(
        "PerformanceApproval/ApprovedRejectLeave",
        method="POST",
        params=params,
        raw_data=b"",
    )
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", f"Performance request {action.lower()} successfully") if isinstance(resp, dict) else str(resp)
    return success, msg


def process_recruitment_approval(
    client: FlowHCMClient,
    request_id: int,
    action: str = "Approved",
    comments: str = "Processed via FlowHCM CLI",
    route_type_id: int = 1,
    route_type_name: str = "Job Request",
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Approve or reject a pending recruitment request."""
    if dry_run:
        return True, f"DRY-RUN: Would mark recruitment request #{request_id} as {action}"
    approval_status_id = 2 if action.lower().startswith("approv") else 3
    params = {
        "recruitmentRequestID": request_id,
        "approvalStatusID": approval_status_id,
        "routeTypeId": route_type_id,
        "routeTypeName": route_type_name,
        "comments": comments,
    }
    status, resp = client.request(
        "RecruitmentApprovals/ApproveRejectRecruitmentMultiple",
        method="POST",
        params=params,
        raw_data=b"",
    )
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", f"Recruitment request {action.lower()} successfully") if isinstance(resp, dict) else str(resp)
    return success, msg

"""Pending approval query services across ESS dashboard and module FillGrid endpoints."""

from __future__ import annotations

from typing import Dict, List

from flowhcm.core.protocols import FlowHCMTransport
from flowhcm.core.response import extract_table_rows
from flowhcm.models import PendingApprovalItem


def get_pending_approvals(client: FlowHCMTransport) -> Dict[str, List[PendingApprovalItem]]:
    """Retrieve pending approval items across Attendance, Leave, Expense, and Tickets."""
    data = client.get("EssDashboard/GetApprovelsDashBoardData")
    results: Dict[str, List[PendingApprovalItem]] = {
        "attendance": [],
        "leave": [],
        "expense": [],
        "ticket": [],
        "payroll": [],
        "performance": [],
        "recruitment": [],
    }

    if not isinstance(data, dict):
        return results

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


def get_pending_attendance_approvals(
    client: FlowHCMTransport,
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
    rows = extract_table_rows(client.post("TimeSheetApprovals/FillGrid", json_data=query), "attendanceApproval", "timeSheetApprovals")
    return [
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
        for r in rows
    ]


def get_pending_expense_approvals(
    client: FlowHCMTransport,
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
    rows = extract_table_rows(client.post("ExpenseApprovals/FillGrid", json_data=query), "expenseApproval", "expenseRequest")
    return [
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
        for r in rows
    ]


def get_pending_payroll_approvals(
    client: FlowHCMTransport,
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
    rows = extract_table_rows(client.post("PayrollApprovals/FillGrid", json_data=query), "payrollApproval", "payrollApprovals")
    return [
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
        for r in rows
    ]


def get_pending_performance_approvals(
    client: FlowHCMTransport,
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
    rows = extract_table_rows(client.post("PerformanceApproval/FillGrid", json_data=query), "performanceApproval", "performanceApprovals")
    return [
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
        for r in rows
    ]


def get_pending_recruitment_approvals(
    client: FlowHCMTransport,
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
    rows = extract_table_rows(client.post("RecruitmentApprovals/FillGrid", json_data=query), "recruitmentApproval", "recruitmentApprovals")
    return [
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
        for r in rows
    ]

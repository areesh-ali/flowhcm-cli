"""Managerial approval and rejection actions across all FlowHCM domains."""

from __future__ import annotations

from typing import Any, Callable, Dict, Tuple

from flowhcm.core.protocols import FlowHCMTransport
from flowhcm.core.response import execute_action


def process_leave_approval(
    client: FlowHCMTransport,
    request_id: int,
    action: str = "Approved",
    comments: str = "Processed via FlowHCM CLI",
    route_type_id: int = 1,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Approve or reject a submitted leave request (manager action)."""
    ok, msg, _ = execute_action(
        client,
        "leaveApproval/ApprovedRejectLeave",
        params={
            "leaveRequestID": request_id,
            "leaveStatusID": 0,
            "employeeID": client.auth.employee_id,
            "action": action,
            "fkLeaveRouteTypeID": route_type_id,
            "comments": comments,
            "forcefullyApproved": 0,
        },
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would mark leave request #{request_id} as {action}",
        default_msg=f"Leave request {action.lower()} successfully",
    )
    return ok, msg


def process_attendance_approval(
    client: FlowHCMTransport,
    request_id: int,
    action: str = "Approved",
    comments: str = "Processed via FlowHCM CLI",
    approval_status_id: int = 0,
    route_type_id: int = 1,
    forcefully_approved: int = 0,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Approve or reject a submitted attendance/timesheet request."""
    ok, msg, _ = execute_action(
        client,
        "TimeSheetApprovals/ApprovedRejectAttendance",
        params={
            "attendanceRequestID": request_id,
            "approvalStatusID": approval_status_id,
            "employeeID": client.auth.employee_id,
            "action": action,
            "employeeName": client.auth.employee_name,
            "comments": comments,
            "attendanceRouteTypeId": route_type_id,
            "forcefullyapproved": forcefully_approved,
        },
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would mark attendance request #{request_id} as {action}",
        default_msg=f"Attendance request {action.lower()} successfully",
    )
    return ok, msg


def process_expense_approval(
    client: FlowHCMTransport,
    request_id: int,
    action: str = "Approved",
    comments: str = "Processed via FlowHCM CLI",
    approval_status_id: int = 0,
    route_type_id: int = 1,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Approve or reject a submitted expense reimbursement claim."""
    ok, msg, _ = execute_action(
        client,
        "ExpenseApprovals/ApprovedRejectExpense",
        params={
            "expenseRequestID": request_id,
            "approvalStatusID": approval_status_id,
            "employeeID": client.auth.employee_id,
            "action": action,
            "employeeName": client.auth.employee_name,
            "comments": comments,
            "expenseRouteTypeId": route_type_id,
        },
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would mark expense request #{request_id} as {action}",
        default_msg=f"Expense request {action.lower()} successfully",
    )
    return ok, msg


def process_training_approval(
    client: FlowHCMTransport,
    request_id: int,
    action: str = "Approved",
    comments: str = "Processed via FlowHCM CLI",
    approval_status_id: int = 0,
    route_type_id: int = 1,
    forcefully_approved: int = 0,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Approve or reject a submitted training request."""
    ok, msg, _ = execute_action(
        client,
        "TrainingApproval/ApprovedRejectTraining",
        params={
            "attendanceRequestID": request_id,
            "approvalStatusID": approval_status_id,
            "employeeID": client.auth.employee_id,
            "action": action,
            "employeeName": client.auth.employee_name,
            "comments": comments,
            "attendanceRouteTypeId": route_type_id,
            "forcefullyapproved": forcefully_approved,
        },
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would mark training request #{request_id} as {action}",
        default_msg=f"Training request {action.lower()} successfully",
    )
    return ok, msg


def process_employee_approval(
    client: FlowHCMTransport,
    request_id: int,
    action: str = "Approved",
    comments: str = "Processed via FlowHCM CLI",
    route_type_id: int = 1,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Approve or reject an employee profile or general request."""
    ok, msg, _ = execute_action(
        client,
        "EmployeeApprovals/ApproveRejectMultipleEmployeeRequests",
        params={
            "multiAppRejRequestID": request_id,
            "employeeID": client.auth.employee_id,
            "action": action,
            "employeeRouteTypeId": route_type_id,
            "comments": comments,
        },
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would mark employee request #{request_id} as {action}",
        default_msg=f"Request {action.lower()} successfully",
    )
    return ok, msg


def process_payroll_approval(
    client: FlowHCMTransport,
    request_id: int,
    action: str = "Approved",
    comments: str = "Processed via FlowHCM CLI",
    route_type_id: int = 3,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Approve or reject a pending payroll request (3=Overtime, 1=AdvanceSalary, 2=Loan)."""
    ok, msg, _ = execute_action(
        client,
        "PayrollApprovals/ApproveRejectMultiplePayrollRequests",
        params={
            "multiAppRejRequestID": request_id,
            "employeeID": client.auth.employee_id,
            "action": action,
            "payrollRouteTypeId": route_type_id,
            "comments": comments,
        },
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would mark payroll request #{request_id} (route={route_type_id}) as {action}",
        default_msg=f"Payroll request {action.lower()} successfully",
    )
    return ok, msg


def process_performance_approval(
    client: FlowHCMTransport,
    request_id: int,
    action: str = "Approved",
    comments: str = "Processed via FlowHCM CLI",
    route_type_id: int = 1,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Approve or reject a pending performance evaluation request."""
    ok, msg, _ = execute_action(
        client,
        "PerformanceApproval/ApprovedRejectLeave",
        params={
            "RequestID": request_id,
            "action": action,
            "routeTypeID": route_type_id,
            "comments": comments,
        },
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would mark performance request #{request_id} as {action}",
        default_msg=f"Performance request {action.lower()} successfully",
    )
    return ok, msg


def process_recruitment_approval(
    client: FlowHCMTransport,
    request_id: int,
    action: str = "Approved",
    comments: str = "Processed via FlowHCM CLI",
    route_type_id: int = 1,
    route_type_name: str = "Job Request",
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Approve or reject a pending recruitment request."""
    approval_status_id = 2 if action.lower().startswith("approv") else 3
    ok, msg, _ = execute_action(
        client,
        "RecruitmentApprovals/ApproveRejectRecruitmentMultiple",
        params={
            "recruitmentRequestID": request_id,
            "approvalStatusID": approval_status_id,
            "routeTypeId": route_type_id,
            "routeTypeName": route_type_name,
            "comments": comments,
        },
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would mark recruitment request #{request_id} as {action}",
        default_msg=f"Recruitment request {action.lower()} successfully",
    )
    return ok, msg


APPROVAL_DECIDERS: Dict[str, Callable[..., Tuple[bool, str]]] = {
    "leave": process_leave_approval,
    "attendance": process_attendance_approval,
    "expense": process_expense_approval,
    "training": process_training_approval,
    "payroll": process_payroll_approval,
    "performance": process_performance_approval,
    "recruitment": process_recruitment_approval,
    "employee": process_employee_approval,
}


def dispatch_approval(
    client: FlowHCMTransport,
    request_type: str,
    request_id: int,
    action: str = "Approved",
    comments: str = "Processed via FlowHCM CLI",
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Dispatch approval/rejection across any supported FlowHCM request domain."""
    key = request_type.strip().lower()
    handler = APPROVAL_DECIDERS.get(key)
    if not handler:
        raise ValueError(f"Unknown approval request_type '{request_type}'. Supported: {', '.join(sorted(APPROVAL_DECIDERS))}")
    return handler(client, request_id, action=action, comments=comments, dry_run=dry_run)

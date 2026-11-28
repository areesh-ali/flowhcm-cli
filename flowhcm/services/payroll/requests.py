"""Advance Salary, Loan, Loan Adjustment, and shared Payroll approval-route/cancel services."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from flowhcm.core.protocols import FlowHCMTransport
from flowhcm.core.response import execute_action, extract_approval_route, extract_table_rows
from flowhcm.models import DATE_FMT_API, parse_date


def get_advance_salary_dropdowns(client: FlowHCMTransport) -> Dict[str, Any]:
    """Fetch dropdown options for advance salary requests."""
    data = client.get("AdvanceSalary/GetAdvanceSalaryDropDownData")
    return data if isinstance(data, dict) else {}


def get_advance_salary_history(client: FlowHCMTransport, employee_id: Optional[int] = None) -> Dict[str, Any]:
    """Fetch advance salary history for an employee."""
    emp_id = int(employee_id or client.auth.employee_id or 0)
    _, data = client.request("AdvanceSalary/GetAdvanceSalaryHistoryData", method="POST", params={"employeeID": emp_id}, raw_data=b"")
    return data if isinstance(data, dict) else {}


def list_advance_salary_requests(
    client: FlowHCMTransport,
    page: int = 1,
    page_size: int = 30,
    employee_id: Optional[int] = None,
    approval_status_id: int = 0,
    name: str = "",
    from_date: str = "1992-01-01",
    to_date: str = "1992-01-01",
) -> List[Dict[str, Any]]:
    """List submitted advance salary requests via AdvanceSalary/FillGrid."""
    emp_filter = str(client.auth.employee_id) if employee_id is None else str(employee_id)
    query = {
        "advanceSalaryNameFilter": name,
        "startDate": from_date or "1992-01-01",
        "endDate": to_date or "1992-01-01",
        "employeeidFilter": emp_filter,
        "approvalstatusIDFilter": approval_status_id,
        "pageSizeFilter": page_size,
        "pageIndexFilter": page,
        "requestIDFilter": 1,
        "flagMark": 0,
    }
    return extract_table_rows(client.post("AdvanceSalary/FillGrid", json_data=query), "advanceSalary", "advanceSalaryRequest")


def submit_advance_salary_request(
    client: FlowHCMTransport,
    name: str,
    amount: float,
    request_date: Optional[date | str] = None,
    description: str = "",
    pay_abhe: int = 0,
    send_email: bool = True,
    dry_run: bool = False,
) -> Tuple[bool, str, Optional[int]]:
    """Submit an advance salary request via AdvanceSalary/InsertAdvanceSalary."""
    dt = parse_date(request_date) if request_date else date.today()
    payload = {
        "fkEmployeeId": int(client.auth.employee_id),
        "advanceSalaryName": name,
        "amount": float(amount),
        "description": description or name,
        "advanceSalaryDate": dt.strftime(DATE_FMT_API),
        "payAbhe": pay_abhe,
    }
    ok, msg, req_id = execute_action(
        client,
        "AdvanceSalary/InsertAdvanceSalary",
        params={"employeeName": client.auth.employee_name},
        json_data=payload,
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would submit advance salary '{name}' ({amount}) for {payload['advanceSalaryDate']}",
        default_msg="Advance salary request submitted",
        id_keys=("advanceSalaryId", "requestId"),
    )
    if ok and not dry_run and send_email and req_id:
        try:
            client.request("AdvanceSalary/SendEmail", method="POST", params={"RequestedID": req_id, "payrollRouteTypeId": 1}, raw_data=b"")
        except Exception:
            pass
    return ok, msg, req_id


def get_loan_balance(
    client: FlowHCMTransport,
    employee_id: Optional[int] = None,
    loan_type: int = 0,
    request_id: int = 0,
    general_loan_type_id: int = 0,
) -> Dict[str, Any]:
    """Fetch existing loan balance data for an employee."""
    emp_id = int(employee_id or client.auth.employee_id or 0)
    _, data = client.request(
        "LoanRequest/GetLoanBalanceData",
        method="POST",
        params={
            "employeeID": emp_id,
            "loanType": loan_type,
            "requestId": request_id,
            "generalLoanTypeId": general_loan_type_id,
        },
        raw_data=b"",
    )
    return data if isinstance(data, dict) else {}


def list_loan_requests(
    client: FlowHCMTransport,
    page: int = 1,
    page_size: int = 30,
    employee_id: Optional[int] = None,
    approval_status_id: int = 0,
    title: str = "",
    year: int = 0,
    month: int = 0,
    loan_type_id: int = 0,
) -> List[Dict[str, Any]]:
    """List submitted loan requests via LoanRequest/FillGrid."""
    emp_filter = str(client.auth.employee_id) if employee_id is None else str(employee_id)
    query = {
        "title": title,
        "yearIDFilter": year,
        "monthIDFilter": month,
        "employeeidFilter": emp_filter,
        "approvalstatusIDFilter": approval_status_id,
        "fkGeneralLoanTypeID": loan_type_id,
        "flagMark": 0,
        "pageIndex": page,
        "pageSizeFilter": page_size,
    }
    return extract_table_rows(client.post("LoanRequest/FillGrid", json_data=query), "loanRequest")


def submit_loan_request(
    client: FlowHCMTransport,
    title: str,
    amount: float,
    installments: int,
    loan_type_id: int,
    loan_date: Optional[date | str] = None,
    description: str = "",
    send_email: bool = True,
    dry_run: bool = False,
) -> Tuple[bool, str, Optional[int]]:
    """Submit a loan request via LoanRequest/InsertLoanRequest."""
    dt = parse_date(loan_date) if loan_date else date.today()
    payload = {
        "fkEmployeeId": int(client.auth.employee_id),
        "title": title,
        "loanDate": dt.strftime(DATE_FMT_API),
        "loanAmount": float(amount),
        "installmentNo": int(installments),
        "fkGeneralLoanTypeId": int(loan_type_id),
        "description": description or title,
    }
    ok, msg, req_id = execute_action(
        client,
        "LoanRequest/InsertLoanRequest",
        params={"employeeName": client.auth.employee_name},
        json_data=payload,
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would submit loan request '{title}' ({amount} over {installments} installments)",
        default_msg="Loan request submitted",
        id_keys=("loanRequestId", "requestId"),
    )
    if ok and not dry_run and send_email and req_id:
        try:
            client.request("LoanRequest/SendEmail", method="POST", params={"RequestedID": req_id, "payrollRouteTypeId": 2}, raw_data=b"")
        except Exception:
            pass
    return ok, msg, req_id


def get_loan_adjustment_dropdowns(client: FlowHCMTransport) -> Dict[str, Any]:
    """Fetch dropdown options for loan adjustment requests."""
    data = client.get("LoanAdjustment/GetAdjustmentDropDownData")
    return data if isinstance(data, dict) else {}


def list_loan_adjustments(
    client: FlowHCMTransport,
    page: int = 1,
    page_size: int = 30,
    employee_id: Optional[int] = None,
    approval_status_id: int = 0,
    enum_type_id: int = 0,
    loan_type_id: int = 0,
) -> List[Dict[str, Any]]:
    """List submitted loan adjustment / payment exemption requests."""
    emp_filter = str(client.auth.employee_id) if employee_id is None else str(employee_id)
    query = {
        "employeeidFilter": emp_filter,
        "approvalstatusIDFilter": approval_status_id,
        "enumtypeidFilter": enum_type_id,
        "fkGeneralLoanTypeID": loan_type_id,
        "pageIndex": page,
        "pageSizeFilter": page_size,
        "flagMark": 0,
    }
    return extract_table_rows(client.post("LoanAdjustment/FillGrid", json_data=query), "loanAdjustment", "paymentExemption")


def get_payroll_approval_route(
    client: FlowHCMTransport,
    request_id: int,
    payroll_route_type_id: int = 3,
) -> List[Dict[str, Any]]:
    """Retrieve approval routing steps for a payroll request (3=Overtime, 1=AdvanceSalary, 2=Loan)."""
    status, resp = client.request(
        "PayrollApprovals/PayrollApprovalRouteData",
        method="POST",
        params={"requestedId": int(request_id), "payrollRouteTypeId": int(payroll_route_type_id)},
        raw_data=b"",
    )
    return extract_approval_route(status, resp)


def cancel_payroll_request(
    client: FlowHCMTransport,
    request_id: int | str,
    payroll_route_type_id: int = 3,
    route_type_name: str = "Overtime Request",
    comments: str = "Cancelled by user",
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Cancel one or more payroll requests via PayrollApprovals/CancelPayrollRequestMultiple."""
    ok, msg, _ = execute_action(
        client,
        "PayrollApprovals/CancelPayrollRequestMultiple",
        params={
            "requestIds": str(request_id),
            "payrollRouteTypeId": int(payroll_route_type_id),
            "routeTypeName": route_type_name,
            "comments": comments,
        },
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would cancel {route_type_name} #{request_id} (routeTypeId={payroll_route_type_id})",
    )
    return ok, msg

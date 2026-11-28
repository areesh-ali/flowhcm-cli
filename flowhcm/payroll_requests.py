"""Payroll request services for FlowHCM: Overtime, Advance Salary, Loan, and Loan Adjustment."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from flowhcm.client import FlowHCMClient
from flowhcm.models import DATE_FMT_API, parse_date

OVERTIME_TYPE_KEYS = {
    "weekday": "weekdayOvertimeHours",
    "holiday": "holidayOvertimeHours",
    "gazetted": "gazzettedHolidayOvertimeHours",
    "gazzetted": "gazzettedHolidayOvertimeHours",
    "special": "specialHolidayOvertimeHours",
}


def _extract_info_message(resp: Any, default_msg: str) -> Tuple[str, Optional[int]]:
    if not isinstance(resp, dict):
        return str(resp), None
    infos = resp.get("informations") or []
    info0 = infos[0] if infos and isinstance(infos[0], dict) else {}
    msg = info0.get("message") or resp.get("message") or default_msg
    rid = (
        info0.get("overtimeRequestId")
        or info0.get("overtimeRequestID")
        or info0.get("advanceSalaryId")
        or info0.get("loanRequestId")
        or info0.get("requestId")
    )
    return str(msg), int(rid) if rid is not None else None


# ---------------------------------------------------------------------------
# Overtime Requests
# ---------------------------------------------------------------------------

def get_overtime_hours_data(
    client: FlowHCMClient,
    ot_date: date | str,
    employee_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Fetch calculated OT hours and day classification (weekday/holiday/gazetted/special) for a date."""
    dt = parse_date(ot_date)
    emp_id = int(employee_id or client.auth.employee_id or 0)
    _, resp = client.request(
        "overtimeRequest/GetEmployeeOTHoursData",
        method="POST",
        params={"employeeID": emp_id, "otDate": dt.strftime(DATE_FMT_API)},
        raw_data=b"",
    )
    if not isinstance(resp, dict):
        return {}
    rows = resp.get("otHours") or []
    first = rows[0] if rows and isinstance(rows[0], dict) else {}
    ot_type = "weekday"
    if str(first.get("isGazzeted")) == "1":
        ot_type = "gazetted"
    elif str(first.get("isSpecial")) == "1":
        ot_type = "special"
    elif str(first.get("isHoliday")) == "1":
        ot_type = "holiday"
    return {
        "date": dt.strftime("%Y-%m-%d"),
        "ot_date": dt.strftime(DATE_FMT_API),
        "employee_id": emp_id,
        "detected_type": ot_type,
        "ot_hours": float(first.get("oTHours") or 0.0),
        "is_weekday": str(first.get("isWeekDay") or "0") == "1",
        "is_holiday": str(first.get("isHoliday") or "0") == "1",
        "is_gazetted": str(first.get("isGazzeted") or "0") == "1",
        "is_special": str(first.get("isSpecial") or "0") == "1",
        "raw": resp,
    }


def list_overtime_requests(
    client: FlowHCMClient,
    page: int = 1,
    page_size: int = 50,
    employee_id: Optional[int] = None,
    approval_status_id: int = 0,
    title: str = "",
    year: int = 0,
    month: int = 0,
    from_date: str = "",
    to_date: str = "",
) -> List[Dict[str, Any]]:
    """List submitted overtime requests via overtimeRequest/FillGrid."""
    emp_filter = str(client.auth.employee_id) if employee_id is None else str(employee_id)
    query = {
        "requestIDFilter": 1,
        "titleFilter": title,
        "yearIDFilter": year,
        "monthIDFilter": month,
        "pageSizeFilter": page_size,
        "pageIndexFilter": page,
        "employeeidFilter": emp_filter,
        "approvalstatusIDFilter": approval_status_id,
        "flagMark": 0,
        "priorOvertimeCheck": 2,
        "datefilter": from_date,
        "Enddatefilter": to_date,
    }
    data = client.post("overtimeRequest/FillGrid", json_data=query)
    if isinstance(data, dict):
        rows = data.get("overtimeRequest") or []
        return [r for r in rows if isinstance(r, dict)]
    return []


def submit_overtime_request(
    client: FlowHCMClient,
    ot_date: date | str,
    title: str,
    description: str = "",
    overtime_type: Optional[str] = None,
    hours: Optional[float] = None,
    is_prior: bool = False,
    send_email: bool = True,
    dry_run: bool = False,
) -> Tuple[bool, str, Optional[int], Dict[str, Any]]:
    """Submit an overtime request; auto-detects overtime type and hours when omitted."""
    dt = parse_date(ot_date)
    ot_date_api = dt.strftime(DATE_FMT_API)

    ot_info: Dict[str, Any] = {}
    if overtime_type is None or hours is None:
        ot_info = get_overtime_hours_data(client, dt)

    resolved_type = (overtime_type or ot_info.get("detected_type") or "weekday").strip().lower()
    if resolved_type not in OVERTIME_TYPE_KEYS:
        raise ValueError(f"Unknown overtime_type '{resolved_type}'. Expected: weekday, holiday, gazetted, special.")

    resolved_hours = float(hours if hours is not None else ot_info.get("ot_hours", 0.0))
    calculated_hours = float(ot_info.get("ot_hours", resolved_hours) if ot_info else resolved_hours)
    if resolved_hours <= 0:
        raise ValueError(f"Overtime hours must be > 0 (got {resolved_hours} for {ot_date_api}).")

    payload: Dict[str, Any] = {
        "fkEmployeeId": int(client.auth.employee_id),
        "title": title,
        "weekdayOvertimeHours": 0,
        "holidayOvertimeHours": 0,
        "gazzettedHolidayOvertimeHours": 0,
        "specialHolidayOvertimeHours": 0,
        "description": description or title,
        "overtimeRequestDate": ot_date_api,
        "isPriorOverTime": 1 if is_prior else 0,
        "calculatedOTHours": calculated_hours,
    }
    payload[OVERTIME_TYPE_KEYS[resolved_type]] = resolved_hours

    if dry_run:
        return True, f"DRY-RUN: Would submit {resolved_type} overtime ({resolved_hours}h) for {ot_date_api}", None, payload

    status, resp = client.request(
        "overtimeRequest/InsertovertimeRequest",
        method="POST",
        params={"employeeName": client.auth.employee_name},
        json_data=payload,
    )
    ok = status == 200 and isinstance(resp, dict) and resp.get("code") == 200
    msg, ot_id = _extract_info_message(resp, "Overtime request completed")

    if ok and send_email and ot_id:
        try:
            client.request(
                "overtimeRequest/SendEmail",
                method="POST",
                params={"RequestedID": ot_id, "payrollRouteTypeId": 3},
                raw_data=b"",
            )
        except Exception:
            pass

    return ok, msg, ot_id, payload


# ---------------------------------------------------------------------------
# Advance Salary Requests
# ---------------------------------------------------------------------------

def get_advance_salary_dropdowns(client: FlowHCMClient) -> Dict[str, Any]:
    """Fetch dropdown options for advance salary requests."""
    data = client.get("AdvanceSalary/GetAdvanceSalaryDropDownData")
    return data if isinstance(data, dict) else {}


def get_advance_salary_history(client: FlowHCMClient, employee_id: Optional[int] = None) -> Dict[str, Any]:
    """Fetch advance salary history for an employee."""
    emp_id = int(employee_id or client.auth.employee_id or 0)
    _, data = client.request(
        "AdvanceSalary/GetAdvanceSalaryHistoryData",
        method="POST",
        params={"employeeID": emp_id},
        raw_data=b"",
    )
    return data if isinstance(data, dict) else {}


def list_advance_salary_requests(
    client: FlowHCMClient,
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
    data = client.post("AdvanceSalary/FillGrid", json_data=query)
    if isinstance(data, dict):
        rows = data.get("advanceSalary") or data.get("advanceSalaryRequest") or []
        return [r for r in rows if isinstance(r, dict)]
    return []


def submit_advance_salary_request(
    client: FlowHCMClient,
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
    if dry_run:
        return True, f"DRY-RUN: Would submit advance salary '{name}' ({amount}) for {payload['advanceSalaryDate']}", None

    status, resp = client.request(
        "AdvanceSalary/InsertAdvanceSalary",
        method="POST",
        params={"employeeName": client.auth.employee_name},
        json_data=payload,
    )
    ok = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg, req_id = _extract_info_message(resp, "Advance salary request submitted")
    if ok and send_email and req_id:
        try:
            client.request(
                "AdvanceSalary/SendEmail",
                method="POST",
                params={"RequestedID": req_id, "payrollRouteTypeId": 1},
                raw_data=b"",
            )
        except Exception:
            pass
    return ok, msg, req_id


# ---------------------------------------------------------------------------
# Loan & Loan Adjustment Requests
# ---------------------------------------------------------------------------

def get_loan_dropdowns(client: FlowHCMClient) -> Dict[str, Any]:
    """Fetch dropdown options for loan requests."""
    data = client.get("LoanRequest/GetLoanDropDownData")
    return data if isinstance(data, dict) else {}


def get_loan_balance(
    client: FlowHCMClient,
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
    client: FlowHCMClient,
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
    data = client.post("LoanRequest/FillGrid", json_data=query)
    if isinstance(data, dict):
        rows = data.get("loanRequest") or []
        return [r for r in rows if isinstance(r, dict)]
    return []


def submit_loan_request(
    client: FlowHCMClient,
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
    if dry_run:
        return True, f"DRY-RUN: Would submit loan request '{title}' ({amount} over {installments} installments)", None

    status, resp = client.request(
        "LoanRequest/InsertLoanRequest",
        method="POST",
        params={"employeeName": client.auth.employee_name},
        json_data=payload,
    )
    ok = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg, req_id = _extract_info_message(resp, "Loan request submitted")
    if ok and send_email and req_id:
        try:
            client.request(
                "LoanRequest/SendEmail",
                method="POST",
                params={"RequestedID": req_id, "payrollRouteTypeId": 2},
                raw_data=b"",
            )
        except Exception:
            pass
    return ok, msg, req_id


def get_loan_adjustment_dropdowns(client: FlowHCMClient) -> Dict[str, Any]:
    """Fetch dropdown options for loan adjustment requests."""
    data = client.get("LoanAdjustment/GetAdjustmentDropDownData")
    return data if isinstance(data, dict) else {}


def list_loan_adjustments(
    client: FlowHCMClient,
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
    data = client.post("LoanAdjustment/FillGrid", json_data=query)
    if isinstance(data, dict):
        rows = data.get("loanAdjustment") or data.get("paymentExemption") or []
        return [r for r in rows if isinstance(r, dict)]
    return []


# ---------------------------------------------------------------------------
# Shared Payroll Request Route & Cancellation
# ---------------------------------------------------------------------------

def get_payroll_approval_route(
    client: FlowHCMClient,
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
    if status == 200 and isinstance(resp, dict):
        return resp.get("leaveApprovalRoute") or resp.get("payrollApprovalRoute") or []
    return []


def cancel_payroll_request(
    client: FlowHCMClient,
    request_id: int | str,
    payroll_route_type_id: int = 3,
    route_type_name: str = "Overtime Request",
    comments: str = "Cancelled by user",
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Cancel one or more payroll requests via PayrollApprovals/CancelPayrollRequestMultiple."""
    if dry_run:
        return True, f"DRY-RUN: Would cancel {route_type_name} #{request_id} (routeTypeId={payroll_route_type_id})"
    status, resp = client.request(
        "PayrollApprovals/CancelPayrollRequestMultiple",
        method="POST",
        params={
            "requestIds": str(request_id),
            "payrollRouteTypeId": int(payroll_route_type_id),
            "routeTypeName": route_type_name,
            "comments": comments,
        },
        raw_data=b"",
    )
    ok = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", str(resp)) if isinstance(resp, dict) else str(resp)
    return ok, msg

"""Expense claims management service for FlowHCM."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from flowhcm.client import FlowHCMClient
from flowhcm.models import ApprovalRouteStep, ExpenseRecord


def _emp_id_int(client: FlowHCMClient) -> int:
    raw = client.auth.employee_id
    if isinstance(raw, int):
        return raw
    s = str(raw or "").strip()
    return int(s) if s.isdigit() else 0


def list_expenses(
    client: FlowHCMClient,
    page: int = 1,
    page_size: int = 20,
    approval_status: int = 0,
    year: int = 0,
    month: int = 0,
    category_id: int = 0,
    type_id: int = 0,
) -> List[ExpenseRecord]:
    """Retrieve submitted expense reimbursement claims."""
    params = {
        "pageSizeFilter": page_size,
        "pageIndexFilter": page,
        "requestIDFilter": 0,
        "yearIDFilter": year,
        "monthIDFilter": month,
        "employeeidFilter": _emp_id_int(client),
        "approvalstatusIDFilter": approval_status,
        "flagMark": 0,
        "expenseTypeId": type_id,
        "categoryId": category_id,
        "isPaid": 0,
        "isAdvance": 0,
    }
    data = client.post("Expense/FillGrid", json_data=params)
    records: List[ExpenseRecord] = []
    if isinstance(data, dict):
        items = data.get("expenseRequest", [])
        for row in items:
            records.append(
                ExpenseRecord(
                    master_id=row.get("pkExpenseRequestMasterID", 0),
                    expense_date=row.get("requestedDate") or row.get("createdOn") or "--",
                    category_name=row.get("categoryName") or row.get("expenseCategory") or "--",
                    amount=float(row.get("amount") or row.get("totalAmount") or 0.0),
                    status=row.get("approvalStatus") or row.get("status") or "Pending",
                    description=row.get("description") or "",
                    is_paid=bool(row.get("isPaid", 0)),
                    currency=row.get("currencyCode") or row.get("currencyName") or "",
                    raw_data=row,
                )
            )
    return records


def get_expense_dropdowns(client: FlowHCMClient) -> Dict[str, Any]:
    """Retrieve expense categories, reimbursement types, and calendar filters."""
    data = client.get("Expense/GetExpenseDropDownData", params={"formId": 224})
    return data if isinstance(data, dict) else {}


def get_expense_types_by_category(
    client: FlowHCMClient,
    category_id: int,
    year: Optional[int] = None,
) -> Dict[str, Any]:
    """Fetch expense types and category balances for a given expense category."""
    yr = year or date.today().year
    params = {
        "employeeId": _emp_id_int(client),
        "expenseCategoryId": category_id,
        "year": yr,
    }
    data = client.get("Expense/GetExpenseTypeCategoryWise", params=params)
    return data if isinstance(data, dict) else {}


def get_expense_detail(client: FlowHCMClient, expense_id: int) -> Dict[str, Any]:
    """Fetch line items and custom fields for an expense request."""
    data = client.post("Expense/ExpenseDetailData", params={"expenseID": expense_id}, raw_data=b"")
    return data if isinstance(data, dict) else {}


def get_expense_currencies(client: FlowHCMClient, payroll_setup_id: int = 0) -> List[Dict[str, Any]]:
    """Fetch configured payroll/expense currencies."""
    params = {"employeeID": _emp_id_int(client), "fkPayrollSetupId": payroll_setup_id}
    data = client.get("employee/GetCurrencyDropDownData", params=params)
    if isinstance(data, dict):
        return data.get("payrollcurrency", []) or []
    return []


def submit_expense(
    client: FlowHCMClient,
    expense_date: date,
    category_id: int,
    type_id: int,
    amount: float,
    description: str,
    is_advance: int = 0,
    attachment_path: Optional[str | Path] = None,
    dry_run: bool = False,
) -> Tuple[bool, str, Optional[int]]:
    """Submit an expense reimbursement claim."""
    d_str = expense_date.strftime("%d/%b/%Y")
    file_data, ext, file_name = ("", "", "")
    if attachment_path:
        file_data, ext, file_name = FlowHCMClient.encode_attachment(attachment_path)

    expense_model = {
        "isIncludeInPayslip": 0,
        "fkEmployeeId": _emp_id_int(client),
        "description": description,
        "fkExpenseCategoryId": category_id,
        "enumMonth": expense_date.month,
        "enumYear": expense_date.year,
        "isRequestAgainstAdv": is_advance,
    }

    detail_item: Dict[str, Any] = {
        "expenseDetailDate": d_str,
        "description": description,
        "amount": amount,
        "fkExpenseTypeId": type_id,
        "fileName": file_name,
    }
    if file_data:
        detail_item["fileData"] = file_data
        detail_item["extension"] = ext

    payload = {
        "ExpenseModel": expense_model,
        "ExpenseDetailModel": [detail_item],
        "customeFieldModel": [],
        "employeeName": client.auth.employee_name,
        "isAdvanceAdjustment": is_advance,
    }

    if dry_run:
        return True, f"DRY-RUN: Would submit expense {amount:.2f} (cat={category_id}, type={type_id}) on {d_str}", None

    status, resp = client.request("Expense/InsertExpense", method="POST", json_data=payload)
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = ""
    req_id = None
    if isinstance(resp, dict):
        msg = resp.get("message", "Expense submitted successfully")
        infos = resp.get("informations", [])
        if infos and isinstance(infos, list) and isinstance(infos[0], dict):
            req_id = infos[0].get("pkExpenseRequestMasterID")
    else:
        msg = str(resp)

    return success, msg, req_id


def cancel_expense(
    client: FlowHCMClient,
    request_ids: List[int],
    comments: str = "Cancelled by employee",
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Cancel submitted expense claims."""
    id_str = ",".join(str(i) for i in request_ids)
    if dry_run:
        return True, f"DRY-RUN: Would cancel expense request(s) {id_str}"
    params = {
        "requestIds": id_str,
        "expenseRouteTypeId": 1,
        "routeTypeName": "Expense",
        "comments": comments,
    }
    status, resp = client.request("Expense/CancelExpenseRequestMultiple", method="POST", params=params, raw_data=b"")
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", "Expense cancelled") if isinstance(resp, dict) else str(resp)
    return success, msg


def get_expense_approval_route(client: FlowHCMClient, request_id: int) -> List[ApprovalRouteStep]:
    """Retrieve the approval workflow hierarchy for an expense claim."""
    params = {"requestedId": request_id, "expenseRouteTypeId": 1}
    status, resp = client.request("Expense/ExpenseApprovalRouteData", method="POST", params=params, raw_data=b"")
    steps: List[ApprovalRouteStep] = []
    if status == 200 and isinstance(resp, dict):
        route = resp.get("expenseApprovalRoute", [])
        for r in route:
            steps.append(
                ApprovalRouteStep(
                    employee_name=r.get("employeeName", "") or r.get("approverName", ""),
                    status_name=r.get("statusName", "") or r.get("approvalStatus", "") or "Pending",
                    action=r.get("action", "") or "--",
                    comments=r.get("comments", "") or "--",
                    requested_for=r.get("requestedFor", "") or "",
                    requested_by=r.get("requestedBy", "") or "",
                    raw_data=r,
                )
            )
    return steps


def download_expense_attachment(
    client: FlowHCMClient,
    file_name: str,
    expense_master_id: int,
    created_on: str = "",
    out_path: Optional[str | Path] = None,
    is_detail_file: bool = False,
) -> Tuple[bytes, Optional[Path]]:
    """Download an expense receipt or attachment file."""
    endpoint = "Expense/DownloadExpenseDetailFile" if is_detail_file else "Expense/DownloadAttachment"
    params = (
        {"fileName": file_name, "expenseMasterId": expense_master_id, "createdOn": created_on}
        if is_detail_file
        else {"fileName": file_name, "pkExpenseRequestMasterID": expense_master_id, "createdOn": created_on}
    )
    data, written, _ = client.download_file(endpoint, method="GET", params=params, out_path=out_path)
    return data, written

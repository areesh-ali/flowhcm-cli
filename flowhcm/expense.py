"""Expense claims management service for FlowHCM."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from flowhcm.client import FlowHCMClient
from flowhcm.models import ApprovalRouteStep, ExpenseRecord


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
        "employeeidFilter": int(client.auth.employee_id) if client.auth.employee_id.isdigit() else 0,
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
                    raw_data=row,
                )
            )
    return records


def get_expense_dropdowns(client: FlowHCMClient) -> Dict[str, Any]:
    """Retrieve expense categories, reimbursement types, and calendar filters."""
    data = client.get("Expense/GetExpenseDropDownData", params={"formId": 224})
    return data if isinstance(data, dict) else {}


def submit_expense(
    client: FlowHCMClient,
    expense_date: date,
    category_id: int,
    type_id: int,
    amount: float,
    description: str,
    is_advance: int = 0,
) -> Tuple[bool, str, Optional[int]]:
    """Submit an expense reimbursement claim."""
    d_str = expense_date.strftime("%d/%b/%Y")

    expense_model = {
        "isIncludeInPayslip": 0,
        "fkEmployeeId": int(client.auth.employee_id) if client.auth.employee_id.isdigit() else 0,
        "description": description,
        "fkExpenseCategoryId": category_id,
        "enumMonth": expense_date.month,
        "enumYear": expense_date.year,
        "isRequestAgainstAdv": is_advance,
    }

    expense_detail = [
        {
            "expenseDetailDate": d_str,
            "description": description,
            "amount": amount,
            "fkExpenseTypeId": type_id,
            "fileName": "",
        }
    ]

    payload = {
        "ExpenseModel": expense_model,
        "ExpenseDetailModel": expense_detail,
        "customeFieldModel": [],
        "employeeName": client.auth.employee_name,
        "isAdvanceAdjustment": is_advance,
    }

    status, resp = client.request("Expense/InsertExpense", method="POST", json_data=payload)
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = ""
    req_id = None
    if isinstance(resp, dict):
        msg = resp.get("message", "Expense submitted successfully")
        infos = resp.get("informations", [])
        if infos and isinstance(infos, list):
            req_id = infos[0].get("pkExpenseRequestMasterID")
    else:
        msg = str(resp)

    return success, msg, req_id


def cancel_expense(
    client: FlowHCMClient,
    request_ids: List[int],
    comments: str = "Cancelled by employee",
) -> Tuple[bool, str]:
    """Cancel submitted expense claims."""
    id_str = ",".join(str(i) for i in request_ids)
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

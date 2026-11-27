"""Employee Self-Service Profile extensions: Assets, Dependents, Documents, Roster, and Password."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from flowhcm.client import FlowHCMClient
from flowhcm.models import EmployeeAssetRecord, EmployeeDependentRecord, EmployeeDocumentRecord


def _emp_id_int(client: FlowHCMClient) -> int:
    raw = client.auth.employee_id
    if isinstance(raw, int):
        return raw
    s = str(raw or "").strip()
    return int(s) if s.isdigit() else 0


def get_employee_assets(client: FlowHCMClient, page: int = 1, page_size: int = 50) -> List[EmployeeAssetRecord]:
    """Fetch company assets assigned to the current employee."""
    emp_id = _emp_id_int(client)
    endpoint = f"Employee/GetEmployeeAssets?employeeID={emp_id}&pageIndex={page}&pageSize={page_size}"
    data = client.get(endpoint)
    records: List[EmployeeAssetRecord] = []
    if isinstance(data, dict):
        items = data.get("employeeAssets") or data.get("employeeAssetData") or data.get("assets") or []
        for row in items:
            if not isinstance(row, dict):
                continue
            records.append(
                EmployeeAssetRecord(
                    asset_id=int(row.get("pkEmployeeAssetID") or row.get("assetId") or 0),
                    asset_name=row.get("assetName") or row.get("title") or "--",
                    category=row.get("assetCategoryName") or row.get("categoryName") or "--",
                    serial_no=row.get("serialNumber") or row.get("assetCode") or "--",
                    assigned_date=row.get("assignDate") or row.get("issueDate") or "--",
                    status=row.get("status") or "Assigned",
                    raw_data=row,
                )
            )
    return records


def get_employee_dependents(client: FlowHCMClient, page: int = 1, page_size: int = 50) -> List[EmployeeDependentRecord]:
    """Fetch registered dependents for the current employee."""
    emp_id = _emp_id_int(client)
    endpoint = f"Employee/GetEmployeeDependents?employeeID={emp_id}&pageIndex={page}&pageSize={page_size}"
    data = client.get(endpoint)
    records: List[EmployeeDependentRecord] = []
    if isinstance(data, dict):
        items = data.get("employeeDependents") or data.get("employeeDependent") or data.get("dependents") or []
        for row in items:
            if not isinstance(row, dict):
                continue
            records.append(
                EmployeeDependentRecord(
                    dependent_id=int(row.get("pkEmployeeDependentID") or row.get("dependentId") or 0),
                    name=row.get("dependentName") or row.get("name") or "--",
                    relationship=row.get("relationName") or row.get("relationship") or "--",
                    birth_date=row.get("birthDate") or row.get("dob") or "--",
                    cnic=row.get("cnicNo") or row.get("cnic") or "--",
                    raw_data=row,
                )
            )
    return records


def get_employee_documents(client: FlowHCMClient) -> List[EmployeeDocumentRecord]:
    """Fetch uploaded employee documents and HR letters."""
    data = client.get("Employee/FillEmployeeDocumentGrid", params={"employeeID": _emp_id_int(client)})
    records: List[EmployeeDocumentRecord] = []
    if isinstance(data, dict):
        items = data.get("employees") or []
        for row in items:
            if not isinstance(row, dict):
                continue
            records.append(
                EmployeeDocumentRecord(
                    document_id=int(row.get("pkEmployeeDocumentID") or row.get("fkEmployeeLetterId") or row.get("documentId") or 0),
                    title=row.get("documentTitle") or row.get("title") or row.get("fileName") or "--",
                    file_name=row.get("fileName") or row.get("documentName") or "--",
                    document_type=row.get("documentTypeName") or row.get("documentType") or "--",
                    created_on=row.get("createdOn") or "--",
                    raw_data=row,
                )
            )
    return records


def download_employee_document(
    client: FlowHCMClient,
    file_name: str,
    created_on: str = "",
    fk_letter_id: int = 0,
    is_hr_letter: bool = False,
    out_path: Optional[str | Path] = None,
) -> Tuple[bytes, Optional[Path]]:
    """Download an employee document or HR letter."""
    dest = Path(out_path) if out_path else Path.cwd() / file_name
    if dest.is_dir():
        dest = dest / file_name
    params = {
        "fileName": file_name,
        "employeeId": _emp_id_int(client),
        "isFromHrLetter": str(is_hr_letter).lower(),
        "fkEmployeeLetterId": fk_letter_id,
        "createdOn": created_on,
    }
    data, written, _ = client.download_file(
        "Employee/DownloadEmployeeDocument",
        method="GET",
        params=params,
        out_path=dest,
    )
    return data, written


def get_employee_schedule(
    client: FlowHCMClient,
    month: Optional[int] = None,
    year: Optional[int] = None,
    roster_id: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch upcoming shift roster schedule for the employee."""
    today = date.today()
    params = {
        "enumMonth": month or today.month,
        "enumYear": year or today.year,
        "rosterId": roster_id,
        "isFromEmployee": "true",
        "employeeId": _emp_id_int(client),
    }
    data = client.get("Employee/GetEmployeeSuccessiveSchedule", params=params)
    if isinstance(data, dict):
        return data.get("employeeSchedule", []) or []
    return []


def change_password(
    client: FlowHCMClient,
    current_password: str,
    new_password: str,
    email: str,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Update account password via Employee/UpdateUserPasswordFromChangePasswod."""
    if dry_run:
        return True, f"DRY-RUN: Would update password for {email}"
    payload = {
        "password": new_password,
        "currentPassword": current_password,
        "newPassword": new_password,
        "email": email,
    }
    status, resp = client.request("Employee/UpdateUserPasswordFromChangePasswod", method="POST", json_data=payload)
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", "Password updated") if isinstance(resp, dict) else str(resp)
    return success, msg

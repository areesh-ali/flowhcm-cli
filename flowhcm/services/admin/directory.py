"""Employee directory, account unblock, and department queries for FlowHCM Admin."""

from __future__ import annotations

from typing import Any, Dict, List, Tuple

from flowhcm.core.protocols import FlowHCMTransport
from flowhcm.core.response import execute_action, extract_table_rows


def list_employees(
    client: FlowHCMTransport,
    page: int = 1,
    page_size: int = 30,
    name: str = "",
    code: str = "",
    department_id: int = 0,
    station_id: int = 0,
    status_id: int = 0,
) -> List[Dict[str, Any]]:
    """List employees in the directory via Employee/FillGrid."""
    query = {
        "pageIndexFilter": page,
        "pageSizeFilter": page_size,
        "cnic": "",
        "clientIDFilter": 0,
        "roleTemplate": 0,
        "documentExistFilter": 0,
        "employeeNameFilter": name,
        "userNameFilter": "",
        "employeeReportsToFilter": "",
        "departmentIDFilter": department_id,
        "subDepartmentIDFilter": 0,
        "designationIDFilter": 0,
        "employeeStatusFilter": 0,
        "statusIDFilter": status_id,
        "employeeGroupIDFilter": 0,
        "empCode": code,
        "stationID": station_id,
        "flagMark": 0,
        "isBlacklist": 0,
        "vendorIDFilter": 0,
    }
    return extract_table_rows(client.post("Employee/FillGrid", json_data=query), "employee", "employees")


def get_employee_detail(
    client: FlowHCMTransport,
    employee_id: int,
    for_rehire: bool = False,
) -> Dict[str, Any]:
    """Fetch detailed employee record via Employee/GetEmployeeData."""
    data = client.get(
        "Employee/GetEmployeeData",
        params={"employeeID": int(employee_id), "forRehire": str(for_rehire).lower()},
    )
    return data if isinstance(data, dict) else {"raw": data}


def unblock_user(
    client: FlowHCMTransport,
    employee_id: int,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Unblock a locked-out employee account via Employee/unblockUser."""
    ok, msg, _ = execute_action(
        client,
        "Employee/unblockUser",
        params={"EmployeeId": int(employee_id)},
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would unblock employee user #{employee_id}",
        default_msg="User unblocked",
    )
    return ok, msg


def list_departments(
    client: FlowHCMTransport,
    name: str = "",
    head_id: int = 0,
    status_id: int = 0,
    page: int = 1,
    page_size: int = 50,
) -> List[Dict[str, Any]]:
    """List company departments via Department/FillGrid."""
    params = {
        "departmentName": name,
        "departmentheadid": head_id,
        "statusID": status_id,
        "flagMark": 0,
        "pageIndex": page,
        "pageSize": page_size,
    }
    return extract_table_rows(client.get("Department/FillGrid", params=params), "department", "departments")

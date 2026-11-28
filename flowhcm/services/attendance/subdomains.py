"""Exemption, Shift Change, and Remote Work request services."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from flowhcm.core.protocols import FlowHCMTransport
from flowhcm.core.response import execute_action, extract_approval_route, extract_table_rows
from flowhcm.models import DATE_FMT_API, parse_date


def get_exemption_dropdowns(client: FlowHCMTransport) -> Dict[str, Any]:
    """Fetch dropdown options for attendance exemption requests."""
    data = client.get("ExemptionRequest/GetExemptionRequestDropDownData")
    return data if isinstance(data, dict) else {}


def list_exemption_requests(
    client: FlowHCMTransport,
    page: int = 1,
    page_size: int = 30,
    exemption_date: str = "",
    approval_status_id: int = 0,
) -> List[Dict[str, Any]]:
    """List submitted attendance exemption requests via ExemptionRequest/FillGrid."""
    query = {
        "pageIndex": page,
        "pageSize": page_size,
        "fkEmployeeIds": str(client.auth.employee_id),
        "flageTypeId": 0,
        "requestId": 1,
        "employeeName": "",
        "employeeCode": "",
        "exemptionDate": exemption_date,
        "approvalStatusId": approval_status_id,
        "exemptionreasontypeid": 0,
        "flagmark": 0,
    }
    return extract_table_rows(client.post("ExemptionRequest/FillGrid", json_data=query), "exemptionRequest")


def submit_exemption_request(
    client: FlowHCMTransport,
    exemption_date: date | str,
    reason: str,
    flag_id: int = 0,
    reason_type_id: int = 0,
    dry_run: bool = False,
) -> Tuple[bool, str, Optional[int]]:
    """Submit an attendance exemption request via ExemptionRequest/InsertExemption."""
    dt = parse_date(exemption_date)
    payload = {
        "fkAttendanceFlagId": int(flag_id),
        "exemptionDate": dt.strftime(DATE_FMT_API),
        "fkEmployeeId": int(client.auth.employee_id),
        "reason": reason,
        "fkExemptionReasonTypeId": int(reason_type_id),
    }
    return execute_action(
        client,
        "ExemptionRequest/InsertExemption",
        params={"employeeName": client.auth.employee_name},
        json_data=payload,
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would submit exemption request for {payload['exemptionDate']}",
        default_msg="Exemption request submitted",
        id_keys=("exemptionRequestID", "pkExemptionRequestID"),
    )


def cancel_exemption_request(
    client: FlowHCMTransport,
    request_id: int,
    comments: str = "Cancelled by user",
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Cancel an exemption request via ExemptionRequest/CancelExemeptRequest."""
    ok, msg, _ = execute_action(
        client,
        "ExemptionRequest/CancelExemeptRequest",
        params={
            "pkExemptionRequestID": int(request_id),
            "fkEmployeeId": int(client.auth.employee_id),
            "employeeName": client.auth.employee_name,
            "comments": comments,
            "routeTypeName": "Exemption",
        },
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would cancel exemption request #{request_id}",
    )
    return ok, msg


def get_exemption_approval_route(client: FlowHCMTransport, request_id: int) -> List[Dict[str, Any]]:
    """Retrieve approval route for an exemption request."""
    status, resp = client.request(
        "ExemptionRequest/ExemptionRequestRouteData",
        method="POST",
        params={"exemptionRequestID": int(request_id)},
        raw_data=b"",
    )
    return extract_approval_route(status, resp)


def list_shift_requests(
    client: FlowHCMTransport,
    page: int = 1,
    page_size: int = 30,
    request_date: str = "",
    approval_status_id: int = 0,
) -> List[Dict[str, Any]]:
    """List submitted shift change requests via ShiftRequest/FillGrid."""
    query = {
        "pageIndex": page,
        "pageSize": page_size,
        "fkEmployeeIds": str(client.auth.employee_id),
        "empCode": "",
        "approvalStatusId": approval_status_id,
        "reqfilterDate": request_date,
        "employeeName": "",
        "requestId": 1,
        "flagmark": 0,
    }
    return extract_table_rows(client.post("ShiftRequest/FillGrid", json_data=query), "shiftRequest")


def get_current_shift(client: FlowHCMTransport, employee_id: Optional[int] = None) -> Dict[str, Any]:
    """Fetch current shift assignment via ShiftRequest/GetEmployeeCurrentShift."""
    emp_id = int(employee_id or client.auth.employee_id or 0)
    data = client.get("ShiftRequest/GetEmployeeCurrentShift", params={"employeeID": emp_id})
    return data if isinstance(data, dict) else {"raw": data}


def cancel_shift_request(
    client: FlowHCMTransport,
    request_id: int,
    comments: str = "Cancelled by user",
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Cancel a shift change request via ShiftRequest/CancelShiftRequest."""
    ok, msg, _ = execute_action(
        client,
        "ShiftRequest/CancelShiftRequest",
        params={
            "pkemployeeShiftRequestID": int(request_id),
            "employeeID": int(client.auth.employee_id),
            "employeeName": client.auth.employee_name,
            "comments": comments,
            "routeTypeName": "Shift Request",
            "attendanceRouteTypeId": 5,
        },
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would cancel shift request #{request_id}",
    )
    return ok, msg


def get_shift_approval_route(client: FlowHCMTransport, request_id: int) -> List[Dict[str, Any]]:
    """Retrieve approval route for a shift request."""
    data = client.get("ShiftRequest/ShiftApprovalRouteData", params={"pkEmpShiftRequestID": int(request_id)})
    return extract_approval_route(200, data)


def list_remote_work_requests(
    client: FlowHCMTransport,
    page: int = 1,
    page_size: int = 30,
    attendance_date: str = "",
    approval_status_id: int = 0,
) -> List[Dict[str, Any]]:
    """List submitted remote work requests via RemoteWorkRequest/FillGrid."""
    query = {
        "pageIndex": page,
        "pageSize": page_size,
        "fkEmployeeId": str(client.auth.employee_id),
        "empCode": "",
        "approvalStatusId": approval_status_id,
        "attendanceDate": attendance_date,
        "employeeName": "",
        "requestId": 1,
        "flagmark": 0,
    }
    return extract_table_rows(client.post("RemoteWorkRequest/FillGrid", json_data=query), "remoteWorkRequest")


def cancel_remote_work_request(
    client: FlowHCMTransport,
    request_id: int,
    comments: str = "Cancelled by user",
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Cancel a remote work request via RemoteWorkRequest/CancelRemoteWorkRequest."""
    ok, msg, _ = execute_action(
        client,
        "RemoteWorkRequest/CancelRemoteWorkRequest",
        params={
            "pkRemoteWorkMasterID": int(request_id),
            "employeeID": int(client.auth.employee_id),
            "employeeName": client.auth.employee_name,
            "comments": comments,
        },
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would cancel remote work request #{request_id}",
    )
    return ok, msg


def get_remote_work_approval_route(client: FlowHCMTransport, request_id: int) -> List[Dict[str, Any]]:
    """Retrieve approval route for a remote work request."""
    status, resp = client.request(
        "RemoteWorkRequest/RemoteWorkApprovalRouteData",
        method="POST",
        params={"remoteWorkMasterId": int(request_id)},
        raw_data=b"",
    )
    return extract_approval_route(status, resp)

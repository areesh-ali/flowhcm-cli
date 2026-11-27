"""Performance evaluation, KPIs, and appraisal service for FlowHCM."""

from __future__ import annotations

from typing import Any, Dict, List

from flowhcm.client import FlowHCMClient
from flowhcm.models import PerformanceReviewRecord


def _emp_id_int(client: FlowHCMClient) -> int:
    raw = client.auth.employee_id
    if isinstance(raw, int):
        return raw
    s = str(raw or "").strip()
    return int(s) if s.isdigit() else 0


def list_performance_evaluations(
    client: FlowHCMClient,
    page: int = 1,
    page_size: int = 20,
) -> List[PerformanceReviewRecord]:
    """List performance appraisal cycles assigned to or visible by the employee."""
    grid_param = {
        "pageIndexFilter": page,
        "pageSizeFilter": page_size,
        "employeeidFilter": _emp_id_int(client),
        "statusIDFilter": 0,
    }
    data = client.post("PerformanceEvaluation/FillGrid", json_data=grid_param)
    records: List[PerformanceReviewRecord] = []
    if isinstance(data, dict):
        items = data.get("performanceEvaluation", []) or data.get("lstPerformanceEvaluation", []) or []
        for row in items:
            if not isinstance(row, dict):
                continue
            records.append(
                PerformanceReviewRecord(
                    review_id=int(row.get("pkPerformanceReviewID") or row.get("performanceReviewId") or row.get("id") or 0),
                    title=row.get("reviewTitle") or row.get("performanceSetupTitle") or row.get("title") or "--",
                    employee_name=row.get("employeeName") or client.auth.employee_name or "--",
                    status=row.get("statusName") or row.get("approvalStatus") or "Pending",
                    final_score=str(row.get("finalScorePercentage") or row.get("finalScore") or "--"),
                    deadline=row.get("deadLineDate") or row.get("endDate") or "--",
                    raw_data=row,
                )
            )
    return records


def get_employee_kpis(client: FlowHCMClient) -> List[Dict[str, Any]]:
    """Retrieve KPI dashboard summary for the current employee."""
    data = client.get("EssDashboard/GetEmployeeKPIData", params={"employeeID": _emp_id_int(client)})
    if isinstance(data, dict):
        return data.get("employeeKPIDashboard", []) or []
    return []


def get_performance_dropdowns(client: FlowHCMClient) -> Dict[str, Any]:
    """Fetch performance evaluation dropdown metadata."""
    data = client.get("PerformanceEvaluation/GetPerformanceEvaluationDropDownData")
    return data if isinstance(data, dict) else {}


def get_pending_evaluations(client: FlowHCMClient) -> List[Dict[str, Any]]:
    """Fetch pending evaluations tile from ESS dashboard."""
    params = {
        "searchCountry": 0,
        "searchCity": 0,
        "searchDepartment": 0,
        "searchStation": 0,
        "searchJobTitleId": 0,
    }
    data = client.get("EssDashboard/GetPendingEvaluation", params=params)
    if isinstance(data, dict):
        return data.get("pendingEvaluation", []) or []
    return []


def validate_performance_deadline(
    client: FlowHCMClient,
    approval_route_id: int,
    review_id: int,
    review_for_id: int = 0,
) -> Dict[str, Any]:
    """Validate whether an appraisal review is within its submission deadline."""
    params = {
        "performanceApprovalRouteID": approval_route_id,
        "performanceReviewID": review_id,
        "ReviewforID": review_for_id or _emp_id_int(client),
        "finalScore": 0,
        "isedit": "false",
    }
    data = client.get("PerformanceEvaluation/ValidateDeadline", params=params)
    return data if isinstance(data, dict) else {}


def get_performance_approval_route(
    client: FlowHCMClient,
    request_id: int,
    route_type: int = 1,
    setup_id: int = 0,
) -> List[Dict[str, Any]]:
    """Retrieve approval routing hierarchy for a performance evaluation."""
    params = {
        "RequestID": request_id,
        "intfkPerformaceRouteType": route_type,
        "intFkPerformanceSetupId": setup_id,
    }
    data = client.post("PerformanceEvaluation/PerformanceApprovalRouteData", params=params, raw_data=b"")
    if isinstance(data, dict):
        return data.get("performanceApprovalRoute") or data.get("leaveApprovalRoute") or []
    return []

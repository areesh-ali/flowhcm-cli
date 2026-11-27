"""Training and Learning & Development service for FlowHCM."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from flowhcm.client import FlowHCMClient
from flowhcm.models import DATE_FMT_API, TrainingRecord, parse_date


def _emp_id_int(client: FlowHCMClient) -> int:
    raw = client.auth.employee_id
    if isinstance(raw, int):
        return raw
    s = str(raw or "").strip()
    return int(s) if s.isdigit() else 0


def list_training_requests(
    client: FlowHCMClient,
    page: int = 1,
    page_size: int = 20,
) -> List[TrainingRecord]:
    """Retrieve submitted training requests."""
    grid_param = {
        "pageIndexFilter": page,
        "pageSizeFilter": page_size,
        "employeeidFilter": _emp_id_int(client),
        "statusIDFilter": 0,
    }
    data = client.post("TrainingRequest/FillGrid", json_data=grid_param)
    records: List[TrainingRecord] = []
    if isinstance(data, dict):
        items = data.get("trainingRequest", []) or []
        for row in items:
            if not isinstance(row, dict):
                continue
            records.append(
                TrainingRecord(
                    request_id=int(row.get("pkTrainingRequestID") or row.get("trainingRequestID") or 0),
                    title=row.get("trainingTitle") or row.get("templateName") or row.get("title") or "--",
                    category=row.get("categoryName") or row.get("trainingCategory") or "--",
                    preferred_date=row.get("preferredDate") or row.get("createdOn") or "--",
                    status=row.get("statusName") or row.get("approvalStatus") or "Pending",
                    description=row.get("description") or "",
                    raw_data=row,
                )
            )
    return records


def get_training_dashboard(client: FlowHCMClient) -> Dict[str, Any]:
    """Fetch today's and upcoming scheduled trainings from ESS dashboard."""
    data = client.get("EssDashboard/GetTrainingData")
    return data if isinstance(data, dict) else {}


def get_training_dropdowns(client: FlowHCMClient) -> Dict[str, Any]:
    """Fetch training categories, templates, and status dropdowns."""
    cats = client.get("TrainingRequest/GetTrainingCategoryDropDownData")
    templates = client.get("TrainingRequest/GetTrainingTemplateDropDownData")
    statuses = client.get("TrainingRequest/GetTrainingStatusDropDownData")
    return {
        "categories": cats.get("trainingCategory", []) if isinstance(cats, dict) else [],
        "templates": templates.get("trainingTemplate", []) if isinstance(templates, dict) else [],
        "statuses": statuses.get("trainingStatus", []) if isinstance(statuses, dict) else [],
    }


def submit_training_request(
    client: FlowHCMClient,
    template_id: int,
    description: str,
    preferred_date: date | str,
    preferred_time: str = "10:00 AM",
    dry_run: bool = False,
) -> Tuple[bool, str, Optional[int]]:
    """Submit a training nomination request."""
    pd = parse_date(preferred_date).strftime(DATE_FMT_API)
    payload = {
        "fkTrainingTemplateID": template_id,
        "description": description,
        "preferredTime": preferred_time,
        "preferredDate": pd,
    }
    if dry_run:
        return True, f"DRY-RUN: Would submit training request (template={template_id}, date={pd})", None

    params = {
        "EmployeeIds": str(_emp_id_int(client)),
        "employeeName": client.auth.employee_name,
    }
    status, resp = client.request("TrainingRequest/InsertTrainingRequest", method="POST", params=params, json_data=payload)
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", "Training request submitted") if isinstance(resp, dict) else str(resp)
    req_id = None
    if isinstance(resp, dict):
        infos = resp.get("informations", [])
        if infos and isinstance(infos[0], dict):
            req_id = infos[0].get("trainingRequestID") or infos[0].get("pkTrainingRequestID")
    return success, msg, req_id


def cancel_training_request(
    client: FlowHCMClient,
    request_id: int,
    comments: str = "Cancelled by user",
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Cancel a submitted training request."""
    if dry_run:
        return True, f"DRY-RUN: Would cancel training request #{request_id}"
    params = {
        "trainingRequestID": request_id,
        "employeeID": _emp_id_int(client),
        "employeeName": client.auth.employee_name,
        "comments": comments,
        "routeTypeName": "Training",
        "trainingRouteTypeId": 1,
    }
    status, resp = client.request("TrainingRequest/CancelTrainingRequest", method="POST", params=params, raw_data=b"")
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", "Training request cancelled") if isinstance(resp, dict) else str(resp)
    return success, msg


def get_training_approval_route(client: FlowHCMClient, request_id: int) -> List[Dict[str, Any]]:
    """Fetch approval route for a training request."""
    data = client.post("TrainingRequest/TrainingRequestRouteData", params={"trainingRequestID": request_id}, raw_data=b"")
    if isinstance(data, dict):
        return data.get("trainingRequestRoute", []) or []
    return []


def download_training_document(
    client: FlowHCMClient,
    file_name: str,
    template_id: int,
    out_path: Optional[str | Path] = None,
) -> Tuple[bytes, Optional[Path]]:
    """Download a training template document."""
    dest = Path(out_path) if out_path else Path.cwd() / file_name
    if dest.is_dir():
        dest = dest / file_name
    data, written, _ = client.download_file(
        "TrainingRequest/DownloadTrainingDocument",
        method="GET",
        params={"fileName": file_name, "TrainingTemplateID": template_id},
        out_path=dest,
    )
    return data, written

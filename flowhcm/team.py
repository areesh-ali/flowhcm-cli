"""Team, Managers, Company Announcements, and HR Policy services for FlowHCM."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from flowhcm.client import FlowHCMClient
from flowhcm.models import ManagerRecord, TeamMember


def get_team_members(client: FlowHCMClient) -> List[TeamMember]:
    """Retrieve list of active teammates from the ESS dashboard."""
    data = client.get("EssDashboard/getMyTeamDashboardData")
    results: List[TeamMember] = []

    if isinstance(data, dict):
        items = data.get("teamDashboard", [])
        for item in items:
            results.append(
                TeamMember(
                    name=item.get("teamMates", "Unknown"),
                    image=item.get("teamImage", ""),
                    employee_id=item.get("pkEmployeeID", 0),
                    raw_data=item,
                )
            )
    return results


def get_managers(client: FlowHCMClient) -> List[ManagerRecord]:
    """Retrieve manager and reporting hierarchy from the ESS dashboard."""
    data = client.get("EssDashboard/getMyManagersDashboardData")
    results: List[ManagerRecord] = []

    if isinstance(data, dict):
        items = data.get("managerDashboard", [])
        for item in items:
            results.append(
                ManagerRecord(
                    name=item.get("manager", "Unknown"),
                    image=item.get("managerImage", ""),
                    raw_data=item,
                )
            )
    return results


def get_company_news(client: FlowHCMClient) -> List[Dict[str, Any]]:
    """Retrieve company announcements and news items."""
    data = client.get("EssDashboard/getNewsDashboardData")
    if isinstance(data, dict):
        return data.get("news", [])
    elif isinstance(data, list):
        return data
    return []


def get_hr_policies(client: FlowHCMClient) -> List[Dict[str, Any]]:
    """Retrieve company HR policy documents."""
    data = client.get("EssDashboard/getHRPoliciesDashboardData")
    if isinstance(data, dict):
        return data.get("hrPolicies", [])
    elif isinstance(data, list):
        return data
    return []


def download_dashboard_attachment(
    client: FlowHCMClient,
    file_name: str,
    announcement_id: int = 0,
    title: str = "",
    created_on: str = "",
    out_path: Optional[str | Path] = None,
) -> Tuple[bytes, Optional[Path]]:
    """Download an HR policy or news announcement attachment via EssDashboard/DownloadAttachment."""
    dest = Path(out_path) if out_path else Path.cwd() / file_name
    if dest.is_dir():
        dest = dest / file_name
    params = {
        "fileName": file_name,
        "announcementIDForEdit": announcement_id,
        "announcementTitleForEdit": title,
        "createdOn": created_on,
    }
    data, written, _ = client.download_file("EssDashboard/DownloadAttachment", method="GET", params=params, out_path=dest)
    return data, written

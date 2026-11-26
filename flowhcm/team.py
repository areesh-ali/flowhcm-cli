"""Team, Managers, and Company Announcement services for FlowHCM."""

from __future__ import annotations

from typing import Any, Dict, List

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

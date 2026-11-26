"""Dashboard, Employee Profile, Celebrations, and Analytics service for FlowHCM."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from flowhcm.client import FlowHCMClient
from flowhcm.models import CelebrationItem


def get_full_dashboard(client: FlowHCMClient) -> Dict[str, Any]:
    """Retrieve full ESS dashboard payload from /EssDashboard/GetDashBoardData."""
    data = client.get("EssDashboard/GetDashBoardData")
    return data if isinstance(data, dict) else {}


def get_user_profile(client: FlowHCMClient) -> Dict[str, Any]:
    """Retrieve full employee profile and station details."""
    dash = get_full_dashboard(client)
    emp_dash = dash.get("employeeDashboard", [])
    profile: Dict[str, Any] = {
        "employee_id": client.auth.employee_id,
        "employee_name": client.auth.employee_name,
        "client_id": client.auth.client_id,
        "current_user": client.auth.current_user,
    }

    if emp_dash and isinstance(emp_dash, list):
        emp = emp_dash[0]
        profile.update({
            "designation": emp.get("designatioName", "--"),
            "department": emp.get("departmentName", "--"),
            "station": emp.get("stationName", "--"),
            "employee_status": emp.get("employeeStatus", "--"),
            "employee_group": emp.get("employeeGroup", "--"),
            "email": emp.get("email", "--"),
            "mobile": emp.get("mobileNo", "--"),
            "joining_date": emp.get("joiningDate", "--"),
            "manager_name": emp.get("managerName", "--"),
            "cnic": emp.get("cnicNo", "--"),
            "birth_date": emp.get("birthDate", "--"),
            "company_logo": emp.get("companyImageUrl", ""),
        })
    else:
        # Fallback to dropdown data
        try:
            data = client.get("Common/GetAttendanceRequestDropDownData")
            if isinstance(data, dict):
                employees = data.get("employee", [])
                if employees:
                    emp = employees[0]
                    profile.update({
                        "employee_code": emp.get("employeeCode", ""),
                        "designation_id": emp.get("fkDesignationId", 0),
                        "department_id": emp.get("departmentId", 0),
                        "station_id": emp.get("fkStationId", 0),
                        "employee_group_id": emp.get("employeeGroupId", 0),
                        "manager_id": emp.get("managerId", 0),
                    })
        except Exception:
            pass

    return profile


def get_celebrations(client: FlowHCMClient) -> List[CelebrationItem]:
    """Retrieve birthdays and work anniversaries."""
    dash = get_full_dashboard(client)
    items: List[CelebrationItem] = []

    # Birthdays
    for b in dash.get("birthDayMonthDashboard", []) + dash.get("birthDayDashboard", []):
        name = b.get("name") or b.get("employeeName")
        if name and name != "0":
            items.append(
                CelebrationItem(
                    employee_name=name,
                    event_type="Birthday",
                    event_date=b.get("date") or b.get("birthDate") or "--",
                    details=b.get("departmentName", ""),
                    raw_data=b,
                )
            )

    # Anniversaries
    for a in dash.get("workAnniversaryMonthDashboard", []) + dash.get("workAnniversaryDayDashboard", []):
        name = a.get("name") or a.get("employeeName")
        if name and name != "0":
            items.append(
                CelebrationItem(
                    employee_name=name,
                    event_type="Work Anniversary",
                    event_date=a.get("date") or a.get("joiningDate") or "--",
                    details=f"Joined: {a.get('joiningDate', '')}",
                    raw_data=a,
                )
            )

    return items


def get_attendance_dashboard_summary(client: FlowHCMClient) -> Dict[str, Any]:
    """Retrieve high-level attendance counters from ESS dashboard."""
    data = client.get("EssDashboard/getAttendanceSummaryDashBoardData")
    return data if isinstance(data, dict) else {}


def get_team_dashboard(client: FlowHCMClient) -> Dict[str, Any]:
    """Retrieve team presence and activity status."""
    data = client.get("EssDashboard/getMyTeamDashboardData")
    return data if isinstance(data, dict) else {}

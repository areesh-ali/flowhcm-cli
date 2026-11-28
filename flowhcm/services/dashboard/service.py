"""Dashboard service implementation, panel dispatcher, and domain aggregators."""

from __future__ import annotations

from typing import Any, Callable, Dict, List, Optional

from flowhcm.core.protocols import FlowHCMTransport
from flowhcm.models import CelebrationItem
from flowhcm.services.dashboard.panels_company import COMPANY_PANELS
from flowhcm.services.dashboard.panels_ess import ESS_PANELS
from flowhcm.services.dashboard.panels_payroll import PAYROLL_PANELS

DASHBOARD_PANELS: Dict[str, Dict[str, Any]] = {
    **ESS_PANELS,
    **COMPANY_PANELS,
    **PAYROLL_PANELS,
}


def list_dashboard_panels() -> Dict[str, Dict[str, str]]:
    """Return metadata for all supported dashboard panels."""
    return {
        name: {
            "endpoint": spec["endpoint"],
            "method": spec["method"],
            "category": spec["category"],
            "description": spec["description"],
        }
        for name, spec in DASHBOARD_PANELS.items()
    }


def fetch_dashboard_panel(client: FlowHCMTransport, panel_name: str, **filters: Any) -> Dict[str, Any]:
    """Fetch any dashboard panel by slug from DASHBOARD_PANELS."""
    key = panel_name.strip().lower()
    spec = DASHBOARD_PANELS.get(key)
    if not spec:
        raise ValueError(f"Unknown dashboard panel '{panel_name}'. Available: {', '.join(sorted(DASHBOARD_PANELS))}")

    builder: Optional[Callable[[Dict[str, Any]], Dict[str, Any]]] = spec.get("param_builder")
    params = builder(filters) if builder else None

    if key == "employee-kpi" and params is not None and not params.get("employeeID"):
        params["employeeID"] = int(client.auth.employee_id or 0)

    if spec["method"] == "POST":
        _, data = client.request(spec["endpoint"], method="POST", params=params, raw_data=b"")
    else:
        data = client.get(spec["endpoint"], params=params)
    return data if isinstance(data, dict) else {"raw": data}


def get_full_dashboard(client: FlowHCMTransport) -> Dict[str, Any]:
    """Retrieve full ESS dashboard payload from /EssDashboard/GetDashBoardData."""
    return fetch_dashboard_panel(client, "overview")


def get_user_profile(client: FlowHCMTransport) -> Dict[str, Any]:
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


def get_celebrations(client: FlowHCMTransport) -> List[CelebrationItem]:
    """Retrieve birthdays and work anniversaries."""
    dash = get_full_dashboard(client)
    items: List[CelebrationItem] = []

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


def get_attendance_dashboard_summary(client: FlowHCMTransport) -> Dict[str, Any]:
    """Retrieve high-level attendance counters from ESS dashboard."""
    return fetch_dashboard_panel(client, "attendance-summary")


def get_team_dashboard(client: FlowHCMTransport) -> Dict[str, Any]:
    """Retrieve team presence and activity status."""
    return fetch_dashboard_panel(client, "team")


def get_company_attendance_summary(client: FlowHCMTransport, **filters: Any) -> Dict[str, Any]:
    """Retrieve company-wide daily attendance summary."""
    return fetch_dashboard_panel(client, "company-attendance", **filters)


def get_company_quick_view(client: FlowHCMTransport, **filters: Any) -> Dict[str, Any]:
    """Retrieve company-wide attendance quick view."""
    return fetch_dashboard_panel(client, "quick-view", **filters)


def get_helpdesk_dashboard(client: FlowHCMTransport, breakdown: str = "overview", **filters: Any) -> Dict[str, Any]:
    """Retrieve HelpDesk dashboard overview or grouped breakdown."""
    panel = "helpdesk" if breakdown in ("", "overview") else f"helpdesk-{breakdown}"
    return fetch_dashboard_panel(client, panel, **filters)


def get_recruitment_dashboard(client: FlowHCMTransport, **filters: Any) -> Dict[str, Any]:
    """Aggregate recruitment dashboard tiles (job requests, hiring, posts, interviews, evaluations)."""
    keys = (
        ("pending_job_requests", "pending-job-requests"),
        ("hiring", "hiring"),
        ("job_posts", "job-posts"),
        ("upcoming_interviews", "upcoming-interviews"),
        ("todays_interviews", "todays-interviews"),
        ("pending_evaluations", "pending-evaluations"),
    )
    return {out_k: fetch_dashboard_panel(client, panel_k, **filters) for out_k, panel_k in keys}


def get_payroll_stats_dashboard(client: FlowHCMTransport, **filters: Any) -> Dict[str, Any]:
    """Aggregate payroll distribution and top-spend dashboard tiles."""
    keys = (
        ("statistics", "statistics"),
        ("station_wise", "station-wise"),
        ("department_wise", "department-wise"),
        ("designation_wise", "designation-wise"),
        ("top_stations", "top-stations"),
        ("top_departments", "top-departments"),
        ("top_designations", "top-designations"),
        ("employees_by_salaries", "employees-by-salaries"),
    )
    return {out_k: fetch_dashboard_panel(client, panel_k, **filters) for out_k, panel_k in keys}

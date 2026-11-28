"""Personal ESS dashboard panel definitions."""

from __future__ import annotations

from typing import Any, Dict


def _ess_get(endpoint: str, description: str) -> Dict[str, Any]:
    return {"endpoint": endpoint, "method": "GET", "category": "ess", "description": description}


ESS_PANELS: Dict[str, Dict[str, Any]] = {
    "overview": _ess_get("EssDashboard/GetDashBoardData", "Full ESS dashboard payload (profile, requests, approvals, favourites, celebrations)"),
    "attendance-live": _ess_get("EssDashboard/GetAttendanceDataForDashboard", "Live today attendance punch and schedule status"),
    "attendance-summary": _ess_get("EssDashboard/getAttendanceSummaryDashBoardData", "Employee monthly attendance counters (Present, Absent, Leave, Off)"),
    "requests": _ess_get("EssDashboard/GetRequestsDashBoardData", "Employee submitted requests summary tile"),
    "approvals": _ess_get("EssDashboard/GetApprovelsDashBoardData", "Manager pending approvals dashboard tile"),
    "missing-entries": _ess_get("EssDashboard/GetMissingEntryDashBoardData", "Employee missing punch entries tile"),
    "absent": _ess_get("EssDashboard/GetAbsentDashBoardData", "Employee absent deduction days tile"),
    "leave-summary": _ess_get("EssDashboard/GetLeaveSummaryDashboardData", "Employee leave balances & summary dashboard tile"),
    "attendance-trend": _ess_get("EssDashboard/GetAttendanceTrend", "Employee attendance trend series"),
    "leave-trend": _ess_get("EssDashboard/GetLeavesTrend", "Employee leave trend series (regular, GH, off)"),
    "last-sync": _ess_get("EssDashboard/GetLastSyncTime", "Biometric / attendance device last sync timestamp"),
    "team": _ess_get("EssDashboard/getMyTeamDashboardData", "Team presence and activity dashboard"),
    "managers": _ess_get("EssDashboard/getMyManagersDashboardData", "Reporting managers dashboard tile"),
    "news": _ess_get("EssDashboard/getNewsDashboardData", "Company news and announcements tile"),
    "policies": _ess_get("EssDashboard/getHRPoliciesDashboardData", "HR policy documents tile"),
    "desk-booking": _ess_get("EssDashboard/getDeskBookingDashboardData", "Desk booking requests tile"),
    "payslips": _ess_get("EssDashboard/getEmployeePaySlipDashboardData", "Employee monthly payslip list tile"),
    "training": _ess_get("EssDashboard/GetTrainingData", "Today's & upcoming scheduled trainings tile"),
    "training-feedback": _ess_get("EssDashboard/GetTrainingFeedbackDataForTile", "Pending training feedback tile"),
    "birthdays": {
        "endpoint": "EssDashboard/GetBirthdayAnniversarryInfo",
        "method": "GET",
        "category": "ess",
        "description": "Birthdays & work anniversaries (today or month)",
        "param_builder": lambda kw: {
            "IsBirthdayAnniversary": int(kw.get("kind", 0)),
            "IsToday": int(bool(kw.get("today_only", False))),
        },
    },
    "employee-kpi": {
        "endpoint": "EssDashboard/GetEmployeeKPIData",
        "method": "GET",
        "category": "ess",
        "description": "Assigned employee KPI dashboard data",
        "param_builder": lambda kw: {"employeeID": int(kw.get("employee_id", 0))},
    },
    "org-chart": {
        "endpoint": "EssDashboard/GetORGChartData",
        "method": "GET",
        "category": "ess",
        "description": "Organization hierarchy chart data",
        "param_builder": lambda kw: {
            "searchDepartment": int(kw.get("department_id", 0)),
            "searchSubDepartment": int(kw.get("sub_department_id", 0)),
            "searchStation": int(kw.get("station_id", 0)),
            "searchDesignation": int(kw.get("designation_id", 0)),
            "searchCountry": int(kw.get("country_id", 0)),
            "searchProvince": int(kw.get("province_id", 0)),
            "searchCity": int(kw.get("city_id", 0)),
            "searchArea": int(kw.get("area_id", 0)),
        },
    },
}

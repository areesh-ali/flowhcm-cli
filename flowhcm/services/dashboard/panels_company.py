"""Company attendance, HR, HelpDesk, and Recruitment dashboard panel definitions."""

from __future__ import annotations

from datetime import date
from typing import Any, Callable, Dict


def _today_str() -> str:
    return date.today().strftime("%Y-%m-%d")


def _month_start_str() -> str:
    return date.today().replace(day=1).strftime("%Y-%m-%d")


def _geo_params(kw: Dict[str, Any]) -> Dict[str, int]:
    return {
        "searchCountry": int(kw.get("country_id", 0)),
        "searchProvince": int(kw.get("province_id", 0)),
        "searchCity": int(kw.get("city_id", 0)),
        "searchArea": int(kw.get("area_id", 0)),
    }


def _helpdesk_base(kw: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "departmentID": int(kw.get("department_id", 0)),
        "subDepartmentID": int(kw.get("sub_department_id", 0)),
        "stationID": int(kw.get("station_id", 0)),
        "txtfilterfromdate": kw.get("from_date") or "",
        "txtfiltertodate": kw.get("to_date") or "",
    }


def _helpdesk_panel(endpoint: str, description: str, extra_builder: Callable[[Dict[str, Any]], Dict[str, Any]]) -> Dict[str, Any]:
    return {
        "endpoint": endpoint,
        "method": "POST",
        "category": "admin-helpdesk",
        "description": description,
        "param_builder": lambda kw: {**_helpdesk_base(kw), **extra_builder(kw)},
    }


COMPANY_PANELS: Dict[str, Dict[str, Any]] = {
    "company-attendance": {
        "endpoint": "EssDashboard/GetCompanyAttendanceSummaryData",
        "method": "GET",
        "category": "admin-attendance",
        "description": "Company-wide daily attendance summary",
        "param_builder": lambda kw: {
            "searchAttendanceSummaryDate": kw.get("date") or _today_str(),
            "searchDepartment": int(kw.get("department_id", 0)),
            "searchSubDepartment": int(kw.get("sub_department_id", 0)),
            "searchStation": int(kw.get("station_id", 0)),
            "actionID": int(kw.get("action_id", 1)),
        },
    },
    "quick-view": {
        "endpoint": "EssDashboard/GetCompanyQuickViewData",
        "method": "GET",
        "category": "admin-attendance",
        "description": "Company-wide quick view attendance snapshot",
        "param_builder": lambda kw: {
            "searchQuickViewDate": kw.get("date") or _today_str(),
            "searchDepartment": int(kw.get("department_id", 0)),
            "searchSubDepartment": int(kw.get("sub_department_id", 0)),
            "searchStation": int(kw.get("station_id", 0)),
            "actionID": int(kw.get("action_id", 1)),
            "pageIndex": int(kw.get("page", 1)),
        },
    },
    "company-missing": {
        "endpoint": "EssDashboard/GetCompanyMissingAttendanceData",
        "method": "GET",
        "category": "admin-attendance",
        "description": "Company-wide missing attendance entries",
        "param_builder": lambda kw: {
            "searchMissingFromAttendanceDate": kw.get("from_date") or _month_start_str(),
            "searchMissingToAttendanceDate": kw.get("to_date") or _today_str(),
            "searchDepartment": int(kw.get("department_id", 0)),
            "searchSubDepartment": int(kw.get("sub_department_id", 0)),
            "searchStation": int(kw.get("station_id", 0)),
            "actionID": int(kw.get("action_id", 1)),
            "pageIndex": int(kw.get("page", 1)),
            **_geo_params(kw),
        },
    },
    "company-absent": {
        "endpoint": "EssDashboard/GetCompanyAbsentDaysData",
        "method": "GET",
        "category": "admin-attendance",
        "description": "Company-wide absent days list",
        "param_builder": lambda kw: {
            "searchFromAbsentDaysDate": kw.get("from_date") or _month_start_str(),
            "searchToAbsentDaysDate": kw.get("to_date") or _today_str(),
            "searchDepartment": int(kw.get("department_id", 0)),
            "searchSubDepartment": int(kw.get("sub_department_id", 0)),
            "searchStation": int(kw.get("station_id", 0)),
            "actionID": int(kw.get("action_id", 1)),
            "pageIndex": int(kw.get("page", 1)),
            **_geo_params(kw),
        },
    },
    "company-activity": {
        "endpoint": "EssDashboard/GetCompanyEmployeeAttendanceActivityData",
        "method": "GET",
        "category": "admin-attendance",
        "description": "Company-wide employee in/out activity & availability",
        "param_builder": lambda kw: {
            "searchActivityDate": kw.get("date") or _today_str(),
            "searchDepartment": int(kw.get("department_id", 0)),
            "searchSubDepartment": int(kw.get("sub_department_id", 0)),
            "searchStation": int(kw.get("station_id", 0)),
            "employeeID": int(kw.get("employee_id", 0)),
            "pageIndexActivity": int(kw.get("page", 1)),
            "pageIndexAvailEmp": int(kw.get("avail_page", 1)),
            **_geo_params(kw),
        },
    },
    "station-dept-attendance": {
        "endpoint": "EssDashboard/GetAttendanceStationDeptWiseDashBoard",
        "method": "GET",
        "category": "admin-attendance",
        "description": "Station and department attendance breakdown",
        "param_builder": lambda kw: {
            "duration": int(kw.get("duration", 1)),
            "type": int(kw.get("type_id", 1)),
            "category": int(kw.get("category_id", 0)),
            "searchDepartment": int(kw.get("department_id", 0)),
            "searchSubDepartment": int(kw.get("sub_department_id", 0)),
            "searchStation": int(kw.get("station_id", 0)),
            **_geo_params(kw),
        },
    },
    "reminders": {
        "endpoint": "EssDashboard/GetAutoRemindersData",
        "method": "GET",
        "category": "admin-hr",
        "description": "HR automated reminders (contracts, probation, docs)",
        "param_builder": lambda kw: {
            "searchDepartment": int(kw.get("department_id", 0)),
            "searchSubDepartment": int(kw.get("sub_department_id", 0)),
            "searchStation": int(kw.get("station_id", 0)),
            "actionID": int(kw.get("action_id", 1)),
            "reminderType": int(kw.get("reminder_type", 0)),
            "pageIndex": int(kw.get("page", 1)),
        },
    },
    "employee-matrices": {
        "endpoint": "EssDashboard/GetEmployeeMatricesDashboardData",
        "method": "POST",
        "category": "admin-hr",
        "description": "Employee headcount, gender, age, and retention matrices",
        "param_builder": lambda kw: {
            "departmentID": int(kw.get("department_id", 0)),
            "subDepartmentID": int(kw.get("sub_department_id", 0)),
            "stationID": int(kw.get("station_id", 0)),
        },
    },
    "employee-trends": {
        "endpoint": "EssDashboard/GetEmployeeTrendsDashboardData",
        "method": "GET",
        "category": "admin-hr",
        "description": "Employee joining, exit, and turnover trends",
    },
    "helpdesk": {
        "endpoint": "EssDashboard/GetHelpDeskDashboardData",
        "method": "POST",
        "category": "admin-helpdesk",
        "description": "HelpDesk overall tickets dashboard analytics",
        "param_builder": lambda kw: {
            "departmentID": int(kw.get("department_id", 0)),
            "subDepartmentID": int(kw.get("sub_department_id", 0)),
            "stationID": int(kw.get("station_id", 0)),
            "categoryId": int(kw.get("category_id", 0)),
            "typeId": int(kw.get("type_id", 0)),
            "priorityId": int(kw.get("priority_id", 0)),
            "priorityIdCategory": int(kw.get("priority_id", 0)),
            "categoryIdType": int(kw.get("category_id", 0)),
            "priorityIdType": int(kw.get("priority_id", 0)),
            "agentIds": str(kw.get("agent_ids", "")),
            "priorityIdAgent": int(kw.get("priority_id", 0)),
        },
    },
    "helpdesk-station": _helpdesk_panel(
        "EssDashboard/GetHelpDeskDashboardStationData",
        "HelpDesk tickets grouped by station",
        lambda kw: {"categoryId": int(kw.get("category_id", 0)), "typeId": int(kw.get("type_id", 0)), "priorityId": int(kw.get("priority_id", 0))},
    ),
    "helpdesk-department": _helpdesk_panel(
        "EssDashboard/GetHelpDeskDashboardDepartmentData",
        "HelpDesk tickets grouped by department",
        lambda kw: {"categoryIdDept": int(kw.get("category_id", 0)), "typeIdDept": int(kw.get("type_id", 0)), "priorityIdDept": int(kw.get("priority_id", 0))},
    ),
    "helpdesk-subdept": _helpdesk_panel(
        "EssDashboard/GetHelpDeskDashboardSubDeptData",
        "HelpDesk tickets grouped by sub-department",
        lambda kw: {"categoryIdSubDept": int(kw.get("category_id", 0)), "typeIdSubDept": int(kw.get("type_id", 0)), "priorityIdSubDept": int(kw.get("priority_id", 0))},
    ),
    "helpdesk-group": _helpdesk_panel(
        "EssDashboard/GetHelpDeskDashboardEmpGroupData",
        "HelpDesk tickets grouped by employee group",
        lambda kw: {"categoryIdGroup": int(kw.get("category_id", 0)), "typeIdGroup": int(kw.get("type_id", 0)), "priorityIdGroup": int(kw.get("priority_id", 0))},
    ),
    "helpdesk-category": _helpdesk_panel(
        "EssDashboard/GetHelpDeskDashboardCategoryData",
        "HelpDesk tickets grouped by category",
        lambda kw: {"priorityIdCategory": int(kw.get("priority_id", 0))},
    ),
    "helpdesk-type": _helpdesk_panel(
        "EssDashboard/GetHelpDeskDashboardTypeData",
        "HelpDesk tickets grouped by type",
        lambda kw: {"categoryIdType": int(kw.get("category_id", 0)), "priorityIdType": int(kw.get("priority_id", 0))},
    ),
    "helpdesk-agent": _helpdesk_panel(
        "EssDashboard/GetHelpDeskDashboardAgentData",
        "HelpDesk tickets grouped by support agent",
        lambda kw: {"agentIds": str(kw.get("agent_ids", "")), "priorityIdAgent": int(kw.get("priority_id", 0))},
    ),
    "pending-job-requests": {
        "endpoint": "EssDashboard/GetPendingJobRequest",
        "method": "GET",
        "category": "admin-recruitment",
        "description": "Pending job requisition requests",
        "param_builder": lambda kw: {
            "searchMonth": int(kw.get("month", 0)),
            "searchYear": int(kw.get("year", 0)),
            "searchStatus": int(kw.get("status_id", 0)),
            "searchStation": int(kw.get("station_id", 0)),
            **_geo_params(kw),
        },
    },
    "hiring": {
        "endpoint": "EssDashboard/GetHiring",
        "method": "GET",
        "category": "admin-recruitment",
        "description": "Monthly hiring metrics",
        "param_builder": lambda kw: {
            "searchMonth": int(kw.get("month", 0)),
            "searchYear": int(kw.get("year", 0)),
            "searchDepartment": int(kw.get("department_id", 0)),
            "searchSubDepartment": int(kw.get("sub_department_id", 0)),
            "searchStation": int(kw.get("station_id", 0)),
            "searchJobTitleId": int(kw.get("job_title_id", 0)),
            **_geo_params(kw),
        },
    },
    "job-posts": {
        "endpoint": "EssDashboard/GetJobPost",
        "method": "GET",
        "category": "admin-recruitment",
        "description": "Active and historical job postings",
        "param_builder": lambda kw: {
            "searchMonth": int(kw.get("month", 0)),
            "searchYear": int(kw.get("year", 0)),
            "searchDepartment": int(kw.get("department_id", 0)),
            "searchSubDepartment": int(kw.get("sub_department_id", 0)),
            "searchStation": int(kw.get("station_id", 0)),
            "searchJobPost": int(kw.get("job_post_id", 0)),
            "jobPostStatus": int(kw.get("status_id", 0)),
            "searchJobTitleId": int(kw.get("job_title_id", 0)),
            **_geo_params(kw),
        },
    },
    "upcoming-interviews": {
        "endpoint": "EssDashboard/GetUPComingInterview",
        "method": "GET",
        "category": "admin-recruitment",
        "description": "Upcoming scheduled candidate interviews",
        "param_builder": lambda kw: {
            "searchCountry": int(kw.get("country_id", 0)),
            "searchCity": int(kw.get("city_id", 0)),
            "searchDepartment": int(kw.get("department_id", 0)),
            "searchStation": int(kw.get("station_id", 0)),
            "searchJobTitleId": int(kw.get("job_title_id", 0)),
        },
    },
    "todays-interviews": {
        "endpoint": "EssDashboard/GetTodaysInterview",
        "method": "GET",
        "category": "admin-recruitment",
        "description": "Today's scheduled candidate interviews",
        "param_builder": lambda kw: {
            "searchCountry": int(kw.get("country_id", 0)),
            "searchCity": int(kw.get("city_id", 0)),
            "searchStation": int(kw.get("station_id", 0)),
        },
    },
    "pending-evaluations": {
        "endpoint": "EssDashboard/GetPendingEvaluation",
        "method": "GET",
        "category": "admin-recruitment",
        "description": "Pending candidate evaluations",
        "param_builder": lambda kw: {
            "searchCountry": int(kw.get("country_id", 0)),
            "searchCity": int(kw.get("city_id", 0)),
            "searchDepartment": int(kw.get("department_id", 0)),
            "searchStation": int(kw.get("station_id", 0)),
            "searchJobTitleId": int(kw.get("job_title_id", 0)),
        },
    },
}

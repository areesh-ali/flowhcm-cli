"""Dashboard, Employee Profile, Celebrations, and ESS/Company Analytics service for FlowHCM."""

from __future__ import annotations

from datetime import date
from typing import Any, Callable, Dict, List, Optional

from flowhcm.client import FlowHCMClient
from flowhcm.models import CelebrationItem


def _today_str() -> str:
    return date.today().strftime("%Y-%m-%d")


def _month_start_str() -> str:
    return date.today().replace(day=1).strftime("%Y-%m-%d")


def _cur_year() -> int:
    return date.today().year


def _cur_month() -> int:
    return date.today().month


def _location_filters(
    *,
    month: int = 0,
    year: int = 0,
    department_id: int = 0,
    sub_department_id: int = 0,
    station_id: int = 0,
    country_id: int = 0,
    province_id: int = 0,
    city_id: int = 0,
    area_id: int = 0,
) -> Dict[str, Any]:
    return {
        "searchMonth": month,
        "searchYear": year,
        "searchDepartment": department_id,
        "searchSubDepartment": sub_department_id,
        "searchStation": station_id,
        "searchCountry": country_id,
        "searchProvince": province_id,
        "searchCity": city_id,
        "searchArea": area_id,
    }


DASHBOARD_PANELS: Dict[str, Dict[str, Any]] = {
    # --- Personal ESS Dashboard ---
    "overview": {
        "endpoint": "EssDashboard/GetDashBoardData",
        "method": "GET",
        "category": "ess",
        "description": "Full ESS dashboard payload (profile, requests, approvals, favourites, celebrations)",
    },
    "attendance-live": {
        "endpoint": "EssDashboard/GetAttendanceDataForDashboard",
        "method": "GET",
        "category": "ess",
        "description": "Live today attendance punch and schedule status",
    },
    "attendance-summary": {
        "endpoint": "EssDashboard/getAttendanceSummaryDashBoardData",
        "method": "GET",
        "category": "ess",
        "description": "Employee monthly attendance counters (Present, Absent, Leave, Off)",
    },
    "requests": {
        "endpoint": "EssDashboard/GetRequestsDashBoardData",
        "method": "GET",
        "category": "ess",
        "description": "Employee submitted requests summary tile",
    },
    "approvals": {
        "endpoint": "EssDashboard/GetApprovelsDashBoardData",
        "method": "GET",
        "category": "ess",
        "description": "Manager pending approvals dashboard tile",
    },
    "missing-entries": {
        "endpoint": "EssDashboard/GetMissingEntryDashBoardData",
        "method": "GET",
        "category": "ess",
        "description": "Employee missing punch entries tile",
    },
    "absent": {
        "endpoint": "EssDashboard/GetAbsentDashBoardData",
        "method": "GET",
        "category": "ess",
        "description": "Employee absent deduction days tile",
    },
    "leave-summary": {
        "endpoint": "EssDashboard/GetLeaveSummaryDashboardData",
        "method": "GET",
        "category": "ess",
        "description": "Employee leave balances & summary dashboard tile",
    },
    "attendance-trend": {
        "endpoint": "EssDashboard/GetAttendanceTrend",
        "method": "GET",
        "category": "ess",
        "description": "Employee attendance trend series",
    },
    "leave-trend": {
        "endpoint": "EssDashboard/GetLeavesTrend",
        "method": "GET",
        "category": "ess",
        "description": "Employee leave trend series (regular, GH, off)",
    },
    "last-sync": {
        "endpoint": "EssDashboard/GetLastSyncTime",
        "method": "GET",
        "category": "ess",
        "description": "Biometric / attendance device last sync timestamp",
    },
    "team": {
        "endpoint": "EssDashboard/getMyTeamDashboardData",
        "method": "GET",
        "category": "ess",
        "description": "Team presence and activity dashboard",
    },
    "managers": {
        "endpoint": "EssDashboard/getMyManagersDashboardData",
        "method": "GET",
        "category": "ess",
        "description": "Reporting managers dashboard tile",
    },
    "news": {
        "endpoint": "EssDashboard/getNewsDashboardData",
        "method": "GET",
        "category": "ess",
        "description": "Company news and announcements tile",
    },
    "policies": {
        "endpoint": "EssDashboard/getHRPoliciesDashboardData",
        "method": "GET",
        "category": "ess",
        "description": "HR policy documents tile",
    },
    "desk-booking": {
        "endpoint": "EssDashboard/getDeskBookingDashboardData",
        "method": "GET",
        "category": "ess",
        "description": "Desk booking requests tile",
    },
    "payslips": {
        "endpoint": "EssDashboard/getEmployeePaySlipDashboardData",
        "method": "GET",
        "category": "ess",
        "description": "Employee monthly payslip list tile",
    },
    "training": {
        "endpoint": "EssDashboard/GetTrainingData",
        "method": "GET",
        "category": "ess",
        "description": "Today's & upcoming scheduled trainings tile",
    },
    "training-feedback": {
        "endpoint": "EssDashboard/GetTrainingFeedbackDataForTile",
        "method": "GET",
        "category": "ess",
        "description": "Pending training feedback tile",
    },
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
    # --- Company / Admin Attendance & HR Dashboards ---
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
            "searchCountry": int(kw.get("country_id", 0)),
            "searchProvince": int(kw.get("province_id", 0)),
            "searchCity": int(kw.get("city_id", 0)),
            "searchArea": int(kw.get("area_id", 0)),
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
            "searchCountry": int(kw.get("country_id", 0)),
            "searchProvince": int(kw.get("province_id", 0)),
            "searchCity": int(kw.get("city_id", 0)),
            "searchArea": int(kw.get("area_id", 0)),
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
            "searchCountry": int(kw.get("country_id", 0)),
            "searchProvince": int(kw.get("province_id", 0)),
            "searchCity": int(kw.get("city_id", 0)),
            "searchArea": int(kw.get("area_id", 0)),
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
            "searchCountry": int(kw.get("country_id", 0)),
            "searchProvince": int(kw.get("province_id", 0)),
            "searchCity": int(kw.get("city_id", 0)),
            "searchArea": int(kw.get("area_id", 0)),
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
    # --- HelpDesk Dashboards ---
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
    "helpdesk-station": {
        "endpoint": "EssDashboard/GetHelpDeskDashboardStationData",
        "method": "POST",
        "category": "admin-helpdesk",
        "description": "HelpDesk tickets grouped by station",
        "param_builder": lambda kw: {
            "departmentID": int(kw.get("department_id", 0)),
            "subDepartmentID": int(kw.get("sub_department_id", 0)),
            "stationID": int(kw.get("station_id", 0)),
            "txtfilterfromdate": kw.get("from_date") or "",
            "txtfiltertodate": kw.get("to_date") or "",
            "categoryId": int(kw.get("category_id", 0)),
            "typeId": int(kw.get("type_id", 0)),
            "priorityId": int(kw.get("priority_id", 0)),
        },
    },
    "helpdesk-department": {
        "endpoint": "EssDashboard/GetHelpDeskDashboardDepartmentData",
        "method": "POST",
        "category": "admin-helpdesk",
        "description": "HelpDesk tickets grouped by department",
        "param_builder": lambda kw: {
            "departmentID": int(kw.get("department_id", 0)),
            "subDepartmentID": int(kw.get("sub_department_id", 0)),
            "stationID": int(kw.get("station_id", 0)),
            "txtfilterfromdate": kw.get("from_date") or "",
            "txtfiltertodate": kw.get("to_date") or "",
            "categoryIdDept": int(kw.get("category_id", 0)),
            "typeIdDept": int(kw.get("type_id", 0)),
            "priorityIdDept": int(kw.get("priority_id", 0)),
        },
    },
    "helpdesk-subdept": {
        "endpoint": "EssDashboard/GetHelpDeskDashboardSubDeptData",
        "method": "POST",
        "category": "admin-helpdesk",
        "description": "HelpDesk tickets grouped by sub-department",
        "param_builder": lambda kw: {
            "departmentID": int(kw.get("department_id", 0)),
            "subDepartmentID": int(kw.get("sub_department_id", 0)),
            "stationID": int(kw.get("station_id", 0)),
            "txtfilterfromdate": kw.get("from_date") or "",
            "txtfiltertodate": kw.get("to_date") or "",
            "categoryIdSubDept": int(kw.get("category_id", 0)),
            "typeIdSubDept": int(kw.get("type_id", 0)),
            "priorityIdSubDept": int(kw.get("priority_id", 0)),
        },
    },
    "helpdesk-group": {
        "endpoint": "EssDashboard/GetHelpDeskDashboardEmpGroupData",
        "method": "POST",
        "category": "admin-helpdesk",
        "description": "HelpDesk tickets grouped by employee group",
        "param_builder": lambda kw: {
            "departmentID": int(kw.get("department_id", 0)),
            "subDepartmentID": int(kw.get("sub_department_id", 0)),
            "stationID": int(kw.get("station_id", 0)),
            "txtfilterfromdate": kw.get("from_date") or "",
            "txtfiltertodate": kw.get("to_date") or "",
            "categoryIdGroup": int(kw.get("category_id", 0)),
            "typeIdGroup": int(kw.get("type_id", 0)),
            "priorityIdGroup": int(kw.get("priority_id", 0)),
        },
    },
    "helpdesk-category": {
        "endpoint": "EssDashboard/GetHelpDeskDashboardCategoryData",
        "method": "POST",
        "category": "admin-helpdesk",
        "description": "HelpDesk tickets grouped by category",
        "param_builder": lambda kw: {
            "departmentID": int(kw.get("department_id", 0)),
            "subDepartmentID": int(kw.get("sub_department_id", 0)),
            "stationID": int(kw.get("station_id", 0)),
            "txtfilterfromdate": kw.get("from_date") or "",
            "txtfiltertodate": kw.get("to_date") or "",
            "priorityIdCategory": int(kw.get("priority_id", 0)),
        },
    },
    "helpdesk-type": {
        "endpoint": "EssDashboard/GetHelpDeskDashboardTypeData",
        "method": "POST",
        "category": "admin-helpdesk",
        "description": "HelpDesk tickets grouped by type",
        "param_builder": lambda kw: {
            "departmentID": int(kw.get("department_id", 0)),
            "subDepartmentID": int(kw.get("sub_department_id", 0)),
            "stationID": int(kw.get("station_id", 0)),
            "txtfilterfromdate": kw.get("from_date") or "",
            "txtfiltertodate": kw.get("to_date") or "",
            "categoryIdType": int(kw.get("category_id", 0)),
            "priorityIdType": int(kw.get("priority_id", 0)),
        },
    },
    "helpdesk-agent": {
        "endpoint": "EssDashboard/GetHelpDeskDashboardAgentData",
        "method": "POST",
        "category": "admin-helpdesk",
        "description": "HelpDesk tickets grouped by support agent",
        "param_builder": lambda kw: {
            "departmentID": int(kw.get("department_id", 0)),
            "subDepartmentID": int(kw.get("sub_department_id", 0)),
            "stationID": int(kw.get("station_id", 0)),
            "txtfilterfromdate": kw.get("from_date") or "",
            "txtfiltertodate": kw.get("to_date") or "",
            "agentIds": str(kw.get("agent_ids", "")),
            "priorityIdAgent": int(kw.get("priority_id", 0)),
        },
    },
    # --- Recruitment & Evaluation Dashboards ---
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
            "searchCountry": int(kw.get("country_id", 0)),
            "searchProvince": int(kw.get("province_id", 0)),
            "searchCity": int(kw.get("city_id", 0)),
            "searchArea": int(kw.get("area_id", 0)),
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
            "searchCountry": int(kw.get("country_id", 0)),
            "searchProvince": int(kw.get("province_id", 0)),
            "searchCity": int(kw.get("city_id", 0)),
            "searchArea": int(kw.get("area_id", 0)),
            "searchJobTitleId": int(kw.get("job_title_id", 0)),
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
            "searchCountry": int(kw.get("country_id", 0)),
            "searchProvince": int(kw.get("province_id", 0)),
            "searchCity": int(kw.get("city_id", 0)),
            "searchArea": int(kw.get("area_id", 0)),
            "searchJobTitleId": int(kw.get("job_title_id", 0)),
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
    # --- Payroll & Salary Analytics Dashboards ---
    "payroll-trend": {
        "endpoint": "EssDashboard/GetPayrollTrend",
        "method": "GET",
        "category": "admin-payroll",
        "description": "Loans, advance salary, overtime, and salary-change trends",
    },
    "monthly-salary": {
        "endpoint": "EssDashboard/GetMonthlySalary",
        "method": "GET",
        "category": "admin-payroll",
        "description": "Monthly salary totals across company or filters",
        "param_builder": lambda kw: {
            "searchYear": int(kw.get("year") or _cur_year()),
            "searchDepartment": int(kw.get("department_id", 0)),
            "searchStation": int(kw.get("station_id", 0)),
            "searchCountry": int(kw.get("country_id", 0)),
            "searchProvince": int(kw.get("province_id", 0)),
            "searchCity": int(kw.get("city_id", 0)),
            "searchArea": int(kw.get("area_id", 0)),
        },
    },
    "salary-breakdown": {
        "endpoint": "EssDashboard/GetSalaryBreakdown",
        "method": "GET",
        "category": "admin-payroll",
        "description": "Salary component breakdown",
        "param_builder": lambda kw: _location_filters(
            month=int(kw.get("month", 0)),
            year=int(kw.get("year", 0)),
            department_id=int(kw.get("department_id", 0)),
            station_id=int(kw.get("station_id", 0)),
            country_id=int(kw.get("country_id", 0)),
            province_id=int(kw.get("province_id", 0)),
            city_id=int(kw.get("city_id", 0)),
            area_id=int(kw.get("area_id", 0)),
        ),
    },
    "yearly-salary": {
        "endpoint": "EssDashboard/GetYearlySalary",
        "method": "GET",
        "category": "admin-payroll",
        "description": "Yearly salary overview",
        "param_builder": lambda kw: {
            "searchDepartment": int(kw.get("department_id", 0)),
            "searchStation": int(kw.get("station_id", 0)),
            "searchCountry": int(kw.get("country_id", 0)),
            "searchProvince": int(kw.get("province_id", 0)),
            "searchCity": int(kw.get("city_id", 0)),
            "searchArea": int(kw.get("area_id", 0)),
        },
    },
    "station-wise": {
        "endpoint": "EssDashboard/GetStationWise",
        "method": "GET",
        "category": "admin-payroll",
        "description": "Station-wise payroll distribution",
        "param_builder": lambda kw: _location_filters(
            month=int(kw.get("month", 0)),
            year=int(kw.get("year", 0)),
            department_id=int(kw.get("department_id", 0)),
            station_id=int(kw.get("station_id", 0)),
        ),
    },
    "designation-wise": {
        "endpoint": "EssDashboard/GetDesignationWise",
        "method": "GET",
        "category": "admin-payroll",
        "description": "Designation-wise payroll distribution",
        "param_builder": lambda kw: _location_filters(
            month=int(kw.get("month", 0)),
            year=int(kw.get("year", 0)),
            department_id=int(kw.get("department_id", 0)),
            station_id=int(kw.get("station_id", 0)),
        ),
    },
    "department-wise": {
        "endpoint": "EssDashboard/GetDepartmentWise",
        "method": "GET",
        "category": "admin-payroll",
        "description": "Department-wise payroll distribution",
        "param_builder": lambda kw: _location_filters(
            month=int(kw.get("month", 0)),
            year=int(kw.get("year", 0)),
            department_id=int(kw.get("department_id", 0)),
            station_id=int(kw.get("station_id", 0)),
        ),
    },
    "top-stations": {
        "endpoint": "EssDashboard/GetTopStations",
        "method": "GET",
        "category": "admin-payroll",
        "description": "Top stations by payroll spend",
        "param_builder": lambda kw: _location_filters(
            month=int(kw.get("month", 0)),
            year=int(kw.get("year", 0)),
            department_id=int(kw.get("department_id", 0)),
            station_id=int(kw.get("station_id", 0)),
        ),
    },
    "top-departments": {
        "endpoint": "EssDashboard/GetTopDepartments",
        "method": "GET",
        "category": "admin-payroll",
        "description": "Top departments by payroll spend",
        "param_builder": lambda kw: _location_filters(
            month=int(kw.get("month", 0)),
            year=int(kw.get("year", 0)),
            department_id=int(kw.get("department_id", 0)),
            station_id=int(kw.get("station_id", 0)),
        ),
    },
    "top-designations": {
        "endpoint": "EssDashboard/GetTopDesignations",
        "method": "GET",
        "category": "admin-payroll",
        "description": "Top designations by payroll spend",
        "param_builder": lambda kw: _location_filters(
            month=int(kw.get("month", 0)),
            year=int(kw.get("year", 0)),
            department_id=int(kw.get("department_id", 0)),
            station_id=int(kw.get("station_id", 0)),
        ),
    },
    "statistics": {
        "endpoint": "EssDashboard/GetStatistics",
        "method": "GET",
        "category": "admin-payroll",
        "description": "Company payroll statistics summary",
        "param_builder": lambda kw: _location_filters(
            month=int(kw.get("month", 0)),
            year=int(kw.get("year", 0)),
            department_id=int(kw.get("department_id", 0)),
            station_id=int(kw.get("station_id", 0)),
        ),
    },
    "employees-by-salaries": {
        "endpoint": "EssDashboard/GetEmployeesBySalaries",
        "method": "GET",
        "category": "admin-payroll",
        "description": "Employee distribution across salary brackets",
        "param_builder": lambda kw: {
            "searchDepartment": int(kw.get("department_id", 0)),
            "searchSubDepartment": int(kw.get("sub_department_id", 0)),
            "searchStation": int(kw.get("station_id", 0)),
            "searchCountry": int(kw.get("country_id", 0)),
            "searchProvince": int(kw.get("province_id", 0)),
            "searchCity": int(kw.get("city_id", 0)),
            "searchArea": int(kw.get("area_id", 0)),
        },
    },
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


def fetch_dashboard_panel(client: FlowHCMClient, panel_name: str, **filters: Any) -> Dict[str, Any]:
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


def get_full_dashboard(client: FlowHCMClient) -> Dict[str, Any]:
    """Retrieve full ESS dashboard payload from /EssDashboard/GetDashBoardData."""
    return fetch_dashboard_panel(client, "overview")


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


def get_attendance_dashboard_summary(client: FlowHCMClient) -> Dict[str, Any]:
    """Retrieve high-level attendance counters from ESS dashboard."""
    return fetch_dashboard_panel(client, "attendance-summary")


def get_team_dashboard(client: FlowHCMClient) -> Dict[str, Any]:
    """Retrieve team presence and activity status."""
    return fetch_dashboard_panel(client, "team")


def get_company_attendance_summary(client: FlowHCMClient, **filters: Any) -> Dict[str, Any]:
    """Retrieve company-wide daily attendance summary."""
    return fetch_dashboard_panel(client, "company-attendance", **filters)


def get_company_quick_view(client: FlowHCMClient, **filters: Any) -> Dict[str, Any]:
    """Retrieve company-wide attendance quick view."""
    return fetch_dashboard_panel(client, "quick-view", **filters)


def get_helpdesk_dashboard(client: FlowHCMClient, breakdown: str = "overview", **filters: Any) -> Dict[str, Any]:
    """Retrieve HelpDesk dashboard overview or grouped breakdown."""
    panel = "helpdesk" if breakdown in ("", "overview") else f"helpdesk-{breakdown}"
    return fetch_dashboard_panel(client, panel, **filters)


def get_recruitment_dashboard(client: FlowHCMClient, **filters: Any) -> Dict[str, Any]:
    """Aggregate recruitment dashboard tiles (job requests, hiring, posts, interviews, evaluations)."""
    return {
        "pending_job_requests": fetch_dashboard_panel(client, "pending-job-requests", **filters),
        "hiring": fetch_dashboard_panel(client, "hiring", **filters),
        "job_posts": fetch_dashboard_panel(client, "job-posts", **filters),
        "upcoming_interviews": fetch_dashboard_panel(client, "upcoming-interviews", **filters),
        "todays_interviews": fetch_dashboard_panel(client, "todays-interviews", **filters),
        "pending_evaluations": fetch_dashboard_panel(client, "pending-evaluations", **filters),
    }


def get_payroll_stats_dashboard(client: FlowHCMClient, **filters: Any) -> Dict[str, Any]:
    """Aggregate payroll distribution and top-spend dashboard tiles."""
    return {
        "statistics": fetch_dashboard_panel(client, "statistics", **filters),
        "station_wise": fetch_dashboard_panel(client, "station-wise", **filters),
        "department_wise": fetch_dashboard_panel(client, "department-wise", **filters),
        "designation_wise": fetch_dashboard_panel(client, "designation-wise", **filters),
        "top_stations": fetch_dashboard_panel(client, "top-stations", **filters),
        "top_departments": fetch_dashboard_panel(client, "top-departments", **filters),
        "top_designations": fetch_dashboard_panel(client, "top-designations", **filters),
        "employees_by_salaries": fetch_dashboard_panel(client, "employees-by-salaries", **filters),
    }

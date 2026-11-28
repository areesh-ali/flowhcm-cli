"""Payroll and salary analytics dashboard panel definitions."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict


def _location_filters(kw: Dict[str, Any], *, include_month: bool = True, include_year: bool = True) -> Dict[str, Any]:
    params: Dict[str, Any] = {
        "searchDepartment": int(kw.get("department_id", 0)),
        "searchStation": int(kw.get("station_id", 0)),
        "searchCountry": int(kw.get("country_id", 0)),
        "searchProvince": int(kw.get("province_id", 0)),
        "searchCity": int(kw.get("city_id", 0)),
        "searchArea": int(kw.get("area_id", 0)),
    }
    if include_month:
        params["searchMonth"] = int(kw.get("month", 0))
    if include_year:
        params["searchYear"] = int(kw.get("year", 0))
    return params


def _payroll_panel(endpoint: str, description: str) -> Dict[str, Any]:
    return {
        "endpoint": endpoint,
        "method": "GET",
        "category": "admin-payroll",
        "description": description,
        "param_builder": lambda kw: _location_filters(kw),
    }


PAYROLL_PANELS: Dict[str, Dict[str, Any]] = {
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
        "param_builder": lambda kw: _location_filters(
            {**kw, "year": int(kw.get("year") or date.today().year)},
            include_month=False,
        ),
    },
    "salary-breakdown": _payroll_panel("EssDashboard/GetSalaryBreakdown", "Salary component breakdown"),
    "yearly-salary": {
        "endpoint": "EssDashboard/GetYearlySalary",
        "method": "GET",
        "category": "admin-payroll",
        "description": "Yearly salary overview",
        "param_builder": lambda kw: _location_filters(kw, include_month=False, include_year=False),
    },
    "station-wise": _payroll_panel("EssDashboard/GetStationWise", "Station-wise payroll distribution"),
    "designation-wise": _payroll_panel("EssDashboard/GetDesignationWise", "Designation-wise payroll distribution"),
    "department-wise": _payroll_panel("EssDashboard/GetDepartmentWise", "Department-wise payroll distribution"),
    "top-stations": _payroll_panel("EssDashboard/GetTopStations", "Top stations by payroll spend"),
    "top-departments": _payroll_panel("EssDashboard/GetTopDepartments", "Top departments by payroll spend"),
    "top-designations": _payroll_panel("EssDashboard/GetTopDesignations", "Top designations by payroll spend"),
    "statistics": _payroll_panel("EssDashboard/GetStatistics", "Company payroll statistics summary"),
    "employees-by-salaries": {
        "endpoint": "EssDashboard/GetEmployeesBySalaries",
        "method": "GET",
        "category": "admin-payroll",
        "description": "Employee distribution across salary brackets",
        "param_builder": lambda kw: {
            "searchSubDepartment": int(kw.get("sub_department_id", 0)),
            **_location_filters(kw, include_month=False, include_year=False),
        },
    },
}

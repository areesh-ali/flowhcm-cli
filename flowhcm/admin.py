"""Admin, HR Organization, Closing, and System Audit Log services for FlowHCM."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from flowhcm.client import FlowHCMClient
from flowhcm.models import DATE_FMT_API, parse_date


def _extract_rows(data: Any, *candidate_keys: str) -> List[Dict[str, Any]]:
    if not isinstance(data, dict):
        return []
    for k in candidate_keys:
        val = data.get(k)
        if isinstance(val, list):
            if val and isinstance(val[0], dict) and "Table" in val[0]:
                return [r for r in val[0]["Table"] if isinstance(r, dict)]
            return [r for r in val if isinstance(r, dict)]
    for val in data.values():
        if isinstance(val, list) and val and isinstance(val[0], dict):
            if "Table" in val[0]:
                return [r for r in val[0]["Table"] if isinstance(r, dict)]
            return [r for r in val if isinstance(r, dict)]
    return []


# ---------------------------------------------------------------------------
# Employee Directory & Account Admin
# ---------------------------------------------------------------------------

def list_employees(
    client: FlowHCMClient,
    page: int = 1,
    page_size: int = 30,
    name: str = "",
    code: str = "",
    department_id: int = 0,
    station_id: int = 0,
    status_id: int = 0,
) -> List[Dict[str, Any]]:
    """List employees in the directory via Employee/FillGrid."""
    query = {
        "pageIndexFilter": page,
        "pageSizeFilter": page_size,
        "cnic": "",
        "clientIDFilter": 0,
        "roleTemplate": 0,
        "documentExistFilter": 0,
        "employeeNameFilter": name,
        "userNameFilter": "",
        "employeeReportsToFilter": "",
        "departmentIDFilter": department_id,
        "subDepartmentIDFilter": 0,
        "designationIDFilter": 0,
        "employeeStatusFilter": 0,
        "statusIDFilter": status_id,
        "employeeGroupIDFilter": 0,
        "empCode": code,
        "stationID": station_id,
        "flagMark": 0,
        "isBlacklist": 0,
        "vendorIDFilter": 0,
    }
    data = client.post("Employee/FillGrid", json_data=query)
    return _extract_rows(data, "employee", "employees")


def get_employee_detail(
    client: FlowHCMClient,
    employee_id: int,
    for_rehire: bool = False,
) -> Dict[str, Any]:
    """Fetch detailed employee record via Employee/GetEmployeeData."""
    data = client.get(
        "Employee/GetEmployeeData",
        params={"employeeID": int(employee_id), "forRehire": str(for_rehire).lower()},
    )
    return data if isinstance(data, dict) else {"raw": data}


def unblock_user(
    client: FlowHCMClient,
    employee_id: int,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Unblock a locked-out employee account via Employee/unblockUser."""
    if dry_run:
        return True, f"DRY-RUN: Would unblock employee user #{employee_id}"
    status, resp = client.request(
        "Employee/unblockUser",
        method="POST",
        params={"EmployeeId": int(employee_id)},
        raw_data=b"",
    )
    ok = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", str(resp)) if isinstance(resp, dict) else str(resp)
    return ok, msg


# ---------------------------------------------------------------------------
# Organization: Departments, Holidays, Gazetted Holidays
# ---------------------------------------------------------------------------

def list_departments(
    client: FlowHCMClient,
    name: str = "",
    head_id: int = 0,
    status_id: int = 0,
    page: int = 1,
    page_size: int = 50,
) -> List[Dict[str, Any]]:
    """List company departments via Department/FillGrid."""
    params = {
        "departmentName": name,
        "departmentheadid": head_id,
        "statusID": status_id,
        "flagMark": 0,
        "pageIndex": page,
        "pageSize": page_size,
    }
    data = client.get("Department/FillGrid", params=params)
    return _extract_rows(data, "department", "departments")


def list_holidays(
    client: FlowHCMClient,
    year: int = 0,
    month: int = 0,
    name: str = "",
    page: int = 1,
    page_size: int = 50,
) -> List[Dict[str, Any]]:
    """List company holidays / off-days via Holiday/FillGrid."""
    params = {
        "announcementName": name,
        "yearID": year,
        "monthID": month,
        "flagMark": 0,
        "pageIndex": page,
        "pageSize": page_size,
    }
    data = client.get("Holiday/FillGrid", params=params)
    return _extract_rows(data, "holiday", "holidays")


def list_gazetted_holidays(
    client: FlowHCMClient,
    year: int = 0,
    month: int = 0,
    name: str = "",
    holiday_type: int = 0,
    page: int = 1,
    page_size: int = 50,
) -> List[Dict[str, Any]]:
    """List gazetted public holidays via GazzettedHoliday/FillGrid."""
    params = {
        "announcementName": name,
        "yearID": year,
        "monthID": month,
        "holidayType": holiday_type,
        "flagMark": 0,
        "pageIndex": page,
        "pageSize": page_size,
    }
    data = client.get("GazzettedHoliday/FillGrid", params=params)
    return _extract_rows(data, "gazzettedHoliday", "gazettedHoliday")


# ---------------------------------------------------------------------------
# System Logs & Audit
# ---------------------------------------------------------------------------

_LOG_ENDPOINTS = {
    "login": ("SystemLogs/FillGridForUserLastLogin", ("userLastLogin", "systemLogs")),
    "data": ("SystemLogs/FillGridForDataLog", ("dataLog", "systemLogs")),
    "exception": ("SystemLogs/FillGridForExceptionLog", ("exceptionLog", "systemLogs")),
}


def list_system_logs(
    client: FlowHCMClient,
    log_type: str = "login",
    page: int = 1,
    page_size: int = 30,
    start_date: str = "",
    end_date: str = "",
    employee_id: int = 0,
    user_name: str = "",
) -> List[Dict[str, Any]]:
    """Query FlowHCM system logs ('login', 'data', or 'exception')."""
    lt = log_type.strip().lower()
    if lt not in _LOG_ENDPOINTS:
        raise ValueError(f"Unknown log_type '{log_type}'. Expected: login, data, exception.")
    endpoint, keys = _LOG_ENDPOINTS[lt]
    query = {
        "pageIndex": page,
        "pageSize": page_size,
        "userName": user_name,
        "employeeCode": "",
        "ipAddress": "",
        "macAddress": "",
        "moduleID": 0,
        "logTypeID": 0,
        "screenResolution": "",
        "employeeid": employee_id,
        "startDate": start_date,
        "endDate": end_date,
        "flagmark": 0,
    }
    data = client.post(endpoint, json_data=query)
    return _extract_rows(data, *keys)


# ---------------------------------------------------------------------------
# Attendance & Payroll Closing / Amendment Views
# ---------------------------------------------------------------------------

def list_day_close(
    client: FlowHCMClient,
    page: int = 1,
    page_size: int = 30,
    from_date: str = "",
    to_date: str = "",
    employee_id: int = 0,
) -> List[Dict[str, Any]]:
    """List day-close records via DayClose/FillGridCloseday."""
    query = {
        "pageIndex": page,
        "pageSize": page_size,
        "employeeids": str(employee_id) if employee_id else "",
        "stationid": 0,
        "departmentId": 0,
        "dayclosedate": "",
        "dayFromDate": from_date,
        "dayToDate": to_date,
        "flagmark": 0,
    }
    data = client.post("DayClose/FillGridCloseday", json_data=query)
    return _extract_rows(data, "dayClose", "closeDay")


def list_month_close(
    client: FlowHCMClient,
    page: int = 1,
    page_size: int = 30,
    year: int = 0,
    month: int = 0,
    employee_id: int = 0,
) -> List[Dict[str, Any]]:
    """List month-close records via MonthClose/FillGridCloseMonth."""
    query = {
        "pageIndex": page,
        "pageSize": page_size,
        "employeeids": str(employee_id) if employee_id else "",
        "stationid": 0,
        "departmentId": 0,
        "payrollSetup": 0,
        "PayslipPeriod": 0,
        "monthFilter": month,
        "yearFilter": year,
        "startDateFilter": "",
        "endDateFilter": "",
        "flagmark": 0,
    }
    data = client.post("MonthClose/FillGridCloseMonth", json_data=query)
    return _extract_rows(data, "monthClose", "closeMonth")


def list_attendance_close(
    client: FlowHCMClient,
    page: int = 1,
    page_size: int = 30,
    year: int = 0,
    month: int = 0,
    employee_ids: str = "",
) -> List[Dict[str, Any]]:
    """List attendance-close records via AttendanceClose/FillGrid."""
    query = {
        "pageIndex": page,
        "pageSize": page_size,
        "fkEmployeeIds": employee_ids,
        "fkInActiveEmployeeIds": "",
        "intFlagMark": 0,
        "intPayslipPeriod": 0,
        "monthFilter": str(month) if month else "0",
        "yearFilter": str(year) if year else "0",
    }
    data = client.post("AttendanceClose/FillGrid", json_data=query)
    return _extract_rows(data, "attendanceClose")


def list_amend_attendance(
    client: FlowHCMClient,
    from_date: Optional[date | str] = None,
    to_date: Optional[date | str] = None,
    employee_ids: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """List attendance register records for amendment via AmmendAttendance/FillGrid."""
    today = date.today()
    fd = parse_date(from_date) if from_date else today.replace(day=1)
    td = parse_date(to_date) if to_date else today
    emp_ids = employee_ids if employee_ids is not None else str(client.auth.employee_id)
    query = {
        "fkEmployeeIds": emp_ids,
        "startDate": fd.strftime(DATE_FMT_API),
        "endDate": td.strftime(DATE_FMT_API),
        "noOfEmployee": len([x for x in emp_ids.split(",") if x.strip()]) or 1,
    }
    data = client.post("AmmendAttendance/FillGrid", json_data=query)
    return _extract_rows(data, "ammendAttendance", "attendance")


# ---------------------------------------------------------------------------
# Admin HR Actions (with dry_run support)
# ---------------------------------------------------------------------------

def send_missing_attendance_email(
    client: FlowHCMClient,
    employee_email: str,
    employee_name: str,
    att_date: date | str,
    attendance_id: int = 0,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Send a missing-attendance reminder email via EssDashboard/SendMissingAttendanceEmail."""
    dt = parse_date(att_date)
    dt_str = dt.strftime(DATE_FMT_API)
    if dry_run:
        return True, f"DRY-RUN: Would send missing-attendance email to {employee_name} <{employee_email}> for {dt_str}"
    status, resp = client.request(
        "EssDashboard/SendMissingAttendanceEmail",
        method="POST",
        params={
            "employeeEmail": employee_email,
            "employeeName": employee_name,
            "date": dt_str,
            "attendanceID": int(attendance_id),
        },
        raw_data=b"",
    )
    ok = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", "Email sent") if isinstance(resp, dict) else str(resp)
    return ok, msg


def send_absent_days_email(
    client: FlowHCMClient,
    employee_email: str,
    employee_name: str,
    att_date: date | str,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Send an absent-days reminder email via EssDashboard/SendAbsentDaysEmail."""
    dt = parse_date(att_date)
    dt_str = dt.strftime(DATE_FMT_API)
    if dry_run:
        return True, f"DRY-RUN: Would send absent-days email to {employee_name} <{employee_email}> for {dt_str}"
    status, resp = client.request(
        "EssDashboard/SendAbsentDaysEmail",
        method="POST",
        params={
            "employeeEmail": employee_email,
            "employeeName": employee_name,
            "date": dt_str,
        },
        raw_data=b"",
    )
    ok = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", "Email sent") if isinstance(resp, dict) else str(resp)
    return ok, msg


def update_leave_quota(
    client: FlowHCMClient,
    year_id: int,
    employee_ids: str = "",
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Trigger leave quota recalculation/update via LeaveQuota/UpdateLeaveQuoata."""
    if dry_run:
        return True, f"DRY-RUN: Would update leave quota for year_id={year_id}, employees={employee_ids or 'all'}"
    status, resp = client.request(
        "LeaveQuota/UpdateLeaveQuoata",
        method="POST",
        params={"yearid": int(year_id), "employeeIds": employee_ids},
        raw_data=b"",
    )
    ok = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", "Leave quota updated") if isinstance(resp, dict) else str(resp)
    return ok, msg

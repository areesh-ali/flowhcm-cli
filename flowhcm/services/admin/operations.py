"""Holiday calendars, closing periods, system audit logs, and HR admin actions."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from flowhcm.core.protocols import FlowHCMTransport
from flowhcm.core.response import execute_action, extract_table_rows
from flowhcm.models import DATE_FMT_API, parse_date

_LOG_ENDPOINTS = {
    "login": ("SystemLogs/FillGridForUserLastLogin", ("userLastLogin", "systemLogs")),
    "data": ("SystemLogs/FillGridForDataLog", ("dataLog", "systemLogs")),
    "exception": ("SystemLogs/FillGridForExceptionLog", ("exceptionLog", "systemLogs")),
}


def list_holidays(
    client: FlowHCMTransport,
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
    return extract_table_rows(client.get("Holiday/FillGrid", params=params), "holiday", "holidays")


def list_gazetted_holidays(
    client: FlowHCMTransport,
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
    return extract_table_rows(client.get("GazzettedHoliday/FillGrid", params=params), "gazzettedHoliday", "gazettedHoliday")


def list_system_logs(
    client: FlowHCMTransport,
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
    return extract_table_rows(client.post(endpoint, json_data=query), *keys)


def list_day_close(
    client: FlowHCMTransport,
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
    return extract_table_rows(client.post("DayClose/FillGridCloseday", json_data=query), "dayClose", "closeDay")


def list_month_close(
    client: FlowHCMTransport,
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
    return extract_table_rows(client.post("MonthClose/FillGridCloseMonth", json_data=query), "monthClose", "closeMonth")


def list_attendance_close(
    client: FlowHCMTransport,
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
    return extract_table_rows(client.post("AttendanceClose/FillGrid", json_data=query), "attendanceClose")


def list_amend_attendance(
    client: FlowHCMTransport,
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
    return extract_table_rows(client.post("AmmendAttendance/FillGrid", json_data=query), "ammendAttendance", "attendance")


def send_missing_attendance_email(
    client: FlowHCMTransport,
    employee_email: str,
    employee_name: str,
    att_date: date | str,
    attendance_id: int = 0,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Send a missing-attendance reminder email via EssDashboard/SendMissingAttendanceEmail."""
    dt_str = parse_date(att_date).strftime(DATE_FMT_API)
    ok, msg, _ = execute_action(
        client,
        "EssDashboard/SendMissingAttendanceEmail",
        params={
            "employeeEmail": employee_email,
            "employeeName": employee_name,
            "date": dt_str,
            "attendanceID": int(attendance_id),
        },
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would send missing-attendance email to {employee_name} <{employee_email}> for {dt_str}",
        default_msg="Email sent",
    )
    return ok, msg


def send_absent_days_email(
    client: FlowHCMTransport,
    employee_email: str,
    employee_name: str,
    att_date: date | str,
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Send an absent-days reminder email via EssDashboard/SendAbsentDaysEmail."""
    dt_str = parse_date(att_date).strftime(DATE_FMT_API)
    ok, msg, _ = execute_action(
        client,
        "EssDashboard/SendAbsentDaysEmail",
        params={
            "employeeEmail": employee_email,
            "employeeName": employee_name,
            "date": dt_str,
        },
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would send absent-days email to {employee_name} <{employee_email}> for {dt_str}",
        default_msg="Email sent",
    )
    return ok, msg


def update_leave_quota(
    client: FlowHCMTransport,
    year_id: int,
    employee_ids: str = "",
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Trigger leave quota recalculation/update via LeaveQuota/UpdateLeaveQuoata."""
    ok, msg, _ = execute_action(
        client,
        "LeaveQuota/UpdateLeaveQuoata",
        params={"yearid": int(year_id), "employeeIds": employee_ids},
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would update leave quota for year_id={year_id}, employees={employee_ids or 'all'}",
        default_msg="Leave quota updated",
    )
    return ok, msg

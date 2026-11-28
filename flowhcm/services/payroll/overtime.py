"""Overtime hours calculation, listing, and submission services."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from flowhcm.core.protocols import FlowHCMTransport
from flowhcm.core.response import execute_action, extract_table_rows
from flowhcm.models import DATE_FMT_API, parse_date

OVERTIME_TYPE_KEYS = {
    "weekday": "weekdayOvertimeHours",
    "holiday": "holidayOvertimeHours",
    "gazetted": "gazzettedHolidayOvertimeHours",
    "gazzetted": "gazzettedHolidayOvertimeHours",
    "special": "specialHolidayOvertimeHours",
}


def get_overtime_hours_data(
    client: FlowHCMTransport,
    ot_date: date | str,
    employee_id: Optional[int] = None,
) -> Dict[str, Any]:
    """Fetch calculated OT hours and day classification (weekday/holiday/gazetted/special) for a date."""
    dt = parse_date(ot_date)
    emp_id = int(employee_id or client.auth.employee_id or 0)
    _, resp = client.request(
        "overtimeRequest/GetEmployeeOTHoursData",
        method="POST",
        params={"employeeID": emp_id, "otDate": dt.strftime(DATE_FMT_API)},
        raw_data=b"",
    )
    if not isinstance(resp, dict):
        return {}
    rows = resp.get("otHours") or []
    first = rows[0] if rows and isinstance(rows[0], dict) else {}
    ot_type = "weekday"
    if str(first.get("isGazzeted")) == "1":
        ot_type = "gazetted"
    elif str(first.get("isSpecial")) == "1":
        ot_type = "special"
    elif str(first.get("isHoliday")) == "1":
        ot_type = "holiday"
    return {
        "date": dt.strftime("%Y-%m-%d"),
        "ot_date": dt.strftime(DATE_FMT_API),
        "employee_id": emp_id,
        "detected_type": ot_type,
        "ot_hours": float(first.get("oTHours") or 0.0),
        "is_weekday": str(first.get("isWeekDay") or "0") == "1",
        "is_holiday": str(first.get("isHoliday") or "0") == "1",
        "is_gazetted": str(first.get("isGazzeted") or "0") == "1",
        "is_special": str(first.get("isSpecial") or "0") == "1",
        "raw": resp,
    }


def list_overtime_requests(
    client: FlowHCMTransport,
    page: int = 1,
    page_size: int = 50,
    employee_id: Optional[int] = None,
    approval_status_id: int = 0,
    title: str = "",
    year: int = 0,
    month: int = 0,
    from_date: str = "",
    to_date: str = "",
) -> List[Dict[str, Any]]:
    """List submitted overtime requests via overtimeRequest/FillGrid."""
    emp_filter = str(client.auth.employee_id) if employee_id is None else str(employee_id)
    query = {
        "requestIDFilter": 1,
        "titleFilter": title,
        "yearIDFilter": year,
        "monthIDFilter": month,
        "pageSizeFilter": page_size,
        "pageIndexFilter": page,
        "employeeidFilter": emp_filter,
        "approvalstatusIDFilter": approval_status_id,
        "flagMark": 0,
        "priorOvertimeCheck": 2,
        "datefilter": from_date,
        "Enddatefilter": to_date,
    }
    return extract_table_rows(client.post("overtimeRequest/FillGrid", json_data=query), "overtimeRequest")


def submit_overtime_request(
    client: FlowHCMTransport,
    ot_date: date | str,
    title: str,
    description: str = "",
    overtime_type: Optional[str] = None,
    hours: Optional[float] = None,
    is_prior: bool = False,
    send_email: bool = True,
    dry_run: bool = False,
) -> Tuple[bool, str, Optional[int], Dict[str, Any]]:
    """Submit an overtime request; auto-detects overtime type and hours when omitted."""
    dt = parse_date(ot_date)
    ot_date_api = dt.strftime(DATE_FMT_API)

    ot_info: Dict[str, Any] = {}
    if overtime_type is None or hours is None:
        ot_info = get_overtime_hours_data(client, dt)

    resolved_type = (overtime_type or ot_info.get("detected_type") or "weekday").strip().lower()
    if resolved_type not in OVERTIME_TYPE_KEYS:
        raise ValueError(f"Unknown overtime_type '{resolved_type}'. Expected: weekday, holiday, gazetted, special.")

    resolved_hours = float(hours if hours is not None else ot_info.get("ot_hours", 0.0))
    calculated_hours = float(ot_info.get("ot_hours", resolved_hours) if ot_info else resolved_hours)
    if resolved_hours <= 0:
        raise ValueError(f"Overtime hours must be > 0 (got {resolved_hours} for {ot_date_api}).")

    payload: Dict[str, Any] = {
        "fkEmployeeId": int(client.auth.employee_id),
        "title": title,
        "weekdayOvertimeHours": 0,
        "holidayOvertimeHours": 0,
        "gazzettedHolidayOvertimeHours": 0,
        "specialHolidayOvertimeHours": 0,
        "description": description or title,
        "overtimeRequestDate": ot_date_api,
        "isPriorOverTime": 1 if is_prior else 0,
        "calculatedOTHours": calculated_hours,
    }
    payload[OVERTIME_TYPE_KEYS[resolved_type]] = resolved_hours

    ok, msg, ot_id = execute_action(
        client,
        "overtimeRequest/InsertovertimeRequest",
        params={"employeeName": client.auth.employee_name},
        json_data=payload,
        dry_run=dry_run,
        dry_run_msg=f"DRY-RUN: Would submit {resolved_type} overtime ({resolved_hours}h) for {ot_date_api}",
        default_msg="Overtime request completed",
        id_keys=("overtimeRequestId", "overtimeRequestID"),
        strict_code_200=True,
    )

    if ok and not dry_run and send_email and ot_id:
        try:
            client.request(
                "overtimeRequest/SendEmail",
                method="POST",
                params={"RequestedID": ot_id, "payrollRouteTypeId": 3},
                raw_data=b"",
            )
        except Exception:
            pass

    return ok, msg, ot_id, payload

"""Data models and type definitions for FlowHCM."""

from __future__ import annotations

import calendar
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any, Iterable, List, Optional

DATE_FMT_API = "%d/%b/%Y"       # e.g. 05/Aug/2026
DATE_FMT_DASH = "%Y-%m-%d"      # e.g. 2026-08-05
DATE_FMT_HUMAN = "%d-%b-%Y"     # e.g. 05-Aug-2026

WEEKDAY_NAMES = {
    "mon": 0, "tue": 1, "wed": 2, "thu": 3, "fri": 4, "sat": 5, "sun": 6,
    "monday": 0, "tuesday": 1, "wednesday": 2, "thursday": 3,
    "friday": 4, "saturday": 5, "sunday": 6,
}


@dataclass
class ShiftConfig:
    sign_in: str = "18:00:00"
    sign_out: str = "03:00:00"
    overnight: bool = True
    company_start: str = "12:00:00 PM"
    company_end: str = "12:00:00 PM"
    company_out_start: str = "06:00:00 PM"
    company_out_end: str = "11:59:59 AM"


@dataclass
class DayAttendanceStatus:
    date_val: date
    day_str: str                 # "02-Nov"
    weekday_str: str             # "Mon"
    flag_name: str               # "Present", "Absent", "OFF", etc.
    flag_category_id: int        # 0=Present, 4=Absent, 8=Leave, 9=Upcoming, 99=OFF/Holiday
    actual_in: Optional[str] = None
    actual_out: Optional[str] = None
    worked_hours: Optional[str] = None
    raw_item: dict[str, Any] = field(default_factory=dict)

    @property
    def is_absent(self) -> bool:
        return self.flag_name.lower() == "absent" or self.flag_category_id == 4

    @property
    def is_present(self) -> bool:
        return self.flag_name.lower() == "present" or self.flag_category_id == 0

    @property
    def is_off(self) -> bool:
        return self.flag_name.lower() == "off" or self.flag_category_id == 99

    @property
    def is_upcoming(self) -> bool:
        return self.flag_name.lower() == "upcomingdays" or self.flag_category_id == 9


@dataclass
class AttendanceRequestRecord:
    request_id: int
    attendance_date: str
    status: str
    reason: str
    reason_type: str = ""
    raw_data: dict[str, Any] = field(default_factory=dict)


@dataclass
class LeaveBalance:
    leave_type_id: int
    leave_type_name: str
    quota_id: int
    entitled: float
    taken: float
    pending: float
    balance: float
    accrual_id: int = 2
    raw_data: dict[str, Any] = field(default_factory=dict)


@dataclass
class LeaveRequestRecord:
    master_id: int
    leave_type_name: str
    from_date: str
    to_date: str
    status: str
    reason: str
    raw_data: dict[str, Any] = field(default_factory=dict)


@dataclass
class ApprovalRouteStep:
    employee_name: str
    status_name: str
    action: str
    comments: str
    requested_for: str = ""
    requested_by: str = ""
    raw_data: dict[str, Any] = field(default_factory=dict)


@dataclass
class TeamMember:
    name: str
    image: str = ""
    employee_id: int = 0
    raw_data: dict[str, Any] = field(default_factory=dict)


@dataclass
class ManagerRecord:
    name: str
    image: str = ""
    raw_data: dict[str, Any] = field(default_factory=dict)


@dataclass
class PayslipRecord:
    month: str
    year: str
    employee_id: str
    expected: bool
    password_protected: bool
    station_id: str = "0"
    department_id: str = "0"
    payroll_setup_id: str = "0"
    raw_data: dict[str, Any] = field(default_factory=dict)


@dataclass
class ExpenseRecord:
    master_id: int
    expense_date: str
    category_name: str
    amount: float
    status: str
    description: str = ""
    is_paid: bool = False
    raw_data: dict[str, Any] = field(default_factory=dict)


@dataclass
class TicketRecord:
    ticket_id: int
    ticket_code: str
    title: str
    category: str
    activity: str
    priority: str
    status: str
    created_on: str = ""
    raw_data: dict[str, Any] = field(default_factory=dict)


@dataclass
class PendingApprovalItem:
    request_id: int
    request_type: str  # Attendance, Leave, Expense, Ticket
    employee_name: str
    submission_date: str
    details: str
    raw_data: dict[str, Any] = field(default_factory=dict)


@dataclass
class CelebrationItem:
    employee_name: str
    event_type: str  # Birthday or Work Anniversary
    event_date: str
    details: str = ""
    raw_data: dict[str, Any] = field(default_factory=dict)


@dataclass
class NotificationItem:
    notification_id: int
    title: str
    message: str
    created_on: str
    is_read: bool = False
    raw_data: dict[str, Any] = field(default_factory=dict)



# ---------------------------------------------------------------------------
# Date Helpers
# ---------------------------------------------------------------------------

def parse_date(value: str | date) -> date:
    """Parse various date formats into datetime.date."""
    if isinstance(value, date):
        return value
    value = str(value).strip()
    if "(" in value:
        value = value.split("(")[0].strip()

    formats = (
        "%Y-%m-%d", "%d/%m/%Y", "%d/%b/%Y", "%d-%b-%Y", "%d-%B-%Y",
        "%d-%b-%y", "%d-%B-%y", "%Y/%m/%d", "%d.%m.%Y"
    )
    for fmt in formats:
        try:
            return datetime.strptime(value, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Could not parse date: '{value}'. Expected YYYY-MM-DD or DD/Mon/YYYY.")


def parse_int_ranges(spec: str) -> list[int]:
    """Parse integer ranges e.g. '1-5,10,15-20' -> [1, 2, 3, 4, 5, 10, 15, 16, 17, 18, 19, 20]."""
    out: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            a, b = part.split("-", 1)
            start, end = int(a), int(b)
            if end < start:
                start, end = end, start
            out.update(range(start, end + 1))
        else:
            out.add(int(part))
    return sorted(out)


def parse_weekdays(spec: str) -> set[int]:
    """Parse weekday specifications like 'mon-fri' or 'mon,wed,fri' into integer set (Mon=0)."""
    spec = spec.strip().lower()
    if not spec:
        return set(range(7))
    out: set[int] = set()
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            a, b = part.split("-", 1)
            if a not in WEEKDAY_NAMES or b not in WEEKDAY_NAMES:
                raise ValueError(f"Unknown weekday in range '{part}'. Options: {', '.join(WEEKDAY_NAMES.keys())}")
            start, end = WEEKDAY_NAMES[a], WEEKDAY_NAMES[b]
            if end < start:
                out.update(range(start, 7))
                out.update(range(0, end + 1))
            else:
                out.update(range(start, end + 1))
        else:
            if part not in WEEKDAY_NAMES:
                raise ValueError(f"Unknown weekday '{part}'. Options: {', '.join(WEEKDAY_NAMES.keys())}")
            out.add(WEEKDAY_NAMES[part])
    return out


def generate_month_dates(year: int, month: int, days: Optional[list[int]] = None, weekdays: Optional[set[int]] = None) -> list[date]:
    """Generate calendar dates for a given month, filtering by day numbers and/or weekdays."""
    _, last_day = calendar.monthrange(year, month)
    valid_days = [d for d in days if 1 <= d <= last_day] if days else list(range(1, last_day + 1))
    weekdays_filter = weekdays if weekdays is not None else set(range(7))
    result: list[date] = []
    for d in valid_days:
        dt = date(year, month, d)
        if dt.weekday() in weekdays_filter:
            result.append(dt)
    return result


def generate_range_dates(start: date, end: date, weekdays: Optional[set[int]] = None) -> list[date]:
    """Generate date range from start to end inclusive, filtered by weekdays."""
    if end < start:
        raise ValueError("--to date must be on or after --from date.")
    weekdays_filter = weekdays if weekdays is not None else set(range(7))
    result: list[date] = []
    cur = start
    while cur <= end:
        if cur.weekday() in weekdays_filter:
            result.append(cur)
        cur += timedelta(days=1)
    return result

"""Unified Daily Cockpit (`today`) and Actionable Manager/User Inbox (`inbox`) for FlowHCM."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

from flowhcm.approvals import (
    get_pending_approvals,
    get_pending_attendance_approvals,
    get_pending_expense_approvals,
    get_pending_payroll_approvals,
    get_pending_performance_approvals,
    get_pending_recruitment_approvals,
)
from flowhcm.attendance import (
    get_last_sync_time,
    get_missing_attendance_days,
    get_today_attendance,
)
from flowhcm.client import FlowHCMClient, TokenExpiredError
from flowhcm.dashboard import get_celebrations, get_user_profile
from flowhcm.leave import get_leave_balances
from flowhcm.notifications import get_notifications
from flowhcm.workplace import get_polls


def _safe_call(fn: Callable[[], Any], default: Any, warnings: List[str], label: str) -> Any:
    try:
        return fn()
    except TokenExpiredError:
        raise
    except Exception as exc:
        warnings.append(f"{label}: {exc}")
        return default


def get_today_snapshot(
    client: FlowHCMClient,
    year: Optional[int] = None,
    month: Optional[int] = None,
) -> Dict[str, Any]:
    """Build a single consolidated daily cockpit snapshot for the current employee."""
    now = datetime.now()
    yr = year or now.year
    mo = month or now.month
    warnings: List[str] = []

    profile = _safe_call(lambda: get_user_profile(client), {}, warnings, "profile")
    today_att = _safe_call(lambda: get_today_attendance(client), {}, warnings, "today_attendance")
    last_sync = _safe_call(lambda: get_last_sync_time(client), {}, warnings, "last_sync")
    missing_days, absent_statuses = _safe_call(
        lambda: get_missing_attendance_days(client, yr, mo),
        ([], []),
        warnings,
        "missing_attendance",
    )
    leave_balances = _safe_call(lambda: get_leave_balances(client), [], warnings, "leave_balances")
    notifications = _safe_call(lambda: get_notifications(client, include_all=False), [], warnings, "notifications")
    approvals = _safe_call(
        lambda: get_pending_approvals(client),
        {
            "attendance": [],
            "leave": [],
            "expense": [],
            "ticket": [],
            "payroll": [],
            "performance": [],
            "recruitment": [],
        },
        warnings,
        "approvals",
    )
    polls = _safe_call(lambda: get_polls(client, include_closed=False), [], warnings, "polls")
    celebrations = _safe_call(lambda: get_celebrations(client), [], warnings, "celebrations")

    unread_notifs = [n for n in notifications if not n.is_read]
    approval_counts = {k: len(v) for k, v in approvals.items()}
    approval_total = sum(approval_counts.values())

    return {
        "date": now.strftime("%Y-%m-%d"),
        "year": yr,
        "month": mo,
        "profile": profile,
        "today_attendance": today_att,
        "last_sync": last_sync,
        "missing_days": [d.strftime("%Y-%m-%d") for d in missing_days],
        "absent_days_count": len(absent_statuses),
        "leave_balances": [
            {
                "leave_type": b.leave_type_name,
                "entitled": b.entitled,
                "taken": b.taken,
                "pending": b.pending,
                "balance": b.balance,
            }
            for b in leave_balances
        ],
        "unread_notifications_count": len(unread_notifs),
        "notifications": [
            {
                "id": n.notification_id,
                "title": n.title,
                "message": n.message,
                "created_on": n.created_on,
                "is_read": n.is_read,
            }
            for n in notifications[:10]
        ],
        "pending_approvals_counts": approval_counts,
        "pending_approvals_total": approval_total,
        "open_polls_count": len(polls),
        "celebrations": [
            {
                "employee_name": c.employee_name,
                "event_type": c.event_type,
                "event_date": c.event_date,
                "details": c.details,
            }
            for c in celebrations[:10]
        ],
        "warnings": warnings,
    }


def format_today_oneline(snapshot: Dict[str, Any]) -> str:
    """Format a compact one-line status string suitable for tmux, shell prompts, or menu bars."""
    missing = len(snapshot.get("missing_days", []))
    unread = snapshot.get("unread_notifications_count", 0)
    approvals = snapshot.get("pending_approvals_total", 0)
    polls = snapshot.get("open_polls_count", 0)
    parts = [
        f"miss:{missing}",
        f"inbox:{approvals}",
        f"notif:{unread}",
    ]
    if polls:
        parts.append(f"polls:{polls}")
    return "flowhcm[" + " ".join(parts) + "]"


def get_unified_inbox(
    client: FlowHCMClient,
    include_grid_fallback: bool = True,
    include_read_notifications: bool = False,
) -> Dict[str, Any]:
    """Build a unified actionable inbox across pending approvals and unread notifications."""
    warnings: List[str] = []
    approvals = _safe_call(
        lambda: get_pending_approvals(client),
        {
            "attendance": [],
            "leave": [],
            "expense": [],
            "ticket": [],
            "payroll": [],
            "performance": [],
            "recruitment": [],
        },
        warnings,
        "dashboard_approvals",
    )

    if include_grid_fallback:
        for key, fn in (
            ("attendance", lambda: get_pending_attendance_approvals(client, page_size=20)),
            ("expense", lambda: get_pending_expense_approvals(client, page_size=20)),
            ("payroll", lambda: get_pending_payroll_approvals(client, page_size=20)),
            ("performance", lambda: get_pending_performance_approvals(client, page_size=20)),
            ("recruitment", lambda: get_pending_recruitment_approvals(client, page_size=20)),
        ):
            if not approvals.get(key):
                grid_items = _safe_call(fn, [], warnings, f"{key}_grid_approvals")
                if grid_items:
                    approvals[key] = grid_items

    notifications = _safe_call(
        lambda: get_notifications(client, include_all=include_read_notifications),
        [],
        warnings,
        "notifications",
    )
    if not include_read_notifications:
        notifications = [n for n in notifications if not n.is_read]

    total_approvals = sum(len(v) for v in approvals.values())
    return {
        "approvals": approvals,
        "notifications": notifications,
        "total_approvals": total_approvals,
        "total_notifications": len(notifications),
        "total_items": total_approvals + len(notifications),
        "warnings": warnings,
    }

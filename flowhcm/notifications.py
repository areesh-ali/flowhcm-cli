"""Notifications and alerts service for FlowHCM."""

from __future__ import annotations

from typing import Any, Dict, Iterable, List, Tuple

from flowhcm.client import FlowHCMClient
from flowhcm.models import NotificationItem


def _emp_id_int(client: FlowHCMClient) -> int:
    raw = client.auth.employee_id
    if isinstance(raw, int):
        return raw
    s = str(raw or "").strip()
    return int(s) if s.isdigit() else 0


def _parse_notifications(data: Any) -> List[NotificationItem]:
    items: List[Any] = []
    if isinstance(data, list):
        items = data
    elif isinstance(data, dict):
        for key in ("notifications", "notification", "lstNotification", "data", "Table"):
            val = data.get(key)
            if isinstance(val, list):
                items = val
                break

    results: List[NotificationItem] = []
    for row in items:
        if not isinstance(row, dict):
            continue
        nid = int(row.get("pkNotificationID") or row.get("notificationId") or row.get("id") or 0)
        is_read_raw = row.get("isRead", row.get("readStatus", False))
        is_read = bool(is_read_raw) if not isinstance(is_read_raw, str) else is_read_raw.lower() in ("1", "true", "read")
        results.append(
            NotificationItem(
                notification_id=nid,
                title=row.get("title") or row.get("notificationTitle") or row.get("moduleName") or "Notification",
                message=row.get("description") or row.get("message") or row.get("notificationMessage") or "--",
                created_on=row.get("createdOn") or row.get("date") or row.get("notificationDate") or "--",
                is_read=is_read,
                notification_type=row.get("type") or row.get("moduleName") or "",
                raw_data=row,
            )
        )
    return results


def get_notifications(client: FlowHCMClient, include_all: bool = False) -> List[NotificationItem]:
    """Fetch unread/recent notifications or full notification history."""
    if include_all:
        data = client.get("Notification/GetAllNotification")
    else:
        data = client.get("Notification/GetNotification", params={"employeeid": _emp_id_int(client)})
    return _parse_notifications(data)


def mark_notifications_read(
    client: FlowHCMClient,
    notification_ids: Iterable[int],
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Mark one or more notification IDs as read via Notification/MarkNotificationRead."""
    ids = [str(int(i)) for i in notification_ids]
    if not ids:
        return False, "No notification IDs provided."
    id_str = ",".join(ids)
    if dry_run:
        return True, f"DRY-RUN: Would mark notification(s) {id_str} as read"

    status, resp = client.request(
        "Notification/MarkNotificationRead",
        method="POST",
        params={"notificationIDs": id_str},
        raw_data=b"",
    )
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", "Notifications marked as read") if isinstance(resp, dict) else str(resp)
    return success, msg


def mark_notified(client: FlowHCMClient, dry_run: bool = False) -> Tuple[bool, str]:
    """Acknowledge delivered alerts via Notification/MarkNotified."""
    if dry_run:
        return True, "DRY-RUN: Would mark alerts as notified"
    status, resp = client.request("Notification/MarkNotified", method="POST", raw_data=b"")
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", "Marked notified") if isinstance(resp, dict) else str(resp)
    return success, msg

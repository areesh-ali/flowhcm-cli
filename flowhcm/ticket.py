"""HelpDesk and Support Tickets management service for FlowHCM."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from flowhcm.client import FlowHCMClient
from flowhcm.models import TicketRecord


def list_tickets(
    client: FlowHCMClient,
    page: int = 1,
    page_size: int = 20,
    status_id: int = 0,
    priority_id: int = 0,
    category_id: int = 0,
    activity_id: int = 0,
) -> List[TicketRecord]:
    """Retrieve submitted support tickets."""
    grid_param = {
        "pageSize": page_size,
        "pageIndex": page,
        "flagmark": 0,
        "statusIDFilter": status_id,
        "PriorityFilter": priority_id,
        "ActivityFilter": str(activity_id),
        "CategoryFilter": str(category_id),
        "AddresseeType": 0,
        "Agents": 0,
        "EmployeeRaise": str(client.auth.employee_id),
        "ticketcode": "",
        "requestfilterid": 0,
        "tickettitle": "",
        "canceltickets": False,
        "ticketId": 0,
        "AuthKey": "",
    }
    data = client.post("TicketRequest/FillGrid", json_data=grid_param)
    records: List[TicketRecord] = []
    if isinstance(data, dict):
        raw_list = data.get("ticketrequest", [])
        if raw_list and isinstance(raw_list[0], list):
            raw_list = raw_list[0]
        for row in raw_list:
            records.append(
                TicketRecord(
                    ticket_id=row.get("pkHelpTicketId", 0),
                    ticket_code=row.get("ticketCode") or row.get("code") or "--",
                    title=row.get("title") or row.get("ticketTitle") or "--",
                    category=row.get("categoryName") or row.get("category") or "--",
                    activity=row.get("activityName") or row.get("activity") or "--",
                    priority=row.get("priorityName") or row.get("priority") or "Normal",
                    status=row.get("statusName") or row.get("status") or "Open",
                    created_on=row.get("createdOn") or row.get("date") or "",
                    raw_data=row,
                )
            )
    return records


def get_ticket_dropdowns(client: FlowHCMClient) -> Dict[str, Any]:
    """Fetch ticket categories, activities, priorities, and status values."""
    data = client.get("TicketRequest/GetTicketRequestDropDownData")
    return data if isinstance(data, dict) else {}


def submit_ticket(
    client: FlowHCMClient,
    title: str,
    description: str,
    category_id: int = 0,
    activity_id: int = 0,
    priority_id: int = 1,
    addressee_id: int = 0,
) -> Tuple[bool, str, Optional[int]]:
    """Submit a new support ticket."""
    payload = {
        "title": title,
        "description": description,
        "fkCategoryID": category_id,
        "fkActivityID": activity_id,
        "fkPriorityID": priority_id,
        "fkEmployeeID": int(client.auth.employee_id) if client.auth.employee_id.isdigit() else 0,
        "employeeName": client.auth.employee_name,
        "fkAddresseeID": addressee_id,
    }
    status, resp = client.request("TicketRequest/InsertTicket", method="POST", json_data=payload)
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = ""
    ticket_id = None
    if isinstance(resp, dict):
        msg = resp.get("message", "Ticket submitted successfully")
        infos = resp.get("informations", [])
        if infos and isinstance(infos, list):
            ticket_id = infos[0].get("pkHelpTicketId")
    else:
        msg = str(resp)

    return success, msg, ticket_id


def cancel_ticket(
    client: FlowHCMClient,
    ticket_id: int,
    remarks: str = "Cancelled by employee",
    ticket_name: str = "",
    auth_key: str = "",
) -> Tuple[bool, str]:
    """Cancel a support ticket."""
    params = {
        "ticketID": ticket_id,
        "ticketName": ticket_name,
        "remarks": remarks,
        "authKey": auth_key,
    }
    status, resp = client.request("TicketRequest/CancelTicket", method="POST", params=params, raw_data=b"")
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", "Ticket cancelled") if isinstance(resp, dict) else str(resp)
    return success, msg


def get_ticket_chats(client: FlowHCMClient, ticket_id: int) -> List[Dict[str, Any]]:
    """Retrieve chat message thread for a ticket."""
    params = {"ticketId": ticket_id}
    status, resp = client.request("TicketRequest/GetChats", method="POST", params=params, raw_data=b"")
    if status == 200 and isinstance(resp, dict):
        return resp.get("chats", [])
    return []


def send_ticket_chat(client: FlowHCMClient, ticket_id: int, message: str) -> Tuple[bool, str]:
    """Send a reply or follow-up note to a ticket thread."""
    payload = {
        "ticketId": ticket_id,
        "message": message,
        "senderId": int(client.auth.employee_id) if client.auth.employee_id.isdigit() else 0,
    }
    status, resp = client.request("TicketRequest/SaveChat", method="POST", json_data=payload)
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", "Message sent") if isinstance(resp, dict) else str(resp)
    return success, msg

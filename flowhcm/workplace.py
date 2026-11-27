"""Workplace services: Polls, Desk Booking, and Org Chart for FlowHCM."""

from __future__ import annotations

from datetime import date
from typing import Any, Dict, List, Optional, Tuple

from flowhcm.client import FlowHCMClient
from flowhcm.models import DATE_FMT_API, DeskBookingRecord, PollRecord, parse_date


def _emp_id_int(client: FlowHCMClient) -> int:
    raw = client.auth.employee_id
    if isinstance(raw, int):
        return raw
    s = str(raw or "").strip()
    return int(s) if s.isdigit() else 0


# ---------------------------------------------------------------------------
# Company Polls & Voting
# ---------------------------------------------------------------------------

def get_polls(client: FlowHCMClient, include_closed: bool = False) -> List[PollRecord]:
    """Retrieve open (and optionally closed) workplace polls."""
    data = client.post("EssDashboard/getPollsData", raw_data=b"")
    polls: List[PollRecord] = []
    if not isinstance(data, dict):
        return polls

    for p in data.get("openedpolls", []) or []:
        polls.append(
            PollRecord(
                poll_id=int(p.get("pkPollId") or p.get("pollId") or 0),
                title=p.get("pollTitle") or p.get("title") or p.get("question") or "Poll",
                status="Open",
                total_votes=int(p.get("totalVotes") or 0),
                raw_data=p,
            )
        )
    if include_closed:
        for p in data.get("closedpolls", []) or []:
            polls.append(
                PollRecord(
                    poll_id=int(p.get("pkPollId") or p.get("pollId") or 0),
                    title=p.get("pollTitle") or p.get("title") or p.get("question") or "Poll",
                    status="Closed",
                    total_votes=int(p.get("totalVotes") or 0),
                    raw_data=p,
                )
            )
    return polls


def get_poll_options(client: FlowHCMClient, poll_id: int) -> Dict[str, Any]:
    """Retrieve poll question metadata and voting options."""
    data = client.post("EssDashboard/getPollPopup", params={"pollId": poll_id}, raw_data=b"")
    return data if isinstance(data, dict) else {}


def vote_poll(client: FlowHCMClient, option_id: int, dry_run: bool = False) -> Tuple[bool, str]:
    """Submit a vote for a poll option ID."""
    if dry_run:
        return True, f"DRY-RUN: Would vote for poll option #{option_id}"
    status, resp = client.request("EssDashboard/UpdateVote", method="POST", params={"optionId": option_id}, raw_data=b"")
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", "Vote recorded") if isinstance(resp, dict) else str(resp)
    return success, msg


def undo_vote(client: FlowHCMClient, poll_id: int, dry_run: bool = False) -> Tuple[bool, str]:
    """Undo a previous vote on a poll."""
    if dry_run:
        return True, f"DRY-RUN: Would undo vote for poll #{poll_id}"
    status, resp = client.request("EssDashboard/UndoVote", method="POST", params={"pollId": poll_id}, raw_data=b"")
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", "Vote removed") if isinstance(resp, dict) else str(resp)
    return success, msg


# ---------------------------------------------------------------------------
# Desk Booking
# ---------------------------------------------------------------------------

def list_desk_requests(
    client: FlowHCMClient,
    page: int = 1,
    page_size: int = 20,
) -> List[DeskBookingRecord]:
    """List employee desk booking requests via Desk/fillGrid."""
    query = {
        "pageIndexFilter": page,
        "pageSizeFilter": page_size,
        "employeeIdFilter": _emp_id_int(client),
        "approvalStatusIdFilter": 0,
    }
    data = client.post("Desk/fillGrid", json_data=query)
    records: List[DeskBookingRecord] = []
    if isinstance(data, dict):
        desk_list = data.get("deskRequest", [{}])
        table = desk_list[0].get("Table", []) if desk_list and isinstance(desk_list[0], dict) else []
        for row in table:
            records.append(
                DeskBookingRecord(
                    request_id=int(row.get("pkDeskRequestMasterID") or row.get("deskRequestID") or 0),
                    office_name=row.get("officeName") or row.get("stationName") or "--",
                    floor_name=row.get("floorName") or "--",
                    seat_name=row.get("seatName") or row.get("deskName") or "--",
                    from_date=row.get("fromDate") or row.get("bookingDate") or "--",
                    to_date=row.get("toDate") or row.get("bookingDate") or "--",
                    status=row.get("approvalStatus") or row.get("status") or "Pending",
                    raw_data=row,
                )
            )
    return records


def get_desk_dropdowns(client: FlowHCMClient) -> Dict[str, Any]:
    """Fetch desk booking offices, floors, and rooms dropdowns."""
    data = client.get("Desk/GetDeskRequestDropDownData")
    return data if isinstance(data, dict) else {}


def get_room_seats(
    client: FlowHCMClient,
    office_id: int,
    floor_id: int,
    room_id: int,
    start_date: date | str,
    end_date: Optional[date | str] = None,
) -> Dict[str, Any]:
    """Fetch available seats in a room for a date range."""
    sd = parse_date(start_date).strftime(DATE_FMT_API)
    ed = parse_date(end_date or start_date).strftime(DATE_FMT_API)
    params = {
        "officeId": office_id,
        "floorId": floor_id,
        "roomId": room_id,
        "startDate": sd,
        "endDate": ed,
    }
    data = client.get("Desk/fillRoomSeatsDesign", params=params)
    return data if isinstance(data, dict) else {}


def submit_desk_request(
    client: FlowHCMClient,
    office_id: int,
    floor_id: int,
    room_id: int,
    seat_id: int,
    start_date: date | str,
    end_date: Optional[date | str] = None,
    remarks: str = "Booked via FlowHCM CLI",
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Submit a desk booking request."""
    sd = parse_date(start_date).strftime(DATE_FMT_API)
    ed = parse_date(end_date or start_date).strftime(DATE_FMT_API)
    model = {
        "fkEmployeeId": _emp_id_int(client),
        "fkOfficeId": office_id,
        "fkFloorId": floor_id,
        "fkRoomId": room_id,
        "fkSeatId": seat_id,
        "fromDate": sd,
        "toDate": ed,
        "remarks": remarks,
    }
    if dry_run:
        return True, f"DRY-RUN: Would book seat #{seat_id} (office={office_id}, floor={floor_id}, room={room_id}) {sd} -> {ed}"

    status, resp = client.request("Desk/InsertDeskRequest", method="POST", json_data=model)
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", "Desk booking submitted") if isinstance(resp, dict) else str(resp)
    return success, msg


def cancel_desk_request(
    client: FlowHCMClient,
    request_id: int,
    comments: str = "Cancelled by user",
    dry_run: bool = False,
) -> Tuple[bool, str]:
    """Cancel a desk booking request."""
    if dry_run:
        return True, f"DRY-RUN: Would cancel desk request #{request_id}"
    params = {
        "deskRequestMasterID": request_id,
        "employeeID": _emp_id_int(client),
        "employeeName": client.auth.employee_name,
        "comments": comments,
    }
    status, resp = client.request("Desk/CancelRequest", method="POST", params=params, raw_data=b"")
    success = status == 200 and isinstance(resp, dict) and resp.get("code") in (200, None)
    msg = resp.get("message", "Desk booking cancelled") if isinstance(resp, dict) else str(resp)
    return success, msg


# ---------------------------------------------------------------------------
# Organization Chart
# ---------------------------------------------------------------------------

def get_org_chart(
    client: FlowHCMClient,
    department_id: int = 0,
    station_id: int = 0,
) -> List[Dict[str, Any]]:
    """Fetch organization chart nodes via EssDashboard/GetORGChartData."""
    params = {
        "searchDepartment": department_id,
        "searchSubDepartment": 0,
        "searchStation": station_id,
        "searchDesignation": 0,
        "searchCountry": 0,
        "searchProvince": 0,
        "searchCity": 0,
        "searchArea": 0,
    }
    data = client.get("EssDashboard/GetORGChartData", params=params)
    if isinstance(data, dict):
        return data.get("orgChart", []) or []
    return []

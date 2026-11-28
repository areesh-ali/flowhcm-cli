"""Shared DRY response parsing, table extraction, and action execution helpers."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Sequence, Tuple

from flowhcm.core.protocols import FlowHCMTransport

DEFAULT_ID_KEYS: Tuple[str, ...] = (
    "attendanceRequestID",
    "attendanceRequestId",
    "overtimeRequestId",
    "overtimeRequestID",
    "advanceSalaryId",
    "loanRequestId",
    "exemptionRequestID",
    "pkExemptionRequestID",
    "leaveRequestID",
    "leaveRequestMasterID",
    "expenseRequestID",
    "pkExpenseRequestMasterID",
    "ticketId",
    "pkHelpTicketId",
    "trainingRequestID",
    "requestId",
    "requestID",
)


def is_api_success(status: int, resp: Any, *, strict_code_200: bool = False) -> bool:
    """Return True when HTTP status is 200 and FlowHCM JSON envelope indicates success."""
    if status != 200 or not isinstance(resp, dict):
        return False
    allowed = (200,) if strict_code_200 else (200, None)
    return resp.get("code") in allowed


def extract_response_message(
    resp: Any,
    default_msg: str = "Request completed",
    id_keys: Sequence[str] = DEFAULT_ID_KEYS,
) -> Tuple[str, Optional[int]]:
    """Extract human-readable message and optional created record ID from FlowHCM response."""
    if not isinstance(resp, dict):
        return str(resp), None
    infos = resp.get("informations") or []
    info0 = infos[0] if infos and isinstance(infos[0], dict) else {}
    msg = info0.get("message") or resp.get("message") or default_msg
    record_id: Optional[int] = None
    for key in id_keys:
        val = info0.get(key) if key in info0 else resp.get(key)
        if val not in (None, ""):
            try:
                record_id = int(val)
                break
            except (TypeError, ValueError):
                pass
    return str(msg), record_id


def extract_table_rows(data: Any, *candidate_keys: str) -> List[Dict[str, Any]]:
    """Extract row dicts from FlowHCM FillGrid envelopes (handles nested [{'Table': [...]}])."""
    if not isinstance(data, dict):
        return []
    for key in candidate_keys:
        val = data.get(key)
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


def extract_approval_route(status: int, resp: Any, *route_keys: str) -> List[Dict[str, Any]]:
    """Extract approval route steps from FlowHCM *ApprovalRouteData responses."""
    if status != 200 or not isinstance(resp, dict):
        return []
    keys = route_keys or ("leaveApprovalRoute", "payrollApprovalRoute")
    for key in keys:
        val = resp.get(key)
        if isinstance(val, list):
            return [r for r in val if isinstance(r, dict)]
    return []


def execute_action(
    client: FlowHCMTransport,
    endpoint: str,
    *,
    method: str = "POST",
    params: Optional[Dict[str, Any]] = None,
    json_data: Any = None,
    raw_data: Optional[bytes] = b"",
    dry_run: bool = False,
    dry_run_msg: str = "",
    default_msg: str = "Request completed",
    id_keys: Sequence[str] = DEFAULT_ID_KEYS,
    strict_code_200: bool = False,
) -> Tuple[bool, str, Optional[int]]:
    """Execute a FlowHCM mutation request with uniform dry-run and response handling."""
    if dry_run:
        return True, dry_run_msg or f"DRY-RUN: Would invoke {endpoint}", None
    effective_raw = None if json_data is not None else raw_data
    status, resp = client.request(
        endpoint,
        method=method,
        params=params,
        json_data=json_data,
        raw_data=effective_raw,
    )
    ok = is_api_success(status, resp, strict_code_200=strict_code_200)
    msg, rid = extract_response_message(resp, default_msg=default_msg, id_keys=id_keys)
    return ok, msg, rid

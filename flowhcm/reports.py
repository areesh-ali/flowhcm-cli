"""Unified Reporting & Export engine across FlowHCM Attendance, Leave, Expense, HelpDesk, and Payroll."""

from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from flowhcm.client import FlowHCMClient
from flowhcm.models import DATE_FMT_API, parse_date


REPORT_CATALOG: Dict[str, Dict[str, Any]] = {
    "attendance-absent": {
        "endpoint": "attendanceReport/FillAbsentReport",
        "download_pdf": "attendanceReport/DownloadAbsentReport",
        "download_xlsx": "attendanceReport/DownloadExcelAbsentReport",
        "result_key": "absentReport",
        "description": "Absent days and deduction report",
    },
    "attendance-late": {
        "endpoint": "attendanceReport/FillLateReport",
        "download_pdf": "attendanceReport/DownloadLateComersReport",
        "download_xlsx": "attendanceReport/DownloadExcelLateComersReport",
        "result_key": "lateReport",
        "description": "Late comers attendance report",
    },
    "attendance-early": {
        "endpoint": "attendanceReport/FillEarlyLeaverReport",
        "download_pdf": "attendanceReport/DownloadEarlyLeaverReport",
        "download_xlsx": "attendanceReport/DownloadExcelEarlyLeaversReport",
        "result_key": "earlyLeaverReport",
        "description": "Early leavers report",
    },
    "attendance-missing": {
        "endpoint": "attendanceReport/FillMissingAttendanceReport",
        "download_pdf": "attendanceReport/DownloadMissingAttendanceReport",
        "download_xlsx": "attendanceReport/DownloadExcelMissingAttendanceReport",
        "result_key": "missingAttendanceReport",
        "description": "Missing punch / attendance report",
    },
    "leave-balance": {
        "endpoint": "LeaveReport/FillLeaveBalanceReport",
        "download_pdf": "LeaveReport/DownloadLeaveBalanceReport",
        "download_xlsx": "LeaveReport/DownloadExcelEmployeeLeaveBalance",
        "result_key": "leaveBalanceReport",
        "description": "Employee leave balance report",
    },
    "leave-ledger": {
        "endpoint": "LeaveReport/FillLeaveLedgerReport",
        "download_pdf": "LeaveReport/DownloadLeaveLedgerReport",
        "download_xlsx": "LeaveReport/DownloadExcelEmployeeLeaveLedger",
        "result_key": "leaveLedgerReport",
        "description": "Detailed leave accrual & usage ledger",
    },
    "expense-summary": {
        "endpoint": "expenseReport/FillReport",
        "download_pdf": "ExpenseReport/DownloadExpenseSummaryReport",
        "download_xlsx": "ExpenseReport/DownloadExcelExpenseSummaryReport",
        "result_key": "html",
        "description": "Expense reimbursement summary",
    },
    "helpdesk-status": {
        "endpoint": "HelpdeskReport/FillReport",
        "download_pdf": "HelpdeskReport/downloadPDFTicketStatusReport",
        "download_xlsx": "HelpdeskReport/downloadExcelTicketStatusReport",
        "result_key": "lstTicketStatus",
        "description": "HelpDesk ticket status report",
    },
    "payroll-salary-history": {
        "endpoint": "PayrollReport/FillReport",
        "download_pdf": "payrollReport/DownloadPDFSalaryHistoryReport",
        "download_xlsx": "payrollReport/DownloadExcelSalaryHistoryReport",
        "result_key": "salaryhistoryReport",
        "description": "Employee salary history",
    },
    "payroll-pf-ledger": {
        "endpoint": None,
        "download_pdf": "payrollReport/DownloadPFLedgerReport",
        "download_xlsx": "payrollReport/DownloadExcelPFLedgerReport",
        "result_key": None,
        "description": "Provident Fund (PF) ledger export",
    },
    "payroll-gratuity-ledger": {
        "endpoint": None,
        "download_pdf": "payrollReport/DownloadGratuityLedgerReport",
        "download_xlsx": "payrollReport/DownloadExcelGratuityLedgerReport",
        "result_key": None,
        "description": "Gratuity ledger export",
    },
    "payroll-loan-ledger": {
        "endpoint": None,
        "download_pdf": "payrollReport/DownloadLoanLedgerReport",
        "download_xlsx": "payrollReport/DownloadExcelLoanLedgerReport",
        "result_key": None,
        "description": "Employee loan ledger export",
    },
}


def build_report_query(
    client: FlowHCMClient,
    from_date: Optional[date | str] = None,
    to_date: Optional[date | str] = None,
    page: int = 1,
    page_size: int = 100,
) -> Dict[str, Any]:
    """Construct standard FlowHCM report query payload scoped to the current employee."""
    today = date.today()
    fd = parse_date(from_date) if from_date else today.replace(day=1)
    td = parse_date(to_date) if to_date else today
    return {
        "pageIndexFilter": page,
        "pageSizeFilter": page_size,
        "employeeid": str(client.auth.employee_id),
        "employeeIds": str(client.auth.employee_id),
        "fromDate": fd.strftime(DATE_FMT_API),
        "toDate": td.strftime(DATE_FMT_API),
        "startDateFilter": fd.strftime(DATE_FMT_API),
        "endDateFilter": td.strftime(DATE_FMT_API),
        "monthFilter": td.strftime("%B"),
        "yearFilter": str(td.year),
    }


def run_report(
    client: FlowHCMClient,
    report_name: str,
    from_date: Optional[date | str] = None,
    to_date: Optional[date | str] = None,
    page: int = 1,
    page_size: int = 100,
) -> Tuple[List[Dict[str, Any]], Dict[str, Any]]:
    """Execute a tabular report endpoint and return (rows, raw_response)."""
    spec = REPORT_CATALOG.get(report_name)
    if not spec:
        raise ValueError(f"Unknown report '{report_name}'. Available: {', '.join(sorted(REPORT_CATALOG))}")
    ep = spec.get("endpoint")
    if not ep:
        raise ValueError(f"Report '{report_name}' is download-only (use --format pdf or xlsx).")

    query = build_report_query(client, from_date=from_date, to_date=to_date, page=page, page_size=page_size)
    data = client.post(ep, json_data=query)
    if not isinstance(data, dict):
        return [], {"raw": data}

    key = spec.get("result_key")
    rows = data.get(key) if key else None
    if isinstance(rows, list):
        return [r for r in rows if isinstance(r, dict)], data
    for k, v in data.items():
        if isinstance(v, list):
            return [r for r in v if isinstance(r, dict)], data
    return [], data


def download_report(
    client: FlowHCMClient,
    report_name: str,
    fmt: str = "pdf",
    from_date: Optional[date | str] = None,
    to_date: Optional[date | str] = None,
    out_path: Optional[str | Path] = None,
) -> Tuple[Optional[Path], int]:
    """Download a report in PDF or XLSX format."""
    spec = REPORT_CATALOG.get(report_name)
    if not spec:
        raise ValueError(f"Unknown report '{report_name}'. Available: {', '.join(sorted(REPORT_CATALOG))}")

    fmt_l = fmt.lower()
    ep_key = "download_xlsx" if fmt_l in ("xlsx", "excel", "xls") else "download_pdf"
    ext = "xlsx" if ep_key == "download_xlsx" else "pdf"
    ep = spec.get(ep_key)
    if not ep:
        raise ValueError(f"Format '{fmt}' is not available for report '{report_name}'.")

    dest = Path(out_path) if out_path else Path.cwd() / f"{report_name}.{ext}"
    if dest.is_dir():
        dest = dest / f"{report_name}.{ext}"

    query = build_report_query(client, from_date=from_date, to_date=to_date)
    params = {
        "currentEmployeeName": client.auth.employee_name,
        "isEmail": "false",
        "recipientName": "",
        "recipientEmail": "",
        "recipientMessage": "",
    }
    data, written, _ = client.download_file(ep, method="POST", params=params, json_data=query, out_path=dest)
    return written, len(data)

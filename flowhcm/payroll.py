"""Payroll and Payslip services for FlowHCM."""

from __future__ import annotations

import base64
from typing import Any, Dict, List, Optional

from flowhcm.client import FlowHCMClient
from flowhcm.models import PayslipRecord


def get_payslip_records(client: FlowHCMClient) -> List[PayslipRecord]:
    """Retrieve all available employee monthly payslip records from the ESS dashboard."""
    data = client.get("EssDashboard/getEmployeePaySlipDashboardData")
    results: List[PayslipRecord] = []

    if isinstance(data, dict):
        items = data.get("lstPayslip", [])
        for item in items:
            results.append(
                PayslipRecord(
                    month=item.get("month", ""),
                    year=str(item.get("year", "")),
                    employee_id=str(item.get("employeeId", client.auth.employee_id)),
                    expected=str(item.get("expected", "0")) == "1",
                    password_protected=str(item.get("passwordProtectedPayslip", "0")) == "1",
                    station_id=str(item.get("fkStationId", "0")),
                    department_id=str(item.get("fkDepartmentId", "0")),
                    payroll_setup_id=str(item.get("fkPayrollsetupId", "0")),
                    raw_data=item,
                )
            )
    return results


def get_monthly_salary_summary(client: FlowHCMClient) -> Dict[str, Any]:
    """Retrieve monthly salary calculation summary."""
    data = client.get("EssDashboard/GetMonthlySalary")
    return data if isinstance(data, dict) else {}


def validate_payslip_password(client: FlowHCMClient, password: str) -> bool:
    """Validate user password against protected payslips."""
    params = {"password": password}
    status, resp = client.request("EssDashboard/ValidatePasswordForPayslip", method="POST", params=params, raw_data=b"")
    if status == 200 and isinstance(resp, dict):
        return resp.get("code") == 200 or resp.get("success") is True
    return False


def build_payslip_viewer_url(
    client: FlowHCMClient,
    month: str,
    year: str | int,
    password: str = "",
) -> Optional[str]:
    """Construct the FlowHCM report viewer URL for a specific month and year."""
    records = get_payslip_records(client)
    target = None
    for r in records:
        if r.month.lower() == str(month).lower() and str(r.year) == str(year):
            target = r
            break

    if not target:
        return None

    # Base64 encode employeeId and password like FlowHCM's common.encodeData()
    encoded_emp = base64.b64encode(str(client.auth.employee_id).encode("utf-8")).decode("utf-8")
    encoded_pass = base64.b64encode(password.encode("utf-8")).decode("utf-8") if password else ""

    params = [
        ("pageIndex", "1"),
        ("pageSize", "1"),
        ("ei", encoded_emp),
        ("pi", encoded_pass),
        ("payslipPeriodID", "1"),
        ("monthID", target.month),
        ("yearID", str(target.year)),
        ("startDateID", "01-January-2020"),
        ("endDateID", "01-January-2020"),
        ("reportType", "payslip"),
        ("paySlipTypeID", "1,2,3,4"),
        ("Expected", "1" if target.expected else "0"),
        ("PayScheduleId", "1"),
        ("PayScheduleIntervalId", "0"),
        ("PageBreakAfteremp", "2"),
    ]
    query_str = "&".join(f"{k}={v}" for k, v in params)
    return f"{client.auth.origin}/#/payrollReportViewer?{query_str}"

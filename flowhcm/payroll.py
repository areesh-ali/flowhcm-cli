"""Payroll, Payslips, Tax Certificates, and Salary Analytics services for FlowHCM."""

from __future__ import annotations

import base64
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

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


def get_salary_breakdown(client: FlowHCMClient, month: int = 0, year: int = 0) -> List[Dict[str, Any]]:
    """Retrieve salary breakdown components from EssDashboard/GetSalaryBreakdown."""
    params = {
        "searchMonth": month,
        "searchYear": year,
        "searchDepartment": 0,
        "searchStation": 0,
        "searchCountry": 0,
        "searchProvince": 0,
        "searchCity": 0,
        "searchArea": 0,
    }
    data = client.get("EssDashboard/GetSalaryBreakdown", params=params)
    if isinstance(data, dict):
        return data.get("salaryBreakdownDashboard", []) or []
    return []


def get_yearly_salary(client: FlowHCMClient) -> List[Dict[str, Any]]:
    """Retrieve yearly salary trend from EssDashboard/GetYearlySalary."""
    params = {
        "searchDepartment": 0,
        "searchStation": 0,
        "searchCountry": 0,
        "searchProvince": 0,
        "searchCity": 0,
        "searchArea": 0,
    }
    data = client.get("EssDashboard/GetYearlySalary", params=params)
    if isinstance(data, dict):
        return data.get("yearlySalaryDashboard", []) or []
    return []


def get_payroll_trend(client: FlowHCMClient) -> Dict[str, Any]:
    """Retrieve loan, advance salary, overtime, and salary-change trends."""
    data = client.get("EssDashboard/GetPayrollTrend")
    return data if isinstance(data, dict) else {}


def get_salary_history(client: FlowHCMClient, page: int = 1, page_size: int = 20) -> List[Dict[str, Any]]:
    """Retrieve employee salary history report via PayrollReport/FillReport."""
    query = {
        "pageIndexFilter": page,
        "pageSizeFilter": page_size,
        "employeeid": str(client.auth.employee_id),
    }
    data = client.post("PayrollReport/FillReport", json_data=query)
    if isinstance(data, dict):
        return data.get("salaryhistoryReport", []) or []
    return []


def get_loan_dropdowns(client: FlowHCMClient) -> Dict[str, Any]:
    """Retrieve loan report dropdown metadata."""
    data = client.get("payrollReport/GetLoanDropDownData")
    return data if isinstance(data, dict) else {}


def validate_payslip_password(client: FlowHCMClient, password: str) -> bool:
    """Validate user password against protected payslips."""
    params = {"userpassword": password}
    status, resp = client.request("EssDashboard/ValidatePasswordForPayslip", method="GET", params=params)
    if status == 200 and isinstance(resp, dict):
        return resp.get("code") == 200 or resp.get("success") is True
    return False


def _find_payslip_record(client: FlowHCMClient, month: str, year: str | int) -> Optional[PayslipRecord]:
    for r in get_payslip_records(client):
        if r.month.lower() == str(month).lower() and str(r.year) == str(year):
            return r
    return None


def build_payslip_viewer_url(
    client: FlowHCMClient,
    month: str,
    year: str | int,
    password: str = "",
) -> Optional[str]:
    """Construct the FlowHCM report viewer URL for a specific month and year."""
    target = _find_payslip_record(client, month, year)
    if not target:
        return None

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


def download_payslip_pdf(
    client: FlowHCMClient,
    month: str,
    year: str | int,
    out_path: Optional[str | Path] = None,
    password: str = "",
    pdf_password: str = "",
) -> Tuple[Optional[Path], int]:
    """Download a monthly payslip PDF via /payrollReport/DownloadPayslipReport."""
    target = _find_payslip_record(client, month, year)
    if not target:
        raise ValueError(f"No payslip record found for {month} {year}.")

    if target.password_protected and password and not validate_payslip_password(client, password):
        raise ValueError("Invalid payslip password provided.")

    dest = Path(out_path) if out_path else Path.cwd() / f"payslip_{target.month}_{target.year}.pdf"
    if dest.is_dir():
        dest = dest / f"payslip_{target.month}_{target.year}.pdf"

    gridparams = {
        "pageIndexFilter": 1,
        "pageSizeFilter": 1000,
        "employeeid": str(client.auth.employee_id),
        "payslipPeriodFilter": "1",
        "monthFilter": target.month,
        "yearFilter": str(target.year),
        "startDateFilter": "01-January-2020",
        "endDateFilter": "01-January-2020",
        "reportType": "payslip",
        "fileType": "PDF",
        "paySlipTypeID": "1,2,3,4",
        "isexpected": "1" if target.expected else "0",
        "payrollSetupFilter": target.payroll_setup_id,
        "PayScheduleId": "1",
        "PayScheduleIntervalId": "0",
        "PageBreakAfteremp": "2",
        "Piecework": "",
        "Format": "",
        "protectedPassword": password,
        "PayslipFormat": "",
        "FontSize": 10,
    }
    params = {
        "currentEmployeeName": client.auth.employee_name,
        "isEmail": "false",
        "recipientName": "",
        "recipientEmail": "",
        "pdfPassword": pdf_password,
        "recipientMessage": "",
    }
    data, written, _ = client.download_file(
        "payrollReport/DownloadPayslipReport",
        method="POST",
        params=params,
        json_data=gridparams,
        out_path=dest,
    )
    return written, len(data)


def download_tax_certificate(
    client: FlowHCMClient,
    fiscal_year_id: int = 0,
    fiscal_year: str = "",
    out_path: Optional[str | Path] = None,
) -> Tuple[Optional[Path], int]:
    """Download annual employee tax certificate PDF via /payrollReport/DownloadTaxCertificate."""
    suffix = fiscal_year.replace("/", "-").replace(" ", "_") if fiscal_year else str(fiscal_year_id or "latest")
    dest = Path(out_path) if out_path else Path.cwd() / f"tax_certificate_{suffix}.pdf"
    if dest.is_dir():
        dest = dest / f"tax_certificate_{suffix}.pdf"

    gridparams = {
        "pageIndexFilter": 1,
        "pageSizeFilter": 1000,
        "employeeid": str(client.auth.employee_id),
        "reportType": "taxcertificate",
        "employeedepartmentid": "0",
        "employeestationid": "0",
        "fiscalyearid": str(fiscal_year_id),
        "fiscalYear": fiscal_year,
        "inActiveEmployee": "false",
        "depositDate": "",
        "nbpTreasury": "",
        "branch": "",
        "challan": "",
        "monthlyTaxBreakUp": "true",
    }
    params = {
        "currentEmployeeName": client.auth.employee_name,
        "isEmail": "false",
        "recipientName": "",
        "recipientEmail": "",
        "recipientMessage": "",
    }
    data, written, _ = client.download_file(
        "payrollReport/DownloadTaxCertificate",
        method="POST",
        params=params,
        json_data=gridparams,
        out_path=dest,
    )
    return written, len(data)

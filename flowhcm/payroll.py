"""Backward-compatible facade for FlowHCM Payslips, Tax Certificates, and Salary Analytics."""

from flowhcm.services.payroll.payslips import (
    build_payslip_viewer_url,
    download_payslip_pdf,
    download_tax_certificate,
    get_loan_dropdowns,
    get_monthly_salary_summary,
    get_payroll_trend,
    get_payslip_records,
    get_salary_breakdown,
    get_salary_history,
    get_yearly_salary,
    validate_payslip_password,
)

__all__ = [
    "get_payslip_records",
    "get_monthly_salary_summary",
    "get_salary_breakdown",
    "get_yearly_salary",
    "get_payroll_trend",
    "get_salary_history",
    "get_loan_dropdowns",
    "validate_payslip_password",
    "build_payslip_viewer_url",
    "download_payslip_pdf",
    "download_tax_certificate",
]

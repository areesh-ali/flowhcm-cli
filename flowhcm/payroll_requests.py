"""Backward-compatible facade for FlowHCM Overtime, Advance Salary, and Loan Request services."""

from flowhcm.services.payroll.overtime import (
    OVERTIME_TYPE_KEYS,
    get_overtime_hours_data,
    list_overtime_requests,
    submit_overtime_request,
)
from flowhcm.services.payroll.requests import (
    cancel_payroll_request,
    get_advance_salary_dropdowns,
    get_advance_salary_history,
    get_loan_adjustment_dropdowns,
    get_loan_balance,
    get_payroll_approval_route,
    list_advance_salary_requests,
    list_loan_adjustments,
    list_loan_requests,
    submit_advance_salary_request,
    submit_loan_request,
)

__all__ = [
    "OVERTIME_TYPE_KEYS",
    "get_overtime_hours_data",
    "list_overtime_requests",
    "submit_overtime_request",
    "get_advance_salary_dropdowns",
    "get_advance_salary_history",
    "list_advance_salary_requests",
    "submit_advance_salary_request",
    "get_loan_balance",
    "list_loan_requests",
    "submit_loan_request",
    "get_loan_adjustment_dropdowns",
    "list_loan_adjustments",
    "get_payroll_approval_route",
    "cancel_payroll_request",
]

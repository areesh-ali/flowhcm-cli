"""Approvals and manager workflow service package for FlowHCM."""

from flowhcm.services.approvals.actions import (
    APPROVAL_DECIDERS,
    dispatch_approval,
    process_attendance_approval,
    process_employee_approval,
    process_expense_approval,
    process_leave_approval,
    process_payroll_approval,
    process_performance_approval,
    process_recruitment_approval,
    process_training_approval,
)
from flowhcm.services.approvals.queries import (
    get_pending_approvals,
    get_pending_attendance_approvals,
    get_pending_expense_approvals,
    get_pending_payroll_approvals,
    get_pending_performance_approvals,
    get_pending_recruitment_approvals,
)

__all__ = [
    "APPROVAL_DECIDERS",
    "dispatch_approval",
    "get_pending_approvals",
    "get_pending_attendance_approvals",
    "get_pending_expense_approvals",
    "get_pending_payroll_approvals",
    "get_pending_performance_approvals",
    "get_pending_recruitment_approvals",
    "process_leave_approval",
    "process_attendance_approval",
    "process_expense_approval",
    "process_training_approval",
    "process_employee_approval",
    "process_payroll_approval",
    "process_performance_approval",
    "process_recruitment_approval",
]

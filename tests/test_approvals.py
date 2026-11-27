"""Unit tests for Approvals and Manager workflow service."""

import unittest
from unittest.mock import MagicMock

from flowhcm.approvals import (
    get_pending_approvals,
    get_pending_attendance_approvals,
    get_pending_expense_approvals,
    process_attendance_approval,
    process_employee_approval,
    process_expense_approval,
    process_leave_approval,
    process_training_approval,
)
from flowhcm.client import FlowHCMClient
from flowhcm.config import AuthConfig
from flowhcm.models import PendingApprovalItem


class TestApprovalsService(unittest.TestCase):

    def setUp(self):
        auth = AuthConfig(
            token="DUMMY_TOKEN",
            client_id="TEST_CLIENT",
            current_user="9999",
            employee_id=1001,
            employee_name="Manager User",
        )
        self.client = FlowHCMClient(auth)

    def test_pending_approval_item_model(self):
        item = PendingApprovalItem(
            request_id=101,
            request_type="Leave",
            employee_name="Subordinate Employee",
            submission_date="2026-11-20",
            details="Annual Leave (3 days)",
        )
        self.assertEqual(item.request_id, 101)
        self.assertEqual(item.request_type, "Leave")

    def test_get_pending_approvals_categorization(self):
        mock_response = {
            "approveDasboardAttendance": [
                {
                    "attendanceRequestID": 55,
                    "employeeName": "Ali Khan",
                    "attendanceDate": "18-Nov-2026",
                    "reason": "Traffic jam",
                }
            ],
            "approveDasboard": [
                {
                    "leaveRequestID": 88,
                    "employeeName": "Sara Ahmed",
                    "fromDate": "22-Nov-2026",
                    "leaveType": "Sick Leave",
                    "daysCount": 1,
                }
            ],
            "ticketRequestsData": [
                {
                    "pkHelpTicketId": 120,
                    "employeeName": "Usman Tariq",
                    "createdOn": "24-Nov-2026",
                    "title": "Email server error",
                }
            ],
        }
        self.client.get = MagicMock(return_value=mock_response)

        results = get_pending_approvals(self.client)
        self.assertEqual(len(results["attendance"]), 1)
        self.assertEqual(results["attendance"][0].request_id, 55)
        self.assertEqual(len(results["leave"]), 1)
        self.assertEqual(results["leave"][0].request_id, 88)
        self.assertEqual(len(results["ticket"]), 1)
        self.assertEqual(results["ticket"][0].request_id, 120)

    def test_process_all_approval_types(self):
        self.client.request = MagicMock(return_value=(200, {"code": 200, "message": "Approved"}))

        ok, _ = process_leave_approval(self.client, request_id=88, action="Approved")
        self.assertTrue(ok)
        self.assertEqual(self.client.request.call_args[0][0], "leaveApproval/ApprovedRejectLeave")

        ok, _ = process_attendance_approval(self.client, request_id=55, action="Approved")
        self.assertTrue(ok)
        self.assertEqual(self.client.request.call_args[0][0], "TimeSheetApprovals/ApprovedRejectAttendance")

        ok, _ = process_expense_approval(self.client, request_id=66, action="Rejected")
        self.assertTrue(ok)
        self.assertEqual(self.client.request.call_args[0][0], "ExpenseApprovals/ApprovedRejectExpense")

        ok, _ = process_training_approval(self.client, request_id=77, action="Approved")
        self.assertTrue(ok)
        self.assertEqual(self.client.request.call_args[0][0], "TrainingApproval/ApprovedRejectTraining")

        ok, _ = process_employee_approval(self.client, request_id=45, action="Approved")
        self.assertTrue(ok)
        self.assertEqual(self.client.request.call_args[0][0], "EmployeeApprovals/ApproveRejectMultipleEmployeeRequests")

        ok_dry, msg_dry = process_attendance_approval(self.client, request_id=55, dry_run=True)
        self.assertTrue(ok_dry)
        self.assertIn("DRY-RUN", msg_dry)

    def test_grid_approval_queries(self):
        self.client.post = MagicMock(return_value={"attendanceApproval": [{"Table": [{"pkAttendanceRequestID": 9, "employeeName": "A", "reason": "R"}]}]})
        att = get_pending_attendance_approvals(self.client)
        self.assertEqual(len(att), 1)
        self.assertEqual(att[0].request_id, 9)

        self.client.post = MagicMock(return_value={"expenseApproval": [{"pkExpenseRequestMasterID": 19, "employeeName": "B", "amount": 500}]})
        exp = get_pending_expense_approvals(self.client)
        self.assertEqual(len(exp), 1)
        self.assertEqual(exp[0].request_id, 19)


if __name__ == "__main__":
    unittest.main()

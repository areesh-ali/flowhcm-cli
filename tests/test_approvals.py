"""Unit tests for Approvals and Manager workflow service."""

import unittest
from unittest.mock import MagicMock

from flowhcm.approvals import (
    get_pending_approvals,
    process_employee_approval,
    process_leave_approval,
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
            employee_id="1001",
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
        self.assertEqual(item.employee_name, "Subordinate Employee")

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
        self.assertEqual(results["attendance"][0].employee_name, "Ali Khan")

        self.assertEqual(len(results["leave"]), 1)
        self.assertEqual(results["leave"][0].request_id, 88)
        self.assertEqual(results["leave"][0].employee_name, "Sara Ahmed")

        self.assertEqual(len(results["ticket"]), 1)
        self.assertEqual(results["ticket"][0].request_id, 120)
        self.assertEqual(results["ticket"][0].employee_name, "Usman Tariq")

    def test_process_leave_approval(self):
        self.client.request = MagicMock(return_value=(200, {"code": 200, "message": "Leave request approved successfully"}))
        ok, msg = process_leave_approval(self.client, request_id=88, action="Approved", comments="Approved by manager")
        self.assertTrue(ok)
        self.assertIn("approved", msg.lower())

        call_args = self.client.request.call_args
        self.assertEqual(call_args[0][0], "leaveApproval/ApprovedRejectLeave")
        self.assertEqual(call_args[1]["params"]["action"], "Approved")

    def test_process_employee_approval(self):
        self.client.request = MagicMock(return_value=(200, {"code": 200, "message": "Request approved successfully"}))
        ok, msg = process_employee_approval(self.client, request_id=45, action="Approved")
        self.assertTrue(ok)
        self.assertIn("approved", msg.lower())

        call_args = self.client.request.call_args
        self.assertEqual(call_args[0][0], "EmployeeApprovals/ApproveRejectMultipleEmployeeRequests")
        self.assertEqual(call_args[1]["params"]["action"], "Approved")


if __name__ == "__main__":
    unittest.main()

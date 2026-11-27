"""Unit tests for Leave service: balances, sandwich check, submission, and auto-cancel."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

from flowhcm.client import FlowHCMClient
from flowhcm.config import AuthConfig
from flowhcm.leave import (
    cancel_leave_request,
    get_leave_balances,
    get_leave_day_count,
    get_leave_durations,
    get_leave_requests,
    resolve_leave_quota,
    submit_leave_request,
)


class TestLeaveService(unittest.TestCase):

    def setUp(self):
        auth = AuthConfig(
            token="TOK",
            client_id="CID",
            employee_id=1001,
            employee_name="Jane Doe",
            base_url="https://api.example.com/api",
        )
        self.client = FlowHCMClient(auth)

    def _mock_balances(self):
        return {
            "leaveBalance": [
                {
                    "pkLeaveTypeID": 1,
                    "leaveTypeName": "Annual Leave",
                    "employeeLeaveQuotaID": 10,
                    "leaveEntitled": 14,
                    "leaveTaken": 2,
                    "leavePending": 0,
                    "leavebalance": 12,
                    "LeaveAccuralId": 2,
                },
                {
                    "pkLeaveTypeID": 9,
                    "leaveTypeName": "Sick Leave",
                    "employeeLeaveQuotaID": 20,
                    "leaveEntitled": 8,
                    "leaveTaken": 1,
                    "leavePending": 0,
                    "leavebalance": 7,
                    "LeaveAccuralId": 2,
                },
            ]
        }

    def test_balances_and_quota_resolution(self):
        self.client.post = MagicMock(return_value=self._mock_balances())
        balances = get_leave_balances(self.client)
        self.assertEqual(len(balances), 2)
        self.assertEqual(resolve_leave_quota(self.client, "pto").leave_type_id, 1)
        self.assertEqual(resolve_leave_quota(self.client, "medical").leave_type_id, 9)
        self.assertIsNone(resolve_leave_quota(self.client, "nonexistent"))

    def test_leave_day_count_and_durations(self):
        self.client.request = MagicMock(
            return_value=(200, {"code": 200, "message": "OK", "informations": [{"clubCount": 3, "sandwichCount": 2}]})
        )
        res = get_leave_day_count(self.client, "2026-11-20", "2026-11-23", leave_type_id=1)
        self.assertEqual(res.club_count, 3.0)
        self.assertEqual(res.sandwich_count, 2.0)

        self.client.request = MagicMock(return_value=(200, {"leaveTypeDuration": [{"pkLeaveDurationID": 702, "durationName": "Full Day"}]}))
        durs = get_leave_durations(self.client, 1)
        self.assertEqual(len(durs), 1)
        self.assertEqual(durs[0]["durationName"], "Full Day")

    def test_submit_leave_with_attachment_and_dry_run(self):
        self.client.post = MagicMock(return_value=self._mock_balances())
        with tempfile.NamedTemporaryFile(suffix=".png", delete=False) as tf:
            tf.write(b"fake-png")
            img_path = Path(tf.name)
        try:
            ok_dry, msg_dry, lid_dry = submit_leave_request(
                self.client,
                leave_type_query="sick",
                from_date="2026-11-20",
                attachment_path=img_path,
                dry_run=True,
            )
            self.assertTrue(ok_dry)
            self.assertIsNone(lid_dry)
            self.assertIn("DRY-RUN", msg_dry)

            self.client.request = MagicMock(
                return_value=(200, {"code": 200, "informations": [{"leaveRequestID": 555}]})
            )
            ok, msg, lid = submit_leave_request(
                self.client,
                leave_type_query="sick",
                from_date="2026-11-20",
                attachment_path=img_path,
            )
            self.assertTrue(ok)
            self.assertEqual(lid, 555)
            first_call = self.client.request.call_args_list[0]
            self.assertEqual(first_call[0][0], "leaveRequest/InsertLeaveRequest")
            self.assertEqual(first_call[1]["json_data"]["extension"], "png")
            self.assertTrue(first_call[1]["json_data"]["fileData"])
        finally:
            if img_path.exists():
                img_path.unlink()

    def test_cancel_leave_auto_resolves_type_id(self):
        self.client.post = MagicMock(return_value={
            "leaveRequest": [
                {
                    "pkLeaveRequestMasterID": 300,
                    "leaveTypeName": "Annual Leave",
                    "fkLeaveType": 1,
                    "fromDate": "20/Nov/2026",
                    "toDate": "21/Nov/2026",
                    "status": "Pending",
                    "reason": "Trip",
                }
            ]
        })
        self.client.request = MagicMock(return_value=(200, {"code": 200, "message": "Cancelled"}))
        ok, _ = cancel_leave_request(self.client, 300)
        self.assertTrue(ok)
        self.assertEqual(self.client.request.call_args[1]["params"]["leaveTypeID"], 1)


if __name__ == "__main__":
    unittest.main()

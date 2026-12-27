"""Unit tests for attendance payload generation, missing detection, punch, and remote work."""

import unittest
from datetime import date
from unittest.mock import MagicMock

from flowhcm.attendance import (
    build_attendance_payload,
    get_missing_attendance_days,
    punch_attendance,
    submit_remote_work,
)
from flowhcm.client import FlowHCMClient
from flowhcm.config import AuthConfig
from flowhcm.models import AttendanceRequestRecord, DayAttendanceStatus, ShiftConfig


class TestAttendance(unittest.TestCase):

    def setUp(self):
        auth = AuthConfig(
            token="DUMMY_TOKEN",
            client_id="TEST_CLIENT",
            current_user="9999",
            employee_id=1234,
            employee_name="Test User",
            shift_in="09:00:00",
            shift_out="18:00:00",
            shift_overnight=False,
        )
        self.client = FlowHCMClient(auth)

    def test_build_attendance_payload_overnight(self):
        work_day = date(2026, 11, 1)
        shift = ShiftConfig(sign_in="18:00:00", sign_out="03:00:00", overnight=True)
        payload = build_attendance_payload(
            work_day,
            self.client,
            shift,
            reason="Project launch day",
            reason_type_id="3",
        )

        master = payload.get("CreateAttendanceRequestMasterRequest", [])
        self.assertEqual(len(master), 2)

        sign_in = master[0]
        self.assertEqual(sign_in["status"], "SignIn")
        self.assertEqual(sign_in["attendanceDate"], "01/Nov/2026")
        self.assertEqual(sign_in["requestDate"], "01/Nov/2026")
        self.assertEqual(sign_in["requestTime"], "18:00:00")
        self.assertEqual(sign_in["reason"], "Project launch day")
        self.assertEqual(sign_in["fkAttendanceReasonTypeID"], "3")

        sign_out = master[1]
        self.assertEqual(sign_out["status"], "SignOut")
        self.assertEqual(sign_out["attendanceDate"], "01/Nov/2026")
        self.assertEqual(sign_out["requestDate"], "02/Nov/2026")
        self.assertEqual(sign_out["requestTime"], "03:00:00")

        self.assertEqual(payload["employeeName"], "Test User")
        self.assertEqual(payload["isMultipleDayShift"], "1")

    def test_build_attendance_payload_same_day(self):
        work_day = date(2026, 11, 2)
        shift = ShiftConfig(sign_in="09:00:00", sign_out="18:00:00", overnight=False)
        payload = build_attendance_payload(work_day, self.client, shift)

        master = payload.get("CreateAttendanceRequestMasterRequest", [])
        self.assertEqual(master[0]["requestDate"], "02/Nov/2026")
        self.assertEqual(master[1]["requestDate"], "02/Nov/2026")
        self.assertEqual(payload["isMultipleDayShift"], "0")

    def test_submit_remote_work_uses_configured_shift_and_dry_run(self):
        ok_dry, msg_dry = submit_remote_work(self.client, work_day=date(2026, 11, 10), dry_run=True)
        self.assertTrue(ok_dry)
        self.assertIn("09:00:00 -> 18:00:00", msg_dry)

        self.client.request = MagicMock(return_value=(200, {
            "code": 200,
            "message": "Valid Request",
            "informations": [{"message": "Remote Work Request created successfully", "remoteWorkMasterId": 2614}],
        }))
        ok, msg = submit_remote_work(self.client, work_day=date(2026, 11, 10), remarks="WFH")
        self.assertTrue(ok)
        self.assertIn("2614", msg)
        self.assertEqual(self.client.request.call_args[0][0], "RemoteWorkRequest/InsertRemoteWorkRequest")
        payload = self.client.request.call_args[1]["json_data"]
        self.assertEqual(payload["AttendanceDate"], "10/Nov/2026")
        self.assertEqual(payload["InDate"], "10/Nov/2026")
        self.assertEqual(payload["OutDate"], "10/Nov/2026")
        self.assertEqual(payload["InTime"], "09:00:00")
        self.assertEqual(payload["OutTime"], "18:00:00")
        self.assertEqual(payload["Reason"], "WFH")
        self.assertEqual(payload["FileName"], "No File Selected")

    def test_punch_attendance_dry_run(self):
        ok, msg = punch_attendance(self.client, punch_type="in", work_from="Home", dry_run=True)
        self.assertTrue(ok)
        self.assertIn("DRY-RUN", msg)

    def test_missing_days_ignores_rejected_and_cancelled_requests(self):
        import flowhcm.attendance as att_mod
        orig_flags = att_mod.get_attendance_flags
        orig_reqs = att_mod.get_attendance_requests
        try:
            att_mod.get_attendance_flags = MagicMock(return_value=[
                DayAttendanceStatus(date(2026, 11, 2), "02-Nov", "Mon", "Absent", 4),
                DayAttendanceStatus(date(2026, 11, 3), "03-Nov", "Tue", "Absent", 4),
                DayAttendanceStatus(date(2026, 11, 4), "04-Nov", "Wed", "Absent", 4),
            ])
            att_mod.get_attendance_requests = MagicMock(return_value=[
                AttendanceRequestRecord(1, "02/Nov/2026", "Pending", "Forgot"),
                AttendanceRequestRecord(2, "03/Nov/2026", "Rejected", "Bad time"),
                AttendanceRequestRecord(3, "04/Nov/2026", "Cancelled", "Oops"),
            ])
            missing, _ = get_missing_attendance_days(self.client, 2026, 11)
            self.assertEqual(missing, [date(2026, 11, 3), date(2026, 11, 4)])
        finally:
            att_mod.get_attendance_flags = orig_flags
            att_mod.get_attendance_requests = orig_reqs


if __name__ == "__main__":
    unittest.main()

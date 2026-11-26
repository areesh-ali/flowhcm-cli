"""Unit tests for attendance payload generation and shift calculations."""

import unittest
from datetime import date

from flowhcm.attendance import build_attendance_payload
from flowhcm.client import FlowHCMClient
from flowhcm.config import AuthConfig
from flowhcm.models import ShiftConfig


class TestAttendance(unittest.TestCase):

    def setUp(self):
        auth = AuthConfig(
            token="DUMMY_TOKEN",
            client_id="TEST_CLIENT",
            current_user="9999",
            employee_id=1234,
            employee_name="Test User",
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
        self.assertEqual(sign_out["requestDate"], "02/Nov/2026")  # overnight!
        self.assertEqual(sign_out["requestTime"], "03:00:00")

        self.assertEqual(payload["employeeName"], "Test User")
        self.assertEqual(payload["isMultipleDayShift"], "1")

    def test_build_attendance_payload_same_day(self):
        work_day = date(2026, 11, 2)
        shift = ShiftConfig(sign_in="09:00:00", sign_out="18:00:00", overnight=False)
        payload = build_attendance_payload(work_day, self.client, shift)

        master = payload.get("CreateAttendanceRequestMasterRequest", [])
        self.assertEqual(master[0]["requestDate"], "02/Nov/2026")
        self.assertEqual(master[1]["requestDate"], "02/Nov/2026")  # same day!
        self.assertEqual(payload["isMultipleDayShift"], "0")


if __name__ == "__main__":
    unittest.main()

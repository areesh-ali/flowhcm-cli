"""Unit tests for payroll and team models and helpers."""

import unittest

from flowhcm.client import FlowHCMClient
from flowhcm.config import AuthConfig
from flowhcm.models import ManagerRecord, PayslipRecord, TeamMember
from flowhcm.payroll import build_payslip_viewer_url


class TestPayrollAndTeam(unittest.TestCase):

    def test_team_member_model(self):
        m = TeamMember(name="Alice Smith", employee_id=999999)
        self.assertEqual(m.name, "Alice Smith")
        self.assertEqual(m.employee_id, 999999)

    def test_manager_record_model(self):
        mgr = ManagerRecord(name="Alex Rivera")
        self.assertEqual(mgr.name, "Alex Rivera")

    def test_payslip_record_model(self):
        p = PayslipRecord(
            month="October",
            year="2026",
            employee_id="1001",
            expected=False,
            password_protected=True,
        )
        self.assertEqual(p.month, "October")
        self.assertEqual(p.year, "2026")
        self.assertFalse(p.expected)
        self.assertTrue(p.password_protected)


if __name__ == "__main__":
    unittest.main()

"""Unit tests for payroll, PDF/tax downloads, analytics, and team helpers."""

import base64
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

from flowhcm.client import FlowHCMClient
from flowhcm.config import AuthConfig
from flowhcm.models import ManagerRecord, PayslipRecord, TeamMember
from flowhcm.payroll import (
    build_payslip_viewer_url,
    download_payslip_pdf,
    download_tax_certificate,
    get_salary_breakdown,
    get_yearly_salary,
    validate_payslip_password,
)


class TestPayrollAndTeam(unittest.TestCase):

    def setUp(self):
        auth = AuthConfig(
            token="DUMMY",
            client_id="CID",
            employee_id=1001,
            employee_name="Jane Doe",
            origin="https://portal.example.com",
            base_url="https://api.example.com/api",
        )
        self.client = FlowHCMClient(auth)

    def test_team_and_manager_models(self):
        m = TeamMember(name="Alice Smith", employee_id=999999)
        self.assertEqual(m.name, "Alice Smith")
        mgr = ManagerRecord(name="Alex Rivera")
        self.assertEqual(mgr.name, "Alex Rivera")

    def test_payslip_record_and_viewer_url(self):
        self.client.get = MagicMock(return_value={
            "lstPayslip": [
                {
                    "month": "October",
                    "year": 2026,
                    "employeeId": 1001,
                    "expected": "0",
                    "passwordProtectedPayslip": "0",
                    "fkPayrollsetupId": "12",
                }
            ]
        })
        url = build_payslip_viewer_url(self.client, "October", 2026)
        self.assertIsNotNone(url)
        self.assertIn("payrollReportViewer", url)
        self.assertIn("monthID=October", url)

    def test_download_payslip_pdf_and_tax_cert(self):
        self.client.get = MagicMock(return_value={
            "lstPayslip": [
                {
                    "month": "November",
                    "year": 2026,
                    "employeeId": 1001,
                    "expected": "0",
                    "passwordProtectedPayslip": "0",
                    "fkPayrollsetupId": "12",
                }
            ]
        })
        pdf_bytes = b"%PDF-1.4\n%fake-payslip"
        self.client.request_raw = MagicMock(return_value=(200, pdf_bytes, {"content-type": "application/pdf"}))

        with tempfile.TemporaryDirectory() as td:
            out_file = Path(td) / "nov.pdf"
            written, size = download_payslip_pdf(self.client, "November", 2026, out_path=out_file)
            self.assertEqual(size, len(pdf_bytes))
            self.assertEqual(written.read_bytes(), pdf_bytes)

            b64 = base64.b64encode(b"%PDF-1.4\n%tax-cert").decode("ascii")
            self.client.request_raw = MagicMock(
                return_value=(200, f'{{"reportBytes": "{b64}"}}'.encode("utf-8"), {"content-type": "application/json"})
            )
            tax_written, tax_size = download_tax_certificate(self.client, fiscal_year="2025-2026", out_path=td)
            self.assertEqual(tax_written.name, "tax_certificate_2025-2026.pdf")
            self.assertTrue(tax_written.read_bytes().startswith(b"%PDF-1.4"))
            self.assertEqual(tax_size, len(b"%PDF-1.4\n%tax-cert"))

    def test_payroll_analytics_and_password(self):
        self.client.request = MagicMock(return_value=(200, {"code": 200, "success": True}))
        self.assertTrue(validate_payslip_password(self.client, "secret"))

        self.client.get = MagicMock(return_value={"salaryBreakdownDashboard": [{"head": "Basic", "amount": 1000}]})
        self.assertEqual(len(get_salary_breakdown(self.client, month=11, year=2026)), 1)

        self.client.get = MagicMock(return_value={"yearlySalaryDashboard": [{"year": 2026}]})
        self.assertEqual(len(get_yearly_salary(self.client)), 1)


if __name__ == "__main__":
    unittest.main()

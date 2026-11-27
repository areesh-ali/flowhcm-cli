"""Unit tests for Expense claims and reimbursement models."""

import tempfile
import unittest
from datetime import date
from pathlib import Path
from unittest.mock import MagicMock

from flowhcm.client import FlowHCMClient
from flowhcm.config import AuthConfig
from flowhcm.expense import (
    cancel_expense,
    download_expense_attachment,
    get_expense_detail,
    get_expense_types_by_category,
    list_expenses,
    submit_expense,
)
from flowhcm.models import ExpenseRecord


class TestExpenseService(unittest.TestCase):

    def setUp(self):
        # Use int employee_id matching real resolve_auth_config() output
        auth = AuthConfig(
            token="DUMMY_TOKEN",
            client_id="TEST_CLIENT",
            current_user="9999",
            employee_id=1001,
            employee_name="Test Employee",
        )
        self.client = FlowHCMClient(auth)

    def test_expense_record_model(self):
        rec = ExpenseRecord(
            master_id=101,
            expense_date="2026-11-15",
            category_name="Medical",
            amount=2500.0,
            status="Approved",
            description="Prescription medicines",
            is_paid=True,
        )
        self.assertEqual(rec.master_id, 101)
        self.assertEqual(rec.amount, 2500.0)
        self.assertTrue(rec.is_paid)

    def test_list_expenses_parsing_with_int_employee_id(self):
        mock_response = {
            "expenseRequest": [
                {
                    "pkExpenseRequestMasterID": 501,
                    "requestedDate": "12-Nov-2026",
                    "categoryName": "Business Development",
                    "amount": 4500.5,
                    "approvalStatus": "Pending",
                    "description": "Client meeting dinner",
                    "currencyCode": "USD",
                    "isPaid": 0,
                }
            ]
        }
        self.client.post = MagicMock(return_value=mock_response)

        expenses = list_expenses(self.client, page=1, page_size=10)
        self.assertEqual(len(expenses), 1)
        self.assertEqual(expenses[0].master_id, 501)
        self.assertEqual(expenses[0].amount, 4500.5)
        self.assertEqual(expenses[0].currency, "USD")
        self.assertEqual(self.client.post.call_args[1]["json_data"]["employeeidFilter"], 1001)

    def test_submit_expense_payload_with_attachment_and_dry_run(self):
        with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as tf:
            tf.write(b"%PDF-1.4 receipt")
            rpath = Path(tf.name)
        try:
            ok_dry, msg_dry, id_dry = submit_expense(
                self.client,
                expense_date=date(2026, 11, 20),
                category_id=8,
                type_id=2,
                amount=1500.0,
                description="Receipt test",
                attachment_path=rpath,
                dry_run=True,
            )
            self.assertTrue(ok_dry)
            self.assertIsNone(id_dry)
            self.assertIn("DRY-RUN", msg_dry)

            self.client.request = MagicMock(
                return_value=(200, {"code": 200, "message": "Success", "informations": [{"pkExpenseRequestMasterID": 999}]})
            )
            ok, msg, exp_id = submit_expense(
                self.client,
                expense_date=date(2026, 11, 20),
                category_id=8,
                type_id=2,
                amount=1500.0,
                description="Office stationery supplies",
                attachment_path=rpath,
            )
            self.assertTrue(ok)
            self.assertEqual(exp_id, 999)
            payload = self.client.request.call_args[1]["json_data"]
            self.assertEqual(payload["ExpenseModel"]["fkEmployeeId"], 1001)
            self.assertEqual(payload["ExpenseDetailModel"][0]["extension"], "pdf")
            self.assertTrue(payload["ExpenseDetailModel"][0]["fileData"])
        finally:
            if rpath.exists():
                rpath.unlink()

    def test_expense_detail_types_and_download(self):
        self.client.post = MagicMock(return_value={"expenseDetail": [{"amount": 100}]})
        det = get_expense_detail(self.client, 501)
        self.assertIn("expenseDetail", det)

        self.client.get = MagicMock(return_value={"expenseType": [{"typeId": 2}]})
        types = get_expense_types_by_category(self.client, 8, year=2026)
        self.assertIn("expenseType", types)

        self.client.download_file = MagicMock(return_value=(b"PDF", Path("/tmp/r.pdf"), {}))
        data, written = download_expense_attachment(self.client, "r.pdf", 501, is_detail_file=True)
        self.assertEqual(data, b"PDF")
        self.assertEqual(self.client.download_file.call_args[0][0], "Expense/DownloadExpenseDetailFile")

        ok_can, msg_can = cancel_expense(self.client, [501], dry_run=True)
        self.assertTrue(ok_can)
        self.assertIn("DRY-RUN", msg_can)


if __name__ == "__main__":
    unittest.main()

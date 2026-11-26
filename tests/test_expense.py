"""Unit tests for Expense claims and reimbursement models."""

import unittest
from datetime import date
from unittest.mock import MagicMock

from flowhcm.client import FlowHCMClient
from flowhcm.config import AuthConfig
from flowhcm.expense import (
    cancel_expense,
    get_expense_approval_route,
    get_expense_dropdowns,
    list_expenses,
    submit_expense,
)
from flowhcm.models import ApprovalRouteStep, ExpenseRecord


class TestExpenseService(unittest.TestCase):

    def setUp(self):
        auth = AuthConfig(
            token="DUMMY_TOKEN",
            client_id="TEST_CLIENT",
            current_user="9999",
            employee_id="1001",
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

    def test_list_expenses_parsing(self):
        mock_response = {
            "expenseRequest": [
                {
                    "pkExpenseRequestMasterID": 501,
                    "requestedDate": "12-Nov-2026",
                    "categoryName": "Business Development & Project Expenses",
                    "amount": 4500.5,
                    "approvalStatus": "Pending",
                    "description": "Client meeting dinner",
                    "isPaid": 0,
                }
            ]
        }
        self.client.post = MagicMock(return_value=mock_response)

        expenses = list_expenses(self.client, page=1, page_size=10)
        self.assertEqual(len(expenses), 1)
        self.assertEqual(expenses[0].master_id, 501)
        self.assertEqual(expenses[0].amount, 4500.5)
        self.assertEqual(expenses[0].status, "Pending")
        self.assertEqual(expenses[0].description, "Client meeting dinner")

    def test_submit_expense_payload(self):
        self.client.request = MagicMock(return_value=(200, {"code": 200, "message": "Success", "informations": [{"pkExpenseRequestMasterID": 999}]}))

        ok, msg, exp_id = submit_expense(
            self.client,
            expense_date=date(2026, 11, 20),
            category_id=8,
            type_id=2,
            amount=1500.0,
            description="Office stationery supplies",
        )
        self.assertTrue(ok)
        self.assertEqual(exp_id, 999)

        # Verify payload passed to request
        call_args = self.client.request.call_args
        self.assertEqual(call_args[0][0], "Expense/InsertExpense")
        payload = call_args[1]["json_data"]
        self.assertEqual(payload["ExpenseModel"]["fkExpenseCategoryId"], 8)
        self.assertEqual(payload["ExpenseDetailModel"][0]["amount"], 1500.0)
        self.assertEqual(payload["ExpenseDetailModel"][0]["fkExpenseTypeId"], 2)


if __name__ == "__main__":
    unittest.main()

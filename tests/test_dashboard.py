"""Unit tests for Dashboard and Celebrations service."""

import unittest
from unittest.mock import MagicMock

from flowhcm.client import FlowHCMClient
from flowhcm.config import AuthConfig
from flowhcm.dashboard import get_celebrations, get_user_profile
from flowhcm.models import CelebrationItem


class TestDashboardService(unittest.TestCase):

    def setUp(self):
        auth = AuthConfig(
            token="DUMMY_TOKEN",
            client_id="TEST_CLIENT",
            current_user="9999",
            employee_id="1001",
            employee_name="Jane Doe (EMP-101)",
        )
        self.client = FlowHCMClient(auth)

    def test_celebration_model(self):
        item = CelebrationItem(
            employee_name="John Doe",
            event_type="Birthday",
            event_date="05-Dec",
            details="Engineering",
        )
        self.assertEqual(item.employee_name, "John Doe")
        self.assertEqual(item.event_type, "Birthday")

    def test_get_celebrations_parsing(self):
        mock_dash = {
            "birthDayMonthDashboard": [
                {
                    "employeeName": "Hamza Tariq",
                    "birthDate": "28-Nov-2000",
                    "departmentName": "Mobile Apps",
                }
            ],
            "workAnniversaryMonthDashboard": [
                {
                    "employeeName": "Fatima Noor",
                    "joiningDate": "15-Nov-2023",
                }
            ],
        }
        self.client.get = MagicMock(return_value=mock_dash)

        celebrations = get_celebrations(self.client)
        self.assertEqual(len(celebrations), 2)
        b = celebrations[0]
        self.assertEqual(b.employee_name, "Hamza Tariq")
        self.assertEqual(b.event_type, "Birthday")

        a = celebrations[1]
        self.assertEqual(a.employee_name, "Fatima Noor")
        self.assertEqual(a.event_type, "Work Anniversary")

    def test_get_user_profile_from_dashboard(self):
        mock_dash = {
            "employeeDashboard": [
                {
                    "employeeName": "Jane Doe (EMP-101)",
                    "designatioName": "Software Engineer",
                    "departmentName": "Engineering",
                    "stationName": "HeadOffice",
                    "employeeStatus": "Permanent",
                    "managerName": "Alex Rivera",
                    "joiningDate": "01-January-2024",
                    "email": "jane.doe@example.com",
                    "mobileNo": "0000-0000000",
                    "cnicNo": "00000-0000000-0",
                }
            ]
        }
        self.client.get = MagicMock(return_value=mock_dash)

        profile = get_user_profile(self.client)
        self.assertEqual(profile["employee_name"], "Jane Doe (EMP-101)")
        self.assertEqual(profile["designation"], "Software Engineer")
        self.assertEqual(profile["department"], "Engineering")
        self.assertEqual(profile["manager_name"], "Alex Rivera")


if __name__ == "__main__":
    unittest.main()

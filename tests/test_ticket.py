"""Unit tests for Support Tickets and HelpDesk service."""

import unittest
from pathlib import Path
from unittest.mock import MagicMock

from flowhcm.client import FlowHCMClient
from flowhcm.config import AuthConfig
from flowhcm.models import TicketRecord
from flowhcm.ticket import (
    cancel_ticket,
    download_ticket_attachment,
    list_tickets,
    send_ticket_chat,
    submit_ticket,
    update_ticket_status,
)


class TestTicketService(unittest.TestCase):

    def setUp(self):
        # Use int employee_id matching real resolve_auth_config() output
        auth = AuthConfig(
            token="DUMMY_TOKEN",
            client_id="TEST_CLIENT",
            current_user="9999",
            employee_id=1001,
            employee_name="Test User",
        )
        self.client = FlowHCMClient(auth)

    def test_ticket_record_model(self):
        rec = TicketRecord(
            ticket_id=88,
            ticket_code="TCK-88",
            title="Laptop charger faulty",
            category="IT Support",
            activity="Hardware Replacement",
            priority="High",
            status="In Progress",
            created_on="2026-11-10",
        )
        self.assertEqual(rec.ticket_id, 88)
        self.assertEqual(rec.ticket_code, "TCK-88")

    def test_list_tickets_parsing(self):
        mock_response = {
            "ticketrequest": [
                [
                    {
                        "pkHelpTicketId": 12,
                        "ticketCode": "T-0012",
                        "title": "VPN access issue",
                        "categoryName": "Network",
                        "activityName": "VPN Configuration",
                        "priorityName": "Urgent",
                        "statusName": "Open",
                        "createdOn": "05-Nov-2026",
                    }
                ]
            ]
        }
        self.client.post = MagicMock(return_value=mock_response)

        tickets = list_tickets(self.client)
        self.assertEqual(len(tickets), 1)
        self.assertEqual(tickets[0].ticket_id, 12)
        self.assertEqual(tickets[0].priority, "Urgent")

    def test_submit_chat_status_with_int_employee_id(self):
        self.client.request = MagicMock(
            return_value=(200, {"code": 200, "message": "Success", "informations": [{"pkHelpTicketId": 77}]})
        )

        ok, msg, tid = submit_ticket(
            self.client,
            title="Need second monitor",
            description="Need monitor for development work",
            category_id=1,
            activity_id=2,
            priority_id=2,
        )
        self.assertTrue(ok)
        self.assertEqual(tid, 77)
        payload = self.client.request.call_args[1]["json_data"]
        self.assertEqual(payload["fkEmployeeID"], 1001)

        ok_chat, _ = send_ticket_chat(self.client, 77, "Follow up")
        self.assertTrue(ok_chat)
        self.assertEqual(self.client.request.call_args[1]["json_data"]["senderId"], 1001)

        ok_st, _ = update_ticket_status(self.client, 77, 3, remarks="Resolved")
        self.assertTrue(ok_st)
        self.assertEqual(self.client.request.call_args[0][0], "TicketRequest/UpdateStatus")

        ok_dry, msg_dry = cancel_ticket(self.client, 77, dry_run=True)
        self.assertTrue(ok_dry)
        self.assertIn("DRY-RUN", msg_dry)

        self.client.download_file = MagicMock(return_value=(b"DATA", Path("/tmp/a.txt"), {}))
        data, _ = download_ticket_attachment(self.client, "a.txt", 77)
        self.assertEqual(data, b"DATA")


if __name__ == "__main__":
    unittest.main()

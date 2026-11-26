"""Unit tests for Support Tickets and HelpDesk service."""

import unittest
from unittest.mock import MagicMock

from flowhcm.client import FlowHCMClient
from flowhcm.config import AuthConfig
from flowhcm.models import TicketRecord
from flowhcm.ticket import (
    cancel_ticket,
    get_ticket_chats,
    list_tickets,
    send_ticket_chat,
    submit_ticket,
)


class TestTicketService(unittest.TestCase):

    def setUp(self):
        auth = AuthConfig(
            token="DUMMY_TOKEN",
            client_id="TEST_CLIENT",
            current_user="9999",
            employee_id="1001",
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
        self.assertEqual(rec.priority, "High")
        self.assertEqual(rec.status, "In Progress")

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
        self.assertEqual(tickets[0].title, "VPN access issue")
        self.assertEqual(tickets[0].priority, "Urgent")

    def test_submit_ticket_payload(self):
        self.client.request = MagicMock(return_value=(200, {"code": 200, "message": "Success", "informations": [{"pkHelpTicketId": 77}]}))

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

        call_args = self.client.request.call_args
        self.assertEqual(call_args[0][0], "TicketRequest/InsertTicket")
        payload = call_args[1]["json_data"]
        self.assertEqual(payload["title"], "Need second monitor")
        self.assertEqual(payload["fkCategoryID"], 1)


if __name__ == "__main__":
    unittest.main()

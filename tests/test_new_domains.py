"""Unit tests for new FlowHCM domains: notifications, workplace, profile, performance, training, reports, cockpit, and MCP."""

import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

from flowhcm.client import FlowHCMClient, TokenExpiredError
from flowhcm.cockpit import get_today_snapshot, get_unified_inbox
from flowhcm.config import AuthConfig
from flowhcm.mcp_server import FlowHCMMCPServer, get_mcp_tools
from flowhcm.notifications import get_notifications, mark_notified, mark_notifications_read
from flowhcm.performance import (
    get_employee_kpis,
    list_performance_evaluations,
    validate_performance_deadline,
)
from flowhcm.profile import (
    change_password,
    get_employee_assets,
    get_employee_dependents,
    get_employee_documents,
    get_employee_schedule,
)
from flowhcm.reports import download_report, run_report
from flowhcm.training import (
    cancel_training_request,
    list_training_requests,
    submit_training_request,
)
from flowhcm.workplace import (
    cancel_desk_request,
    get_org_chart,
    get_polls,
    list_desk_requests,
    submit_desk_request,
    undo_vote,
    vote_poll,
)


class TestNewDomains(unittest.TestCase):

    def setUp(self):
        self.client = FlowHCMClient(
            AuthConfig(
                token="TOK",
                client_id="CID",
                current_user="1024",
                employee_id=1001,
                employee_name="Test User",
                base_url="https://api.example.com/api",
                origin="https://portal.example.com",
            )
        )

    def test_notifications(self):
        self.client.get = MagicMock(return_value={
            "notifications": [
                {"pkNotificationID": 10, "title": "Leave Approved", "description": "Approved by lead", "createdOn": "27-Nov", "isRead": False}
            ]
        })
        items = get_notifications(self.client)
        self.assertEqual(len(items), 1)
        self.assertFalse(items[0].is_read)

        self.client.request = MagicMock(return_value=(200, {"code": 200, "message": "Marked"}))
        ok, _ = mark_notifications_read(self.client, [10])
        self.assertTrue(ok)
        self.assertEqual(self.client.request.call_args[1]["params"]["notificationIDs"], "10")

        ok_ack, _ = mark_notified(self.client, dry_run=True)
        self.assertTrue(ok_ack)

    def test_workplace_polls_desk_and_orgchart(self):
        self.client.post = MagicMock(return_value={"openedpolls": [{"pkPollId": 3, "pollTitle": "Lunch?", "totalVotes": 5}], "closedpolls": []})
        polls = get_polls(self.client)
        self.assertEqual(len(polls), 1)
        self.assertEqual(polls[0].poll_id, 3)

        ok_v, _ = vote_poll(self.client, 99, dry_run=True)
        self.assertTrue(ok_v)
        ok_u, _ = undo_vote(self.client, 3, dry_run=True)
        self.assertTrue(ok_u)

        self.client.post = MagicMock(return_value={"deskRequest": [{"Table": [{"pkDeskRequestMasterID": 44, "seatName": "A-12", "approvalStatus": "Approved"}]}]})
        desks = list_desk_requests(self.client)
        self.assertEqual(desks[0].seat_name, "A-12")

        ok_b, msg_b = submit_desk_request(self.client, 1, 2, 3, 44, "2026-11-28", dry_run=True)
        self.assertTrue(ok_b)
        self.assertIn("DRY-RUN", msg_b)

        ok_c, _ = cancel_desk_request(self.client, 44, dry_run=True)
        self.assertTrue(ok_c)

        self.client.get = MagicMock(return_value={"orgChart": [{"employeeName": "CEO"}]})
        org = get_org_chart(self.client)
        self.assertEqual(org[0]["employeeName"], "CEO")

    def test_profile_and_performance_and_training(self):
        self.client.get = MagicMock(return_value={"employeeAssets": [{"pkEmployeeAssetID": 7, "assetName": "MacBook Pro", "serialNumber": "SN123"}]})
        self.assertEqual(get_employee_assets(self.client)[0].asset_name, "MacBook Pro")

        self.client.get = MagicMock(return_value={"employeeDependents": [{"pkEmployeeDependentID": 2, "dependentName": "Dep", "relationName": "Spouse"}]})
        self.assertEqual(get_employee_dependents(self.client)[0].relationship, "Spouse")

        self.client.get = MagicMock(return_value={"employees": [{"pkEmployeeDocumentID": 5, "fileName": "offer.pdf"}]})
        self.assertEqual(get_employee_documents(self.client)[0].file_name, "offer.pdf")

        self.client.get = MagicMock(return_value={"employeeSchedule": [{"date": "2026-11-28"}]})
        self.assertEqual(len(get_employee_schedule(self.client, 11, 2026)), 1)

        ok_pw, _ = change_password(self.client, "old", "new", "u@example.com", dry_run=True)
        self.assertTrue(ok_pw)

        self.client.post = MagicMock(return_value={"performanceEvaluation": [{"pkPerformanceReviewID": 8, "reviewTitle": "H2 2026"}]})
        self.assertEqual(list_performance_evaluations(self.client)[0].title, "H2 2026")

        self.client.get = MagicMock(return_value={"employeeKPIDashboard": [{"kpi": "Velocity"}]})
        self.assertEqual(get_employee_kpis(self.client)[0]["kpi"], "Velocity")

        self.client.get = MagicMock(return_value={"validation": "Valid"})
        self.assertEqual(validate_performance_deadline(self.client, 1, 8)["validation"], "Valid")

        self.client.post = MagicMock(return_value={"trainingRequest": [{"pkTrainingRequestID": 15, "trainingTitle": "Security 101"}]})
        self.assertEqual(list_training_requests(self.client)[0].title, "Security 101")

        ok_ts, _, _ = submit_training_request(self.client, 4, "Need training", "2026-12-01", dry_run=True)
        self.assertTrue(ok_ts)
        ok_tc, _ = cancel_training_request(self.client, 15, dry_run=True)
        self.assertTrue(ok_tc)

    def test_reports_run_and_download(self):
        self.client.post = MagicMock(return_value={"absentReport": [{"date": "2026-11-02"}]})
        rows, _ = run_report(self.client, "attendance-absent", from_date="2026-11-01", to_date="2026-11-30")
        self.assertEqual(len(rows), 1)

        with tempfile.TemporaryDirectory() as td:
            self.client.download_file = MagicMock(return_value=(b"XLSX", Path(td) / "rep.xlsx", {}))
            written, size = download_report(self.client, "attendance-absent", fmt="xlsx", out_path=td)
            self.assertEqual(size, 4)

    def test_cockpit_graceful_degradation_and_token_propagation(self):
        self.client.get = MagicMock(side_effect=RuntimeError("endpoint disabled"))
        self.client.post = MagicMock(return_value={})
        snap = get_today_snapshot(self.client, year=2026, month=11)
        self.assertTrue(len(snap["warnings"]) > 0)

        self.client.get = MagicMock(side_effect=TokenExpiredError("Expired", status_code=401))
        with self.assertRaises(TokenExpiredError):
            get_today_snapshot(self.client)

        self.client.get = MagicMock(return_value={"approveDasboard": [{"leaveRequestID": 1, "employeeName": "A"}], "notifications": []})
        self.client.post = MagicMock(return_value={})
        inbox = get_unified_inbox(self.client)
        self.assertEqual(inbox["total_approvals"], 1)

    def test_mcp_server_protocol_and_safety_defaults(self):
        tools = get_mcp_tools()
        self.assertTrue(any(t["name"] == "flowhcm_today" for t in tools))
        leave_tool = next(t for t in tools if t["name"] == "flowhcm_leave_submit")
        self.assertTrue(leave_tool["inputSchema"]["properties"]["dry_run"]["default"])

        srv = FlowHCMMCPServer(client_factory=lambda: self.client)
        init_resp = srv.handle_message({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}})
        self.assertEqual(init_resp["result"]["serverInfo"]["name"], "flowhcm")

        list_resp = srv.handle_message({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        self.assertEqual(len(list_resp["result"]["tools"]), len(tools))

        # Stdio loop smoke test with safe dry_run punch
        req_stream = io.StringIO(
            json.dumps({"jsonrpc": "2.0", "id": 3, "method": "tools/call", "params": {"name": "flowhcm_attendance_punch", "arguments": {"punch_type": "in"}}}) + "\n"
        )
        out_stream = io.StringIO()
        rc = srv.serve_stdio(stdin=req_stream, stdout=out_stream)
        self.assertEqual(rc, 0)
        resp = json.loads(out_stream.getvalue().strip())
        self.assertFalse(resp["result"]["isError"])
        body = json.loads(resp["result"]["content"][0]["text"])
        self.assertTrue(body["dry_run"])


if __name__ == "__main__":
    unittest.main()

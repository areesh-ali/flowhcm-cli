"""Unit tests for Overtime, Payroll Requests, Attendance sub-domains, Dashboard panels, Admin, CLI, and MCP."""

import io
import json
import unittest
from contextlib import redirect_stdout
from unittest.mock import MagicMock, patch

from flowhcm.admin import (
    get_employee_detail,
    list_amend_attendance,
    list_attendance_close,
    list_day_close,
    list_departments,
    list_employees,
    list_gazetted_holidays,
    list_holidays,
    list_month_close,
    list_system_logs,
    send_absent_days_email,
    send_missing_attendance_email,
    unblock_user,
    update_leave_quota,
)
from flowhcm.approvals import (
    get_pending_payroll_approvals,
    get_pending_performance_approvals,
    get_pending_recruitment_approvals,
    process_payroll_approval,
    process_performance_approval,
    process_recruitment_approval,
)
from flowhcm.attendance import (
    cancel_exemption_request,
    cancel_remote_work_request,
    cancel_shift_request,
    get_current_shift,
    list_exemption_requests,
    list_remote_work_requests,
    list_shift_requests,
    submit_exemption_request,
)
from flowhcm.cli import main
from flowhcm.client import FlowHCMClient
from flowhcm.config import AuthConfig
from flowhcm.dashboard import (
    DASHBOARD_PANELS,
    fetch_dashboard_panel,
    get_helpdesk_dashboard,
    get_payroll_stats_dashboard,
    get_recruitment_dashboard,
    list_dashboard_panels,
)
from flowhcm.mcp_server import FlowHCMMCPServer, get_mcp_tools
from flowhcm.payroll_requests import (
    cancel_payroll_request,
    get_advance_salary_history,
    get_loan_balance,
    get_overtime_hours_data,
    get_payroll_approval_route,
    list_advance_salary_requests,
    list_loan_adjustments,
    list_loan_requests,
    list_overtime_requests,
    submit_advance_salary_request,
    submit_loan_request,
    submit_overtime_request,
)


class TestOvertimeAdminDashboard(unittest.TestCase):

    def setUp(self):
        self.client = FlowHCMClient(
            AuthConfig(
                token="TOK1234567890",
                client_id="CID",
                current_user="8619",
                employee_id=1706,
                employee_name="Test User (FN-135)",
                base_url="https://api.example.com/api",
                origin="https://portal.example.com",
            )
        )

    def test_overtime_auto_detect_and_submit(self):
        self.client.request = MagicMock(
            side_effect=[
                (200, {"otHours": [{"oTHours": "8.98", "isHoliday": "1", "isGazzeted": "0", "isWeekDay": "0", "isSpecial": "0"}]}),
                (200, {"code": 200, "message": "Valid Request", "informations": [{"message": "Overtime Request created successfully", "overtimeRequestId": 62565}]}),
                (200, {"code": 200, "informations": [{"message": "Email sent"}]}),
            ]
        )
        ok, msg, rid, payload = submit_overtime_request(
            self.client,
            ot_date="2026-11-01",
            title="TMN launch day",
            description="TMN launch day",
        )
        self.assertTrue(ok)
        self.assertEqual(rid, 62565)
        self.assertEqual(payload["holidayOvertimeHours"], 8.98)
        self.assertEqual(payload["gazzettedHolidayOvertimeHours"], 0)
        self.assertEqual(payload["overtimeRequestDate"], "01/Nov/2026")

    def test_overtime_dry_run_and_list_and_cancel(self):
        self.client.request = MagicMock(
            return_value=(200, {"otHours": [{"oTHours": "8.98", "isHoliday": "0", "isGazzeted": "1", "isWeekDay": "0", "isSpecial": "0"}]})
        )
        ok, msg, rid, payload = submit_overtime_request(self.client, "2026-11-09", "Iqbal Day", dry_run=True)
        self.assertTrue(ok)
        self.assertIsNone(rid)
        self.assertIn("DRY-RUN", msg)
        self.assertEqual(payload["gazzettedHolidayOvertimeHours"], 8.98)

        self.client.post = MagicMock(return_value={"overtimeRequest": [{"pkOvertimeRequestId": 62566, "title": "Iqbal Day"}]})
        rows = list_overtime_requests(self.client)
        self.assertEqual(rows[0]["pkOvertimeRequestId"], 62566)

        ok_c, msg_c = cancel_payroll_request(self.client, 62566, dry_run=True)
        self.assertTrue(ok_c)
        self.assertIn("DRY-RUN", msg_c)

        self.client.request = MagicMock(return_value=(200, {"leaveApprovalRoute": [{"employeeName": "Manager"}]}))
        self.assertEqual(get_payroll_approval_route(self.client, 62566)[0]["employeeName"], "Manager")

    def test_payroll_advance_and_loan_requests(self):
        self.client.post = MagicMock(return_value={"advanceSalary": [{"pkAdvanceSalaryId": 11, "amount": 5000}]})
        self.assertEqual(list_advance_salary_requests(self.client)[0]["pkAdvanceSalaryId"], 11)

        self.client.request = MagicMock(return_value=(200, {"advanceHistory": [{"amount": 1000}]}))
        self.assertIn("advanceHistory", get_advance_salary_history(self.client))

        ok_a, msg_a, _ = submit_advance_salary_request(self.client, "Urgent", 5000, dry_run=True)
        self.assertTrue(ok_a)
        self.assertIn("DRY-RUN", msg_a)

        self.client.post = MagicMock(return_value={"loanRequest": [{"pkLoanRequestId": 22}]})
        self.assertEqual(list_loan_requests(self.client)[0]["pkLoanRequestId"], 22)

        self.client.request = MagicMock(return_value=(200, {"loanBalance": 0}))
        self.assertEqual(get_loan_balance(self.client)["loanBalance"], 0)

        ok_l, msg_l, _ = submit_loan_request(self.client, "Car", 50000, 12, 1, dry_run=True)
        self.assertTrue(ok_l)
        self.assertIn("DRY-RUN", msg_l)

        self.client.post = MagicMock(return_value={"loanAdjustment": [{"pkLoanAdjustmentId": 33}]})
        self.assertEqual(list_loan_adjustments(self.client)[0]["pkLoanAdjustmentId"], 33)

    def test_attendance_exemption_shift_remote_domains(self):
        self.client.post = MagicMock(return_value={"exemptionRequest": [{"Table": [{"pkExemptionRequestID": 5}]}]})
        self.assertEqual(list_exemption_requests(self.client)[0]["pkExemptionRequestID"], 5)
        self.assertTrue(submit_exemption_request(self.client, "2026-11-10", "Doctor", dry_run=True)[0])
        self.assertTrue(cancel_exemption_request(self.client, 5, dry_run=True)[0])

        self.client.post = MagicMock(return_value={"shiftRequest": [{"pkemployeeShiftRequestID": 9}]})
        self.assertEqual(list_shift_requests(self.client)[0]["pkemployeeShiftRequestID"], 9)
        self.client.get = MagicMock(return_value={"shiftName": "Night 6-3"})
        self.assertEqual(get_current_shift(self.client)["shiftName"], "Night 6-3")
        self.assertTrue(cancel_shift_request(self.client, 9, dry_run=True)[0])

        self.client.post = MagicMock(return_value={"remoteWorkRequest": [{"pkRemoteWorkMasterID": 12}]})
        self.assertEqual(list_remote_work_requests(self.client)[0]["pkRemoteWorkMasterID"], 12)
        self.assertTrue(cancel_remote_work_request(self.client, 12, dry_run=True)[0])

    def test_dashboard_panels_and_aggregators(self):
        panels = list_dashboard_panels()
        self.assertGreaterEqual(len(panels), 40)
        self.assertIn("company-attendance", panels)
        self.assertIn("helpdesk-agent", panels)

        self.client.get = MagicMock(return_value={"ok": True})
        self.client.request = MagicMock(return_value=(200, {"ok": True}))
        for slug in DASHBOARD_PANELS:
            res = fetch_dashboard_panel(self.client, slug, date="2026-11-28", month=11, year=2026)
            self.assertIsInstance(res, dict)

        self.assertIn("statistics", get_payroll_stats_dashboard(self.client))
        self.assertIn("hiring", get_recruitment_dashboard(self.client))
        self.assertEqual(get_helpdesk_dashboard(self.client, breakdown="station"), {"ok": True})

    def test_admin_and_extended_approvals(self):
        self.client.post = MagicMock(return_value={"employee": [{"pkEmployeeID": 1706, "employeeName": "Areesh"}]})
        self.assertEqual(list_employees(self.client)[0]["pkEmployeeID"], 1706)

        self.client.get = MagicMock(return_value={"employee": [{"pkEmployeeID": 1706}]})
        self.assertEqual(get_employee_detail(self.client, 1706)["employee"][0]["pkEmployeeID"], 1706)
        self.assertTrue(unblock_user(self.client, 1706, dry_run=True)[0])

        self.client.get = MagicMock(return_value={"department": [{"departmentName": "Engineering"}]})
        self.assertEqual(list_departments(self.client)[0]["departmentName"], "Engineering")

        self.client.get = MagicMock(return_value={"holiday": [{"holidayName": "Sunday"}]})
        self.assertEqual(list_holidays(self.client)[0]["holidayName"], "Sunday")

        self.client.get = MagicMock(return_value={"gazzettedHoliday": [{"title": "Iqbal Day"}]})
        self.assertEqual(list_gazetted_holidays(self.client)[0]["title"], "Iqbal Day")

        self.client.post = MagicMock(return_value={"userLastLogin": [{"userName": "areesh"}]})
        self.assertEqual(list_system_logs(self.client, log_type="login")[0]["userName"], "areesh")

        self.client.post = MagicMock(return_value={"dayClose": [{"id": 1}]})
        self.assertEqual(list_day_close(self.client)[0]["id"], 1)
        self.client.post = MagicMock(return_value={"monthClose": [{"id": 2}]})
        self.assertEqual(list_month_close(self.client)[0]["id"], 2)
        self.client.post = MagicMock(return_value={"attendanceClose": [{"id": 3}]})
        self.assertEqual(list_attendance_close(self.client)[0]["id"], 3)
        self.client.post = MagicMock(return_value={"ammendAttendance": [{"id": 4}]})
        self.assertEqual(list_amend_attendance(self.client)[0]["id"], 4)

        self.assertTrue(send_missing_attendance_email(self.client, "a@b.com", "A", "2026-11-28", dry_run=True)[0])
        self.assertTrue(send_absent_days_email(self.client, "a@b.com", "A", "2026-11-28", dry_run=True)[0])
        self.assertTrue(update_leave_quota(self.client, 2026, dry_run=True)[0])

        self.client.post = MagicMock(return_value={"payrollApproval": [{"payrollRequestID": 90, "employeeName": "A"}]})
        self.assertEqual(get_pending_payroll_approvals(self.client)[0].request_id, 90)
        self.assertTrue(process_payroll_approval(self.client, 90, dry_run=True)[0])

        self.client.post = MagicMock(return_value={"performanceApproval": [{"pkPerformanceReviewID": 91, "employeeName": "B"}]})
        self.assertEqual(get_pending_performance_approvals(self.client)[0].request_id, 91)
        self.assertTrue(process_performance_approval(self.client, 91, dry_run=True)[0])

        self.client.post = MagicMock(return_value={"recruitmentApproval": [{"pkRecruitmentRequestID": 92, "employeeName": "C"}]})
        self.assertEqual(get_pending_recruitment_approvals(self.client)[0].request_id, 92)
        self.assertTrue(process_recruitment_approval(self.client, 92, dry_run=True)[0])

    @patch("flowhcm.cli.get_client")
    @patch("flowhcm.cli_app.payroll_overtime_cmds.list_overtime_requests")
    @patch("flowhcm.cli_app.approvals_admin_cmds.list_employees")
    def test_cli_overtime_dashboard_and_admin_routing(self, mock_emps, mock_ot, mock_get_client):
        mock_get_client.return_value = self.client
        mock_ot.return_value = [{"pkOvertimeRequestId": 62565, "title": "TMN launch day"}]
        mock_emps.return_value = [{"pkEmployeeID": 1706, "employeeName": "Areesh"}]

        buf1 = io.StringIO()
        with redirect_stdout(buf1):
            rc1 = main(["overtime", "list", "--json"])
        self.assertEqual(rc1, 0)
        self.assertEqual(json.loads(buf1.getvalue())[0]["pkOvertimeRequestId"], 62565)

        buf2 = io.StringIO()
        with redirect_stdout(buf2):
            rc2 = main(["dashboard", "catalog", "--json"])
        self.assertEqual(rc2, 0)
        self.assertIn("company-attendance", json.loads(buf2.getvalue()))

        buf3 = io.StringIO()
        with redirect_stdout(buf3):
            rc3 = main(["admin", "employees", "--json"])
        self.assertEqual(rc3, 0)
        self.assertEqual(json.loads(buf3.getvalue())[0]["pkEmployeeID"], 1706)

    def test_mcp_tools_extended_and_dry_run_defaults(self):
        tools = {t["name"]: t for t in get_mcp_tools()}
        expected_tools = [
            "flowhcm_overtime_list",
            "flowhcm_overtime_hours",
            "flowhcm_overtime_submit",
            "flowhcm_payroll_advance_list",
            "flowhcm_payroll_loan_list",
            "flowhcm_dashboard_catalog",
            "flowhcm_dashboard_panel",
            "flowhcm_dashboard_helpdesk",
            "flowhcm_dashboard_recruitment",
            "flowhcm_dashboard_payroll_stats",
            "flowhcm_admin_employees",
            "flowhcm_admin_logs",
            "flowhcm_admin_unblock_user",
        ]
        for name in expected_tools:
            self.assertIn(name, tools)

        for mut in (
            "flowhcm_overtime_submit",
            "flowhcm_payroll_advance_submit",
            "flowhcm_payroll_loan_submit",
            "flowhcm_payroll_cancel",
            "flowhcm_attendance_exemption_submit",
            "flowhcm_admin_unblock_user",
            "flowhcm_admin_send_reminder_email",
            "flowhcm_admin_update_leave_quota",
        ):
            self.assertTrue(tools[mut]["inputSchema"]["properties"]["dry_run"]["default"])

        srv = FlowHCMMCPServer(client_factory=lambda: self.client)
        self.client.request = MagicMock(
            return_value=(200, {"otHours": [{"oTHours": "8.98", "isHoliday": "1", "isGazzeted": "0", "isWeekDay": "0", "isSpecial": "0"}]})
        )
        resp = srv.handle_message({
            "jsonrpc": "2.0",
            "id": 10,
            "method": "tools/call",
            "params": {"name": "flowhcm_overtime_submit", "arguments": {"ot_date": "2026-11-01", "title": "TMN"}},
        })
        self.assertFalse(resp["result"]["isError"])
        body = json.loads(resp["result"]["content"][0]["text"])
        self.assertTrue(body["dry_run"])
        self.assertTrue(body["ok"])


if __name__ == "__main__":
    unittest.main()

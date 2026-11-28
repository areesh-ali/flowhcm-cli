#!/usr/bin/env python3
"""Scrape FlowHCM frontend services and generate docs/API_REFERENCE.md.

Usage:
  FLOWHCM_ORIGIN=https://yourcompany.flowhcm.com python3 docs/generate_api_reference.py
"""

import os
import re
import sys
import urllib.request
from pathlib import Path

PORTAL_URL = os.environ.get("FLOWHCM_ORIGIN", "").rstrip("/")
if not PORTAL_URL:
    print("Set FLOWHCM_ORIGIN (e.g. https://yourcompany.flowhcm.com) to scrape live service files.", file=sys.stderr)
    sys.exit(1)

services = {
    "Attendance Requests": f"{PORTAL_URL}/App/Services/Attendance/attendanceRequestService.js",
    "Attendance Analysis & Clock Punch": f"{PORTAL_URL}/App/Services/Attendance/attendanceAnalysisService.js",
    "Attendance Exemptions": f"{PORTAL_URL}/App/Services/Attendance/exemptionRequestService.js",
    "Shift Requests": f"{PORTAL_URL}/App/Services/Attendance/shiftRequestService.js",
    "Remote Work Requests": f"{PORTAL_URL}/App/Services/Attendance/remoteWorkRequestService.js",
    "Attendance Amendments & Close": f"{PORTAL_URL}/App/Services/Attendance/ammendAttendanceService.js",
    "Attendance Close": f"{PORTAL_URL}/App/Services/Attendance/attendanceCloseService.js",
    "Attendance Reports": f"{PORTAL_URL}/App/Services/Attendance/AttendanceReportService.js",
    "Leave Requests": f"{PORTAL_URL}/App/Services/Leave/leaveRequestService.js",
    "Leave Reports": f"{PORTAL_URL}/App/Services/Leave/leaveReportService.js",
    "Leave Approvals": f"{PORTAL_URL}/App/Services/Leave/leaveApprovalService.js",
    "Expense & Reimbursement Claims": f"{PORTAL_URL}/App/Services/Expense/expenseRequestService.js",
    "Expense Reports": f"{PORTAL_URL}/App/Services/Expense/expenseReportService.js",
    "HelpDesk & Support Tickets": f"{PORTAL_URL}/App/Services/HelpDesk/ticketRequestService.js",
    "HelpDesk Reports": f"{PORTAL_URL}/App/Services/HelpDesk/helpDeskReportService.js",
    "Training Requests": f"{PORTAL_URL}/App/Services/Training/trainingRequestService.js",
    "Training Reports": f"{PORTAL_URL}/App/Services/Training/trainingReportService.js",
    "Training Approvals": f"{PORTAL_URL}/App/Services/Training/trainingApprovalService.js",
    "Overtime Requests": f"{PORTAL_URL}/App/Services/Payroll/overtimeRequestService.js",
    "Advance Salary Requests": f"{PORTAL_URL}/App/Services/Payroll/advanceSalaryService.js",
    "Loan Requests": f"{PORTAL_URL}/App/Services/Payroll/loanRequestService.js",
    "Loan Adjustments": f"{PORTAL_URL}/App/Services/Payroll/loanAdjustmentService.js",
    "Payroll Approvals": f"{PORTAL_URL}/App/Services/Payroll/payrollApprovalsService.js",
    "Payroll Reports & Payslips": f"{PORTAL_URL}/App/Services/Payroll/payrollReportService.js",
    "Payroll Setup": f"{PORTAL_URL}/App/Services/Payroll/payrollSetupService.js",
    "Performance Evaluation": f"{PORTAL_URL}/App/Services/Performance/performanceEvaluationService.js",
    "Performance Approvals": f"{PORTAL_URL}/App/Services/Performance/performanceApprovalService.js",
    "Performance Reports": f"{PORTAL_URL}/App/Services/Performance/performanceReportService.js",
    "Performance Setup": f"{PORTAL_URL}/App/Services/Performance/performanceSetupService.js",
    "Recruitment Approvals": f"{PORTAL_URL}/App/Services/Recruitment/recruitmentApprovalsService.js",
    "Recruitment Reports": f"{PORTAL_URL}/App/Services/Recruitment/recruitmentReportService.js",
    "Employee Management": f"{PORTAL_URL}/App/Services/Employee/employeeService.js",
    "Employee Approvals": f"{PORTAL_URL}/App/Services/Employee/employeeApprovalService.js",
    "Organization Holidays": f"{PORTAL_URL}/App/Services/Organization/holidaysService.js",
    "Organization Gazetted Holidays": f"{PORTAL_URL}/App/Services/Organization/gazettedHolidaysService.js",
    "Organization Departments": f"{PORTAL_URL}/App/Services/Organization/departmentService.js",
    "Organization Closing": f"{PORTAL_URL}/App/Services/Organization/dayCloseService.js",
    "Organization Month Close": f"{PORTAL_URL}/App/Services/Organization/monthCloseService.js",
    "System Logs": f"{PORTAL_URL}/App/Services/Organization/systemLogsService.js",
    "Dashboard & ESS": f"{PORTAL_URL}/App/Services/General/dashboardService.js",
    "Notifications & Alerts": f"{PORTAL_URL}/App/Services/General/notificationService.js",
    "Auth & Account": f"{PORTAL_URL}/App/Services/General/signinService.js",
    "Common & Shared": f"{PORTAL_URL}/App/Services/Common/commonService.js",
}

categories = {k: [] for k in services}

headers = {
    "user-agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "referer": f"{PORTAL_URL}/",
}

for cat, url in services.items():
    try:
        req = urllib.request.Request(url, headers=headers)
        content = urllib.request.urlopen(req, timeout=10).read().decode("utf-8", errors="ignore")
        funcs = re.split(r"function\s+([a-zA-Z0-9_]+)\s*\(", content)
        for i in range(1, len(funcs), 2):
            fname = funcs[i]
            body = funcs[i + 1] if i + 1 < len(funcs) else ""
            m_url = re.search(r"reqHeader\.URL\s*\+\s*[\'\"]([^\'\"]+)[\'\"]", body)
            m_method = re.search(r"method\s*:\s*serviceConfig\.methodType\.([A-Z]+)", body)
            if m_url:
                ep = m_url.group(1)
                method = m_method.group(1) if m_method else "POST"
                categories[cat].append((method, ep, fname))
    except Exception as e:
        print(f"Error reading {cat} ({url}): {e}")

out_lines = [
    "# FlowHCM API Reference & Endpoints Catalog",
    "",
    "This document catalogs all discovered endpoints across FlowHCM REST services, their HTTP methods, and frontend service functions.",
    "",
    "**Base URL**: `https://<your-api-host>/api`  ",
    "**Portal URL**: `https://<your-company>.flowhcm.com`",
    "",
    "## Table of Contents",
]

total_endpoints = sum(len(set(x[1] for x in eps)) for eps in categories.values())
for cat, eps in categories.items():
    uniq_count = len(set(x[1] for x in eps))
    slug = cat.lower().replace(" ", "-").replace("&", "and")
    out_lines.append(f"- [{cat}](#{slug}) ({uniq_count} endpoints)")
out_lines.append("")
out_lines.append(f"**Total Endpoints Discovered**: {total_endpoints}\n")

for cat, eps in categories.items():
    slug = cat.lower().replace(" ", "-").replace("&", "and")
    uniq_eps = {}
    for m, ep, fn in eps:
        if ep not in uniq_eps:
            uniq_eps[ep] = (m, fn)

    out_lines.append(f"## {cat}")
    out_lines.append(f"Endpoints count: **{len(uniq_eps)}**\n")
    out_lines.append("| Method | Endpoint | Service Function | Description / Notes |")
    out_lines.append("|:-------|:---------|:-----------------|:--------------------|")
    for ep, (method, fn) in sorted(uniq_eps.items()):
        # Infer a clean description
        desc = "Core service endpoint"
        if "FillGrid" in ep:
            desc = "Grid pagination and search filter"
        elif "Insert" in ep or "Add" in ep or "Save" in ep:
            desc = "Create / Submit new record"
        elif "Cancel" in ep or "Delete" in ep:
            desc = "Cancel or delete existing record"
        elif "DropDown" in ep:
            desc = "Fetch lookup dropdown options"
        elif "Download" in ep:
            desc = "Download report or template file"
        elif "SendEmail" in ep or "Send" in ep:
            desc = "Trigger automated notification email"
        elif "Balance" in ep:
            desc = "Fetch employee quota & balance calculations"
        elif "FlagSummary" in ep:
            desc = "Monthly calendar attendance flag summary"
        elif "Absent" in ep:
            desc = "Absent deduction days report"
        elif "CheckToken" in ep:
            desc = "Validate token expiration against timezone"
        elif "Login" in ep:
            desc = "Authenticate user and issue session token"
        elif "Route" in ep:
            desc = "Approval hierarchy and workflow route"
        elif "Chat" in ep:
            desc = "Ticket message thread chat"
        elif "Punch" in ep or "Attendance" in ep and "Validate" in ep:
            desc = "Biometric / Web punch verification"

        out_lines.append(f"| `{method}` | `{ep}` | `{fn}` | {desc} |")
    out_lines.append("")

Path("docs/API_REFERENCE.md").write_text("\n".join(out_lines), encoding="utf-8")
print(f"Generated docs/API_REFERENCE.md with {total_endpoints} endpoints.")

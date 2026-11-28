"""Zero-dependency interactive terminal UI (`flowhcm ui` / `flowhcm tui`)."""

from __future__ import annotations

import calendar
import sys
from datetime import date, datetime
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

from flowhcm.admin import (
    list_attendance_close,
    list_day_close,
    list_departments,
    list_employees,
    list_gazetted_holidays,
    list_holidays,
    list_month_close,
    list_system_logs,
)
from flowhcm.approvals import dispatch_approval, get_pending_approvals
from flowhcm.attendance import (
    get_attendance_flags,
    get_attendance_requests,
    get_missing_attendance_days,
    punch_attendance,
    submit_attendance_batch,
    submit_remote_work,
)
from flowhcm.client import FlowHCMAPIError, TokenExpiredError
from flowhcm.cockpit import get_today_snapshot, get_unified_inbox
from flowhcm.config import find_env_file, get_active_profile_name, load_env_file, resolve_auth_config, save_env_file
from flowhcm.core.protocols import FlowHCMTransport
from flowhcm.services.auth_browser import capture_browser_auth, default_browser_profile_dir
from flowhcm.dashboard import DASHBOARD_PANELS, fetch_dashboard_panel, list_dashboard_panels
from flowhcm.expense import list_expenses
from flowhcm.formatters import badge_for_flag, badge_for_status, bold, cyan, dim, green, red, yellow
from flowhcm.leave import get_leave_balances, get_leave_requests
from flowhcm.models import ShiftConfig
from flowhcm.payroll import get_payslip_records
from flowhcm.payroll_requests import (
    get_overtime_hours_data,
    list_advance_salary_requests,
    list_loan_requests,
    list_overtime_requests,
    submit_overtime_request,
)
from flowhcm.ticket import list_tickets
from flowhcm.ui.components import (
    render_box_table,
    render_kv_card,
    render_panel,
    render_progress_bar,
    render_stat_grid,
    spinner,
)


class FlowHCMInteractiveUI:
    """Menu-driven interactive terminal UI for humans over any FlowHCM portal."""

    def __init__(
        self,
        client: FlowHCMTransport,
        *,
        input_fn: Callable[[str], str] = input,
        output_fn: Callable[[str], None] = print,
        clear_screen: bool = True,
    ):
        self.client = client
        self._input = input_fn
        self._print = output_fn
        self._clear_screen = clear_screen

    def _clear(self) -> None:
        if self._clear_screen and sys.stdout.isatty():
            self._print("\033[2J\033[H")

    def _pause(self) -> None:
        self._input(dim("\nPress Enter to continue... "))

    def _ask(self, label: str, default: str = "") -> str:
        suffix = f" [{default}]" if default else ""
        val = self._input(bold(f"{label}{suffix}: ")).strip()
        return val or default

    def _confirm(self, prompt: str) -> bool:
        ans = self._input(bold(f"{prompt} [y/N]: ")).strip().lower()
        return ans in ("y", "yes")

    def _choose(self, title: str, options: Sequence[Tuple[str, str]]) -> str:
        """Render a numbered menu and return the selected key."""
        lines = [f"  {cyan(f'[{k}]')}  {label}" for k, label in options]
        self._print(render_panel(title, lines))
        valid = {k.lower(): k for k, _ in options}
        while True:
            choice = self._input(bold("Select option: ")).strip().lower()
            if choice in valid:
                return valid[choice]
            self._print(red(f"Invalid choice '{choice}'. Pick one of: {', '.join(valid)}"))

    def _safe(self, label: str, fn: Callable[[], Any]) -> Any:
        try:
            with spinner(label):
                return fn()
        except TokenExpiredError as exc:
            self._print(render_panel("Session Expired (401)", [red(str(exc))], border_color="31"))
            return None
        except FlowHCMAPIError as exc:
            self._print(render_panel("FlowHCM API Error", [red(str(exc))], border_color="31"))
            return None
        except Exception as exc:
            self._print(render_panel("Error", [red(str(exc))], border_color="31"))
            return None

    def run(self) -> int:
        """Run interactive TUI loop until user exits."""
        while True:
            self._clear()
            snap = self._safe("Loading FlowHCM cockpit...", lambda: get_today_snapshot(self.client))
            if snap:
                prof = snap.get("profile", {})
                header = [
                    f"{bold(prof.get('employee_name', self.client.auth.employee_name))}  |  {cyan(prof.get('designation', '--'))} ({prof.get('department', '--')})",
                    f"Station: {prof.get('station', '--')}  |  Manager: {prof.get('manager_name', '--')}",
                ]
                self._print(render_panel(f"FlowHCM Terminal UI — {snap.get('date', '')}", header))
                miss_n = len(snap.get("missing_days", []))
                app_n = snap.get("pending_approvals_total", 0)
                notif_n = snap.get("unread_notifications_count", 0)
                poll_n = snap.get("open_polls_count", 0)
                self._print(
                    render_stat_grid([
                        ("Missing Days", str(miss_n), "31" if miss_n else "32"),
                        ("Pending Approvals", str(app_n), "33" if app_n else "32"),
                        ("Unread Alerts", str(notif_n), "36" if notif_n else "32"),
                        ("Open Polls", str(poll_n), "35" if poll_n else "32"),
                    ])
                )
            else:
                self._print(render_panel("FlowHCM Terminal UI", [f"Employee: {self.client.auth.employee_name}"]))

            choice = self._choose(
                "Main Menu",
                [
                    ("1", "Today Cockpit & Leave Balances"),
                    ("2", "Attendance (Flags, Missing Auto-Fill, Punch, WFH)"),
                    ("3", "Overtime & Payroll (OT Submit, Payslips, Advance, Loan)"),
                    ("4", "Leaves, Expenses & Tickets"),
                    ("5", "Inbox & Managerial Approvals"),
                    ("6", "All 57 Dashboards (ESS, Company, HelpDesk, Recruitment, Payroll)"),
                    ("7", "Admin & HR (Employees, Holidays, Closing, System Logs)"),
                    ("8", "Auth & Browser Token Refresh"),
                    ("q", "Quit"),
                ],
            )
            if choice == "q":
                self._print(dim("Goodbye!"))
                return 0
            if choice == "1":
                self._screen_today(snap)
            elif choice == "2":
                self._screen_attendance()
            elif choice == "3":
                self._screen_overtime_payroll()
            elif choice == "4":
                self._screen_requests()
            elif choice == "5":
                self._screen_approvals()
            elif choice == "6":
                self._screen_dashboards()
            elif choice == "7":
                self._screen_admin()
            elif choice == "8":
                self._screen_auth()

    def _screen_today(self, cached_snap: Optional[Dict[str, Any]]) -> None:
        snap = cached_snap or self._safe("Refreshing cockpit...", lambda: get_today_snapshot(self.client))
        if not snap:
            self._pause()
            return
        balances = snap.get("leave_balances", [])
        if balances:
            rows = [
                [
                    b["leave_type"],
                    b["entitled"],
                    b["taken"],
                    b["balance"],
                    render_progress_bar(b["balance"], max(1.0, float(b["entitled"]))),
                ]
                for b in balances
            ]
            self._print(render_box_table(["Leave Type", "Entitled", "Taken", "Balance", "Remaining"], rows, ["left", "right", "right", "right", "left"], title="Leave Quotas"))
        notifs = snap.get("notifications", [])
        if notifs:
            lines = [f"{'●' if not n['is_read'] else '○'} [{n['id']}] {bold(n['title'])}: {n['message']}" for n in notifs[:6]]
            self._print(render_panel("Recent Notifications", lines, border_color="33"))
        self._pause()

    def _screen_attendance(self) -> None:
        while True:
            ch = self._choose(
                "Attendance & Punches",
                [
                    ("1", "View Monthly Attendance Calendar"),
                    ("2", "Detect & Auto-Fill Missing Days (with Dry-Run Preview)"),
                    ("3", "Clock In / Out Web Punch"),
                    ("4", "Submit Remote Work (WFH)"),
                    ("5", "List Recent Attendance Requests"),
                    ("b", "Back"),
                ],
            )
            if ch == "b":
                return
            now = datetime.now()
            if ch == "1":
                yr = int(self._ask("Year", str(now.year)))
                mo = int(self._ask("Month (1-12)", str(now.month)))
                flags = self._safe("Fetching calendar...", lambda: get_attendance_flags(self.client, yr, mo))
                if flags:
                    rows = [[f.day_str, f.weekday_str, badge_for_flag(f.flag_name), f.actual_in or "--", f.actual_out or "--", f.worked_hours or "--"] for f in flags]
                    self._print(render_box_table(["Date", "Day", "Status", "In", "Out", "Hours"], rows, title=f"{calendar.month_name[mo]} {yr}"))
                self._pause()
            elif ch == "2":
                yr = int(self._ask("Year", str(now.year)))
                mo = int(self._ask("Month (1-12)", str(now.month)))
                res = self._safe("Checking missing days...", lambda: get_missing_attendance_days(self.client, yr, mo))
                if res:
                    missing, _ = res
                    if not missing:
                        self._print(green("✓ No missing attendance days found."))
                    else:
                        self._print(render_panel("Missing Days", [f"• {d.strftime('%d/%b/%Y (%A)')}" for d in missing], border_color="33"))
                        if self._confirm(f"Submit attendance for all {len(missing)} missing day(s)?"):
                            reason = self._ask("Reason", "Forgot to mark the attendance")
                            shift = ShiftConfig.from_auth(self.client.auth)
                            ok, fail = submit_attendance_batch(self.client, missing, shift, reason=reason, dry_run=False)
                            self._print(green(f"✓ Submitted: {ok}, Failed: {fail}"))
                self._pause()
            elif ch == "3":
                ptype = self._ask("Punch type (in/out)", "in")
                wfrom = self._ask("Work from (Office/Home)", "Office")
                remarks = self._ask("Remarks", f"Web Clock {ptype}")
                if self._confirm(f"Submit {ptype.upper()} punch ({wfrom})?"):
                    res = self._safe("Punching...", lambda: punch_attendance(self.client, punch_type=ptype, work_from=wfrom, remarks=remarks))
                    if res:
                        self._print(green(f"✓ {res[1]}") if res[0] else red(f"✗ {res[1]}"))
                self._pause()
            elif ch == "4":
                wdate = self._ask("Work date (YYYY-MM-DD)", date.today().strftime("%Y-%m-%d"))
                remarks = self._ask("Remarks", "Work from home")
                if self._confirm(f"Submit Remote Work for {wdate}?"):
                    dt = datetime.strptime(wdate, "%Y-%m-%d").date()
                    res = self._safe("Submitting WFH...", lambda: submit_remote_work(self.client, work_day=dt, remarks=remarks))
                    if res:
                        self._print(green(f"✓ {res[1]}") if res[0] else red(f"✗ {res[1]}"))
                self._pause()
            elif ch == "5":
                reqs = self._safe("Fetching requests...", lambda: get_attendance_requests(self.client, page_size=25))
                if reqs:
                    rows = [[r.request_id, r.attendance_date, badge_for_status(r.status), r.reason] for r in reqs]
                    self._print(render_box_table(["ID", "Date", "Status", "Reason"], rows, title="Attendance Requests"))
                self._pause()

    def _screen_overtime_payroll(self) -> None:
        while True:
            ch = self._choose(
                "Overtime & Payroll",
                [
                    ("1", "List Overtime Requests"),
                    ("2", "Check OT Hours & Submit Overtime Request"),
                    ("3", "List Payslips"),
                    ("4", "List Advance Salary Requests"),
                    ("5", "List Loan Requests"),
                    ("b", "Back"),
                ],
            )
            if ch == "b":
                return
            if ch == "1":
                rows = self._safe("Fetching overtime requests...", lambda: list_overtime_requests(self.client, page_size=25))
                if rows is not None:
                    tbl = [[r.get("pkOvertimeRequestId"), r.get("timeline"), r.get("title"), r.get("HolidayOvertimeHours"), r.get("GazzettedHolidayOvertimeHours"), badge_for_status(r.get("approvalStatusName", ""))] for r in rows]
                    self._print(render_box_table(["ID", "Date", "Title", "Hol Hrs", "Gaz Hrs", "Status"], tbl, title="Overtime Requests"))
                self._pause()
            elif ch == "2":
                dt_s = self._ask("Work date (YYYY-MM-DD)", date.today().strftime("%Y-%m-%d"))
                info = self._safe("Calculating OT hours...", lambda: get_overtime_hours_data(self.client, dt_s))
                if info:
                    self._print(render_kv_card("Calculated OT Hours", [("Date", info["ot_date"]), ("Detected Type", info["detected_type"]), ("OT Hours", info["ot_hours"])]))
                    if info["ot_hours"] > 0:
                        title = self._ask("Title")
                        desc = self._ask("Description", title)
                        if title and self._confirm(f"Submit {info['detected_type']} OT ({info['ot_hours']}h) for {info['ot_date']}?"):
                            res = self._safe("Submitting OT...", lambda: submit_overtime_request(self.client, dt_s, title, description=desc))
                            if res:
                                self._print(green(f"✓ {res[1]} (ID: {res[2]})") if res[0] else red(f"✗ {res[1]}"))
                self._pause()
            elif ch == "3":
                slips = self._safe("Fetching payslips...", lambda: get_payslip_records(self.client))
                if slips is not None:
                    tbl = [[s.month, s.year, "Processing" if s.expected else "Available", "Yes" if s.password_protected else "No"] for s in slips]
                    self._print(render_box_table(["Month", "Year", "Status", "Protected"], tbl, title="Monthly Payslips"))
                self._pause()
            elif ch == "4":
                rows = self._safe("Fetching advance salary...", lambda: list_advance_salary_requests(self.client))
                if rows is not None:
                    self._print(render_panel("Advance Salary Requests", [str(r) for r in rows[:10]] or [dim("None")]))
                self._pause()
            elif ch == "5":
                rows = self._safe("Fetching loan requests...", lambda: list_loan_requests(self.client))
                if rows is not None:
                    self._print(render_panel("Loan Requests", [str(r) for r in rows[:10]] or [dim("None")]))
                self._pause()

    def _screen_requests(self) -> None:
        ch = self._choose(
            "Leaves, Expenses & Tickets",
            [
                ("1", "Leave Balances"),
                ("2", "Recent Leave Requests"),
                ("3", "Recent Expense Claims"),
                ("4", "HelpDesk Support Tickets"),
                ("b", "Back"),
            ],
        )
        if ch == "1":
            bals = self._safe("Fetching leave balances...", lambda: get_leave_balances(self.client))
            if bals is not None:
                rows = [[b.leave_type_name, b.entitled, b.taken, b.balance, render_progress_bar(b.balance, max(1.0, b.entitled))] for b in bals]
                self._print(render_box_table(["Type", "Entitled", "Taken", "Balance", "Remaining"], rows, title="Leave Balances"))
            self._pause()
        elif ch == "2":
            reqs = self._safe("Fetching leaves...", lambda: get_leave_requests(self.client))
            if reqs is not None:
                rows = [[r.master_id, r.leave_type_name, r.from_date, r.to_date, badge_for_status(r.status), r.reason] for r in reqs]
                self._print(render_box_table(["ID", "Type", "From", "To", "Status", "Reason"], rows, title="Leave Requests"))
            self._pause()
        elif ch == "3":
            exps = self._safe("Fetching expenses...", lambda: list_expenses(self.client))
            if exps is not None:
                rows = [[e.master_id, e.expense_date, e.category_name, e.amount, badge_for_status(e.status)] for e in exps]
                self._print(render_box_table(["ID", "Date", "Category", "Amount", "Status"], rows, title="Expense Claims"))
            self._pause()
        elif ch == "4":
            tks = self._safe("Fetching tickets...", lambda: list_tickets(self.client))
            if tks is not None:
                rows = [[t.ticket_id, t.ticket_code, t.title, t.priority, badge_for_status(t.status)] for t in tks]
                self._print(render_box_table(["ID", "Code", "Title", "Priority", "Status"], rows, title="HelpDesk Tickets"))
            self._pause()

    def _screen_approvals(self) -> None:
        inbox = self._safe("Loading inbox & approvals...", lambda: get_unified_inbox(self.client))
        if not inbox:
            self._pause()
            return
        flat: List[Tuple[str, Any]] = []
        for domain, items in inbox["approvals"].items():
            for it in items:
                flat.append((domain, it))
        if not flat:
            self._print(green("✓ No pending approvals awaiting your action."))
            self._pause()
            return
        rows = [[idx + 1, dom.capitalize(), it.request_id, it.employee_name, it.submission_date, it.details] for idx, (dom, it) in enumerate(flat)]
        self._print(render_box_table(["#", "Domain", "ID", "Employee", "Date", "Details"], rows, title="Pending Approvals"))
        pick = self._ask("Enter # to approve/reject (or Enter to go back)", "")
        if pick.isdigit() and 1 <= int(pick) <= len(flat):
            dom, item = flat[int(pick) - 1]
            act = self._ask("Action (Approved/Rejected)", "Approved")
            comments = self._ask("Comments", f"{act} via FlowHCM UI")
            if self._confirm(f"Confirm {act} for {dom} #{item.request_id} ({item.employee_name})?"):
                res = self._safe("Processing approval...", lambda: dispatch_approval(self.client, dom, item.request_id, action=act, comments=comments))
                if res:
                    self._print(green(f"✓ {res[1]}") if res[0] else red(f"✗ {res[1]}"))
            self._pause()

    def _screen_dashboards(self) -> None:
        panels = list_dashboard_panels()
        cats = sorted({v["category"] for v in panels.values()})
        cat_opts = [(str(i + 1), c) for i, c in enumerate(cats)] + [("b", "Back")]
        pick_c = self._choose("Dashboard Categories", cat_opts)
        if pick_c == "b":
            return
        cat = cats[int(pick_c) - 1]
        cat_panels = sorted(k for k, v in panels.items() if v["category"] == cat)
        p_opts = [(str(i + 1), f"{k} — {panels[k]['description']}") for i, k in enumerate(cat_panels)] + [("b", "Back")]
        pick_p = self._choose(f"Panels ({cat})", p_opts)
        if pick_p == "b":
            return
        slug = cat_panels[int(pick_p) - 1]
        data = self._safe(f"Fetching {slug}...", lambda: fetch_dashboard_panel(self.client, slug))
        if data is not None:
            pairs = [(k, f"{len(v)} item(s)" if isinstance(v, list) else str(v)[:70]) for k, v in data.items() if v]
            self._print(render_kv_card(f"Dashboard: {slug}", pairs[:18]))
        self._pause()

    def _screen_admin(self) -> None:
        ch = self._choose(
            "Admin & HR Operations",
            [
                ("1", "Search Employees"),
                ("2", "Departments"),
                ("3", "Company Holidays & Gazetted Holidays"),
                ("4", "Day / Month / Attendance Closing Status"),
                ("5", "System Logs (Login / Data / Exception)"),
                ("b", "Back"),
            ],
        )
        if ch == "b":
            return
        if ch == "1":
            name = self._ask("Filter name (optional)", "")
            rows = self._safe("Searching employees...", lambda: list_employees(self.client, name=name, page_size=25))
            if rows is not None:
                self._print(render_panel(f"Employees ({len(rows)})", [str(r)[:100] for r in rows[:15]] or [dim("None")]))
        elif ch == "2":
            rows = self._safe("Fetching departments...", lambda: list_departments(self.client))
            if rows is not None:
                self._print(render_panel(f"Departments ({len(rows)})", [str(r)[:100] for r in rows[:20]] or [dim("None")]))
        elif ch == "3":
            hols = self._safe("Fetching holidays...", lambda: list_holidays(self.client))
            ghols = self._safe("Fetching gazetted holidays...", lambda: list_gazetted_holidays(self.client))
            self._print(render_panel("Holidays & Gazetted Holidays", [f"Holidays: {len(hols or [])}", f"Gazetted: {len(ghols or [])}"]))
        elif ch == "4":
            dc = self._safe("Fetching day close...", lambda: list_day_close(self.client, page_size=10))
            mc = self._safe("Fetching month close...", lambda: list_month_close(self.client, page_size=10))
            ac = self._safe("Fetching attendance close...", lambda: list_attendance_close(self.client, page_size=10))
            self._print(render_kv_card("Closing Status", [("Day Close rows", len(dc or [])), ("Month Close rows", len(mc or [])), ("Attendance Close rows", len(ac or []))]))
        elif ch == "5":
            ltype = self._ask("Log type (login/data/exception)", "login")
            rows = self._safe("Fetching system logs...", lambda: list_system_logs(self.client, log_type=ltype, page_size=15))
            if rows is not None:
                self._print(render_panel(f"System Logs ({ltype})", [str(r)[:100] for r in rows[:15]] or [dim("None")]))
        self._pause()

    def _screen_auth(self) -> None:
        env_path = getattr(self.client.auth, "env_file", None) or find_env_file()
        file_env = load_env_file(env_path)
        origin = file_env.get("FLOWHCM_ORIGIN") or getattr(self.client.auth, "origin", "")

        ch = self._choose(
            "Authentication & Browser Token Refresh",
            [
                ("1", "Check Token Validity"),
                ("2", "Refresh Token in Browser (reuses saved session)"),
                ("3", "Login with Domain in Browser (fresh sign-in)"),
                ("b", "Back"),
            ],
        )
        if ch == "b":
            return
        if ch == "1":
            res = self._safe("Checking token validity...", self.client.check_token_expiry)
            if res is not None:
                valid = res.get("code") == 200 and res.get("IsTokenExist") is not False
                self._print(green("✓ Token is VALID.") if valid else red("✗ Token is EXPIRED. Choose option 2 or 3 to refresh."))
        elif ch in ("2", "3"):
            domain = self._ask("FlowHCM web domain", origin)
            if not domain:
                self._print(red("Domain is required."))
                self._pause()
                return
            profile_name = get_active_profile_name()
            creds = self._safe(
                "Waiting for Chrome login...",
                lambda: capture_browser_auth(
                    domain,
                    profile_dir=default_browser_profile_dir(profile_name),
                    existing_token=file_env.get("FLOWHCM_TOKEN", ""),
                    force_new_login=(ch == "3"),
                ),
            )
            if creds:
                save_env_file(env_path, creds)
                try:
                    self.client.auth = resolve_auth_config(env_file=env_path)
                except Exception:
                    pass
                self._print(green(f"✓ Saved refreshed credentials to {env_path}."))
        self._pause()


def run_interactive_ui(client: FlowHCMTransport) -> int:
    """Launch the interactive terminal UI when running in an interactive TTY."""
    if not sys.stdin.isatty():
        print(red("Error: `flowhcm ui` requires an interactive terminal (TTY). Use `--json` or subcommands for automation.", stream=sys.stderr), file=sys.stderr)
        return 1
    return FlowHCMInteractiveUI(client).run()

"""Command-line interface for FlowHCM."""

from __future__ import annotations

import argparse
import calendar
import getpass
import json
import sys
from datetime import date, datetime, timedelta
from typing import Any, List, Optional

from flowhcm import __version__
from flowhcm.approvals import (
    get_pending_approvals,
    get_pending_attendance_approvals,
    get_pending_expense_approvals,
    get_pending_payroll_approvals,
    get_pending_performance_approvals,
    get_pending_recruitment_approvals,
    process_attendance_approval,
    process_employee_approval,
    process_expense_approval,
    process_leave_approval,
    process_payroll_approval,
    process_performance_approval,
    process_recruitment_approval,
    process_training_approval,
)
from flowhcm.attendance import (
    cancel_attendance_request,
    get_absent_deductions,
    get_attendance_approval_route,
    get_attendance_compare_data,
    get_attendance_detail_data,
    get_attendance_flags,
    get_attendance_requests,
    get_missing_attendance_days,
    punch_attendance,
    submit_attendance_batch,
    submit_remote_work,
    validate_manual_attendance,
)
from flowhcm.client import FlowHCMAPIError, FlowHCMClient, TokenExpiredError
from flowhcm.cockpit import format_today_oneline, get_today_snapshot, get_unified_inbox
from flowhcm.completions import generate_completion
from flowhcm.config import (
    find_env_file,
    get_active_profile_name,
    list_profiles,
    load_env_file,
    parse_curl_command,
    profile_env_path,
    resolve_auth_config,
    save_env_file,
    set_active_profile,
)
from flowhcm.dashboard import (
    get_attendance_dashboard_summary,
    get_celebrations,
    get_full_dashboard,
    get_user_profile,
)
from flowhcm.expense import (
    cancel_expense,
    download_expense_attachment,
    get_expense_approval_route,
    get_expense_detail,
    get_expense_dropdowns,
    get_expense_types_by_category,
    list_expenses,
    submit_expense,
)
from flowhcm.formatters import (
    badge_for_flag,
    badge_for_status,
    bold,
    cyan,
    dim,
    format_error_json,
    format_json,
    format_table,
    green,
    red,
    yellow,
)
from flowhcm.leave import (
    cancel_leave_request,
    download_leave_attachment,
    get_leave_approval_route,
    get_leave_balances,
    get_leave_day_count,
    get_leave_durations,
    get_leave_requests,
    resolve_leave_quota,
    submit_leave_request,
)
from flowhcm.mcp_server import FlowHCMMCPServer
from flowhcm.models import (
    DATE_FMT_API,
    ShiftConfig,
    generate_month_dates,
    generate_range_dates,
    parse_date,
    parse_int_ranges,
    parse_weekdays,
)
from flowhcm.notifications import get_notifications, mark_notified, mark_notifications_read
from flowhcm.payroll import (
    build_payslip_viewer_url,
    download_payslip_pdf,
    download_tax_certificate,
    get_monthly_salary_summary,
    get_payroll_trend,
    get_payslip_records,
    get_salary_breakdown,
    get_salary_history,
    get_yearly_salary,
)
from flowhcm.performance import (
    get_employee_kpis,
    get_pending_evaluations,
    get_performance_approval_route,
    list_performance_evaluations,
    validate_performance_deadline,
)
from flowhcm.profile import (
    change_password,
    download_employee_document,
    get_employee_assets,
    get_employee_dependents,
    get_employee_documents,
    get_employee_schedule,
)
from flowhcm.reports import REPORT_CATALOG, download_report, run_report
from flowhcm.team import (
    download_dashboard_attachment,
    get_company_news,
    get_hr_policies,
    get_managers,
    get_team_members,
)
from flowhcm.ticket import (
    cancel_ticket,
    download_ticket_attachment,
    get_ticket_chats,
    get_ticket_dropdowns,
    list_tickets,
    send_ticket_chat,
    submit_ticket,
    update_ticket_status,
)
from flowhcm.training import (
    cancel_training_request,
    download_training_document,
    get_training_approval_route,
    get_training_dashboard,
    get_training_dropdowns,
    list_training_requests,
    submit_training_request,
)
from flowhcm.workplace import (
    cancel_desk_request,
    get_desk_dropdowns,
    get_org_chart,
    get_poll_options,
    get_polls,
    get_room_seats,
    list_desk_requests,
    submit_desk_request,
    undo_vote,
    vote_poll,
)

from flowhcm.cli_extended import register_extended_cli

KNOWN_TOP_COMMANDS = {
    "init", "auth", "today", "inbox", "notify", "attendance", "leave", "expense",
    "ticket", "approvals", "payroll", "overtime", "performance", "training",
    "workplace", "profile", "team", "company", "dashboard", "admin", "user",
    "report", "mcp", "completion",
}

_GLOBAL_VALUE_FLAGS = {
    "--env-file", "--profile", "--base-url", "--origin", "--token",
    "--current-user", "--client-id", "--employee-id", "--employee-name",
}

_LEGACY_ATTENDANCE_FLAGS = {
    "--year", "--month", "--months", "--days", "--from", "--to",
    "--weekdays", "--exclude", "--sign-in", "--sign-out",
    "--overnight", "--no-overnight", "--reason", "--reason-type-id", "--delay",
}


class _CompatBooleanOptionalAction(argparse.Action):
    """Python 3.8+ compatible BooleanOptionalAction."""

    def __init__(self, option_strings, dest, default=None, required=False, help=None):
        _opts = []
        for opt in option_strings:
            _opts.append(opt)
            if opt.startswith("--"):
                _opts.append(f"--no-{opt[2:]}")
        super().__init__(option_strings=_opts, dest=dest, nargs=0, default=default, required=required, help=help)

    def __call__(self, parser, namespace, values, option_string=None):
        if option_string and option_string in self.option_strings:
            setattr(namespace, self.dest, not option_string.startswith("--no-"))


BooleanOptionalAction = getattr(argparse, "BooleanOptionalAction", _CompatBooleanOptionalAction)


def get_client(args: argparse.Namespace) -> FlowHCMClient:
    auth = resolve_auth_config(
        explicit_env=getattr(args, "env_file", None),
        profile=getattr(args, "profile", None),
        token=getattr(args, "token", None),
        client_id=getattr(args, "client_id", None),
        current_user=getattr(args, "current_user", None),
        employee_id=getattr(args, "employee_id", None),
        employee_name=getattr(args, "employee_name", None),
        base_url=getattr(args, "base_url", None),
        origin=getattr(args, "origin", None),
    )
    return FlowHCMClient(auth, verbose=bool(getattr(args, "verbose", False)))


def _print_approval_route(title: str, steps: List[dict[str, Any]], as_json: bool) -> int:
    if as_json:
        print(format_json(steps))
        return 0
    if not steps:
        print(dim(f"No approval routing information returned for {title}."))
        return 0
    print(bold(f"\n=== Approval Route for {title} ===\n"))
    headers = ["Level / Stage", "Approver Name", "Status", "Comments"]
    aligns = ["left", "left", "center", "left"]
    rows = [
        [
            s.get("statusName", "--"),
            bold(s.get("employeeName", "--")),
            badge_for_status(s.get("action", "--")),
            s.get("comments", "--"),
        ]
        for s in steps
    ]
    print(format_table(headers, rows, aligns))
    return 0


def _print_action_result(as_json: bool, payload: dict[str, Any], success_msg: str, err_msg: str) -> int:
    ok = bool(payload.get("ok"))
    if as_json:
        print(format_json(payload))
        return 0 if ok else 1
    if ok:
        print(green(f"✓ {success_msg}"))
        return 0
    print(red(f"✗ {err_msg}", stream=sys.stderr), file=sys.stderr)
    return 1


# ---------------------------------------------------------------------------
# Auth & Profile Management Commands
# ---------------------------------------------------------------------------

def handle_auth_status(args: argparse.Namespace) -> int:
    client = get_client(args)
    as_json = bool(getattr(args, "json", False))
    try:
        res = client.check_token_expiry()
        is_exist = res.get("IsTokenExist")
        code = res.get("code")
        valid = code == 200 and is_exist is not False
        if as_json:
            print(format_json({
                "valid": valid,
                "env_file": str(client.auth.env_file),
                "employee_id": client.auth.employee_id,
                "employee_name": client.auth.employee_name,
                "current_user": client.auth.current_user,
                "client_id": client.auth.client_id,
                "response": res,
            }))
            return 0 if valid else 1

        print(bold("=== FlowHCM Configuration & Authentication Status ==="))
        print(f"Env file:      {cyan(str(client.auth.env_file))}")
        print(f"Employee ID:   {cyan(str(client.auth.employee_id))} ({client.auth.employee_name})")
        print(f"Current User:  {cyan(str(client.auth.current_user))}")
        print(f"Client ID:     {cyan(str(client.auth.client_id))}")
        tok = client.auth.token
        token_preview = f"{tok[:12]}...{tok[-12:]}" if len(tok) > 24 else tok
        print(f"Token:         {dim(token_preview)}")

        if valid:
            print(green("\n✓ Token is VALID and active."))
            return 0
        print(red("\n✗ Token is EXPIRED or invalid (IsTokenExist: false)."))
        print(yellow("  Log into FlowHCM and run: flowhcm auth set-curl \"<copied-curl>\""))
        print(yellow("  Or run: flowhcm auth login --email <your-email>"))
        return 1
    except Exception as e:
        if as_json:
            print(format_json({"valid": False, "env_file": str(client.auth.env_file), "error": str(e)}))
            return 1
        print(red(f"\n✗ Error checking token: {e}"))
        return 1


def _autofetch_profile_into_env(env_path, args: argparse.Namespace) -> None:
    """Populate FLOWHCM_EMPLOYEE_ID and FLOWHCM_EMPLOYEE_NAME from the API if missing."""
    file_env = load_env_file(env_path)
    if file_env.get("FLOWHCM_EMPLOYEE_ID") and file_env.get("FLOWHCM_EMPLOYEE_NAME"):
        return
    try:
        client = get_client(args)
        dash = get_full_dashboard(client)
        updates = {}
        emp_list = dash.get("employeeDashboard", []) if isinstance(dash, dict) else []
        if emp_list and isinstance(emp_list, list):
            emp = emp_list[0]
            if emp.get("employeeName"):
                updates["FLOWHCM_EMPLOYEE_NAME"] = emp["employeeName"]
        if not file_env.get("FLOWHCM_EMPLOYEE_ID"):
            dd = client.get("Common/GetAttendanceRequestDropDownData")
            if isinstance(dd, dict) and dd.get("employee"):
                emp_dd = dd["employee"][0]
                if emp_dd.get("pkEmployeeID") or emp_dd.get("employeeId"):
                    updates["FLOWHCM_EMPLOYEE_ID"] = str(emp_dd.get("pkEmployeeID") or emp_dd.get("employeeId"))
                if not updates.get("FLOWHCM_EMPLOYEE_NAME") and emp_dd.get("employeeName"):
                    updates["FLOWHCM_EMPLOYEE_NAME"] = emp_dd["employeeName"]
        if updates:
            save_env_file(env_path, updates)
            for k, v in updates.items():
                print(f"  {bold(k)} = {cyan(v)} (auto-detected)")
    except Exception:
        pass


def handle_auth_login(args: argparse.Namespace) -> int:
    env_path = find_env_file(getattr(args, "env_file", None), profile=getattr(args, "profile", None))
    file_env = load_env_file(env_path)

    base_url = getattr(args, "base_url", None) or file_env.get("FLOWHCM_BASE_URL") or input(bold("API Base URL (e.g. https://apiXX.flowhcm.com/api): ")).strip()
    origin = getattr(args, "origin", None) or file_env.get("FLOWHCM_ORIGIN") or input(bold("Portal URL (e.g. https://yourcompany.flowhcm.com): ")).strip()
    client_id = getattr(args, "client_id", None) or file_env.get("FLOWHCM_CLIENT_ID") or input(bold("Client ID (from browser network headers): ")).strip()

    email = args.email or input(bold("Email: ")).strip()
    password = args.password
    if not password:
        password = getpass.getpass(bold("Password: "))

    print(cyan(f"Authenticating as {email}..."))
    try:
        resp = FlowHCMClient.login(
            email=email,
            password=password,
            client_id=client_id,
            base_url=base_url,
            origin=origin,
        )
        if isinstance(resp, dict) and resp.get("success") is not False:
            msg_obj = resp.get("message", {})
            token = msg_obj.get("token")
            current_user_obj = msg_obj.get("currentUser", {})
            user_rights = current_user_obj.get("userRights", [])
            current_user_len = str(len(json.dumps(user_rights))) if user_rights else file_env.get("FLOWHCM_CURRENT_USER", "")
            emp_id = str(current_user_obj.get("pkEmployeeID", "") or file_env.get("FLOWHCM_EMPLOYEE_ID", ""))
            emp_name = current_user_obj.get("employeeName", "")

            if token:
                updates = {
                    "FLOWHCM_TOKEN": token,
                    "FLOWHCM_BASE_URL": base_url.rstrip("/"),
                    "FLOWHCM_CLIENT_ID": client_id,
                }
                if origin:
                    updates["FLOWHCM_ORIGIN"] = origin.rstrip("/")
                if current_user_len:
                    updates["FLOWHCM_CURRENT_USER"] = current_user_len
                if emp_id:
                    updates["FLOWHCM_EMPLOYEE_ID"] = emp_id
                if emp_name:
                    updates["FLOWHCM_EMPLOYEE_NAME"] = emp_name
                save_env_file(env_path, updates)
                print(green(f"\n✓ Successfully logged in! Credentials saved to {env_path}"))
                return handle_auth_status(args)

        print(red(f"Login failed: {resp}", stream=sys.stderr), file=sys.stderr)
        return 1
    except Exception as e:
        print(red(f"Login error: {e}", stream=sys.stderr), file=sys.stderr)
        return 1


def handle_auth_verify_otp(args: argparse.Namespace) -> int:
    env_path = find_env_file(getattr(args, "env_file", None), profile=getattr(args, "profile", None))
    file_env = load_env_file(env_path)
    base_url = getattr(args, "base_url", None) or file_env.get("FLOWHCM_BASE_URL", "")
    origin = getattr(args, "origin", None) or file_env.get("FLOWHCM_ORIGIN", "")
    client_id = getattr(args, "client_id", None) or file_env.get("FLOWHCM_CLIENT_ID", "")
    token = getattr(args, "token", None) or file_env.get("FLOWHCM_TOKEN", "")
    resp = FlowHCMClient.verify_otp(args.otp, token=token, client_id=client_id, base_url=base_url, origin=origin)
    if args.json:
        print(format_json(resp))
        return 0
    print(green(f"✓ OTP response: {resp.get('message', resp)}"))
    return 0


def handle_auth_resend_otp(args: argparse.Namespace) -> int:
    env_path = find_env_file(getattr(args, "env_file", None), profile=getattr(args, "profile", None))
    file_env = load_env_file(env_path)
    base_url = getattr(args, "base_url", None) or file_env.get("FLOWHCM_BASE_URL", "")
    origin = getattr(args, "origin", None) or file_env.get("FLOWHCM_ORIGIN", "")
    client_id = getattr(args, "client_id", None) or file_env.get("FLOWHCM_CLIENT_ID", "")
    token = getattr(args, "token", None) or file_env.get("FLOWHCM_TOKEN", "")
    resp = FlowHCMClient.resend_otp(args.email, token=token, client_id=client_id, base_url=base_url, origin=origin)
    if args.json:
        print(format_json(resp))
        return 0
    print(green(f"✓ Resend OTP response: {resp.get('message', resp)}"))
    return 0


def handle_auth_set_token(args: argparse.Namespace) -> int:
    new_token = args.new_token.strip()
    if not new_token:
        print(red("Error: Empty token provided.", stream=sys.stderr), file=sys.stderr)
        return 1

    env_path = find_env_file(getattr(args, "env_file", None), profile=getattr(args, "profile", None))
    save_env_file(env_path, {"FLOWHCM_TOKEN": new_token})
    if not args.json:
        print(green(f"✓ Updated FLOWHCM_TOKEN in {env_path}"))
    return handle_auth_status(args)


def handle_auth_set_curl(args: argparse.Namespace) -> int:
    curl_input = getattr(args, "curl_text", None)
    if not curl_input:
        print(cyan("Paste your cURL command from Chrome DevTools (Press Ctrl+D or empty line twice to submit):"))
        lines = []
        try:
            while True:
                line = input()
                if not line and lines and not lines[-1]:
                    break
                lines.append(line)
        except EOFError:
            pass
        curl_input = "\n".join(lines)

    if not curl_input.strip():
        print(red("No cURL command received.", stream=sys.stderr), file=sys.stderr)
        return 1

    extracted = parse_curl_command(curl_input)
    if "FLOWHCM_TOKEN" not in extracted:
        print(red("Error: Could not locate 'token:' header in the provided curl command.", stream=sys.stderr), file=sys.stderr)
        return 1

    env_path = find_env_file(getattr(args, "env_file", None), profile=getattr(args, "profile", None))
    save_env_file(env_path, extracted)
    if not args.json:
        print(green(f"✓ Successfully extracted and saved credentials to {env_path}:"))
        for k, v in extracted.items():
            masked = v if len(v) < 24 else f"{v[:8]}...{v[-8:]}"
            print(f"  {bold(k)} = {cyan(masked)}")
    _autofetch_profile_into_env(env_path, args)
    return handle_auth_status(args)


def handle_auth_setup(args: argparse.Namespace) -> int:
    """Interactive setup wizard for configuring any FlowHCM server."""
    env_path = find_env_file(getattr(args, "env_file", None), profile=getattr(args, "profile", None))
    print(bold("\n=== FlowHCM CLI Setup Wizard ==="))
    print(f"Config will be saved to: {cyan(str(env_path))}\n")
    print("Choose setup method:")
    print(f"  {bold('1.')} Paste a cURL command from browser DevTools {green('(Recommended - auto-detects server & token)')}")
    print(f"  {bold('2.')} Enter FlowHCM server details and log in with email/password\n")

    choice = input(bold("Select option [1/2] (default 1): ")).strip() or "1"
    if choice == "1":
        rc = handle_auth_set_curl(args)
    else:
        rc = handle_auth_login(args)

    if rc == 0:
        print(bold("\n--- Optional Default Shift & Timezone ---"))
        tz = input("Timezone (e.g. Asia/Karachi, UTC) [UTC]: ").strip() or "UTC"
        s_in = input("Default shift start time (HH:MM:SS) [09:00:00]: ").strip() or "09:00:00"
        s_out = input("Default shift end time (HH:MM:SS) [18:00:00]: ").strip() or "18:00:00"
        ov = input("Overnight shift? [y/N]: ").strip().lower()
        save_env_file(env_path, {
            "FLOWHCM_TIMEZONE": tz,
            "FLOWHCM_SHIFT_IN": s_in,
            "FLOWHCM_SHIFT_OUT": s_out,
            "FLOWHCM_SHIFT_OVERNIGHT": "true" if ov in ("y", "yes") else "false",
        })
        print(green("\n✓ Setup complete! Try running: flowhcm today"))
    return rc


def handle_auth_profiles(args: argparse.Namespace) -> int:
    profs = list_profiles()
    active = get_active_profile_name()
    if args.json:
        print(format_json({"active_profile": active, "profiles": profs}))
        return 0
    if not profs:
        print(dim("No named profiles found under ~/.config/flowhcm/profiles/"))
        print(dim("Create one with: flowhcm --profile work auth set-curl"))
        return 0
    print(bold("\n=== Saved FlowHCM Profiles ==="))
    for p in profs:
        mark = green(" (active)") if p == active else ""
        print(f"  • {cyan(p)}{mark} -> {dim(str(profile_env_path(p)))}")
    return 0


def handle_auth_use_profile(args: argparse.Namespace) -> int:
    name = None if args.name in ("default", "none", "clear") else args.name
    set_active_profile(name)
    if args.json:
        print(format_json({"active_profile": name}))
        return 0
    if name:
        print(green(f"✓ Active profile switched to '{name}' ({profile_env_path(name)})."))
    else:
        print(green("✓ Cleared active profile (using default .env discovery)."))
    return 0


# ---------------------------------------------------------------------------
# Cockpit Commands (`today`, `inbox`, `notify`)
# ---------------------------------------------------------------------------

def handle_today(args: argparse.Namespace) -> int:
    client = get_client(args)
    snap = get_today_snapshot(client, year=getattr(args, "year", None), month=getattr(args, "month", None))

    if getattr(args, "oneline", False):
        print(format_today_oneline(snap))
        return 0
    if args.json:
        print(format_json(snap))
        return 0

    prof = snap.get("profile", {})
    print(bold(f"\n=== FlowHCM Daily Cockpit ({snap['date']}) ==="))
    print(f"Employee:  {green(prof.get('employee_name', '--'))} | {prof.get('designation', '--')} ({prof.get('department', '--')})")

    missing = snap.get("missing_days", [])
    approvals_tot = snap.get("pending_approvals_total", 0)
    unread = snap.get("unread_notifications_count", 0)
    polls = snap.get("open_polls_count", 0)

    print(
        f"Summary:   "
        f"{red(f'{len(missing)} missing day(s)') if missing else green('0 missing days')} | "
        f"{yellow(f'{approvals_tot} pending approval(s)') if approvals_tot else green('0 pending approvals')} | "
        f"{cyan(f'{unread} unread alert(s)') if unread else dim('0 unread alerts')}"
        + (f" | {yellow(f'{polls} open poll(s)')}" if polls else "")
    )

    if missing:
        print(yellow(f"\nMissing Attendance ({len(missing)}): ") + ", ".join(missing[:10]))
        print(dim(f"  Run: flowhcm attendance auto-fill --year {snap['year']} --month {snap['month']} --dry-run"))

    balances = snap.get("leave_balances", [])
    if balances:
        print(bold("\nLeave Balances:"))
        print("  " + " | ".join(f"{b['leave_type']}: {green(str(b['balance']))}" for b in balances[:6]))

    notifs = snap.get("notifications", [])
    if notifs:
        print(bold("\nRecent Notifications:"))
        for n in notifs[:5]:
            badge = yellow("●") if not n["is_read"] else dim("○")
            print(f"  {badge} [{n['id']}] {bold(n['title'])}: {n['message']}")

    cels = snap.get("celebrations", [])
    if cels:
        print(bold("\nUpcoming Celebrations:"))
        for c in cels[:5]:
            print(f"  • {c['employee_name']} — {c['event_type']} ({c['event_date']})")
    return 0


def handle_inbox(args: argparse.Namespace) -> int:
    client = get_client(args)
    inbox = get_unified_inbox(client, include_read_notifications=bool(getattr(args, "all", False)))
    if args.json:
        print(format_json({
            "total_items": inbox["total_items"],
            "total_approvals": inbox["total_approvals"],
            "total_notifications": inbox["total_notifications"],
            "approvals": {k: [i.__dict__ for i in v] for k, v in inbox["approvals"].items()},
            "notifications": [n.__dict__ for n in inbox["notifications"]],
            "warnings": inbox["warnings"],
        }))
        return 0

    if inbox["total_items"] == 0:
        print(green("\n✓ Inbox is clear! No pending approvals or unread notifications."))
        return 0

    print(bold(f"\n=== FlowHCM Actionable Inbox ({inbox['total_items']} items) ==="))
    for kind in ("attendance", "leave", "expense", "ticket"):
        items = inbox["approvals"].get(kind, [])
        if items:
            print(bold(f"\nPending {kind.capitalize()} Approvals ({len(items)}):"))
            headers = ["ID", "Employee", "Date", "Details"]
            rows = [[i.request_id, i.employee_name, i.submission_date, i.details] for i in items]
            print(format_table(headers, rows))

    notifs = inbox["notifications"]
    if notifs:
        print(bold(f"\nNotifications ({len(notifs)}):"))
        headers = ["ID", "Title", "Message", "Date", "Status"]
        rows = [[n.notification_id, n.title, n.message[:60], n.created_on, badge_for_status("Read" if n.is_read else "Unread")] for n in notifs]
        print(format_table(headers, rows))
    return 0


def handle_notify_list(args: argparse.Namespace) -> int:
    client = get_client(args)
    items = get_notifications(client, include_all=bool(getattr(args, "all", False)))
    if args.json:
        print(format_json([n.__dict__ for n in items]))
        return 0
    if not items:
        print(dim("No notifications found."))
        return 0
    print(bold(f"\n=== Notifications ({len(items)}) ===\n"))
    headers = ["ID", "Title", "Message", "Date", "Status"]
    rows = [
        [n.notification_id, n.title, n.message, n.created_on, badge_for_status("Read" if n.is_read else "Unread")]
        for n in items
    ]
    print(format_table(headers, rows))
    return 0


def handle_notify_read(args: argparse.Namespace) -> int:
    client = get_client(args)
    dry = bool(getattr(args, "dry_run", False))
    ids = list(getattr(args, "ids", []) or [])
    if getattr(args, "all", False):
        notifs = get_notifications(client, include_all=False)
        ids = [n.notification_id for n in notifs if not n.is_read and n.notification_id]
        if not ids:
            if args.json:
                print(format_json({"ok": True, "marked_ids": [], "message": "No unread notifications"}))
                return 0
            print(green("✓ No unread notifications."))
            return 0
    ok, msg = mark_notifications_read(client, ids, dry_run=dry)
    return _print_action_result(args.json, {"ok": ok, "dry_run": dry, "ids": ids, "message": msg}, msg, msg)


def handle_notify_ack(args: argparse.Namespace) -> int:
    client = get_client(args)
    dry = bool(getattr(args, "dry_run", False))
    ok, msg = mark_notified(client, dry_run=dry)
    return _print_action_result(args.json, {"ok": ok, "dry_run": dry, "message": msg}, msg, msg)


# ---------------------------------------------------------------------------
# Attendance Commands
# ---------------------------------------------------------------------------

def handle_attendance_status(args: argparse.Namespace) -> int:
    client = get_client(args)
    now = datetime.now()
    year = args.year or now.year
    month = args.month or now.month
    month_name = calendar.month_name[month]

    flags = get_attendance_flags(client, year, month)
    if args.json:
        print(format_json([f.raw_item for f in flags]))
        return 0
    if not flags:
        print(yellow(f"No attendance data found for {month_name} {year}."))
        return 0

    print(bold(f"\n=== Attendance Summary: {month_name} {year} ({client.auth.employee_name}) ===\n"))
    headers = ["Date", "Day", "Status", "Actual In", "Actual Out", "Worked Hours"]
    aligns = ["left", "left", "left", "center", "center", "center"]
    rows = []
    counts: dict[str, int] = {}

    for f in flags:
        badge = badge_for_flag(f.flag_name)
        counts[f.flag_name] = counts.get(f.flag_name, 0) + 1
        rows.append([f.day_str, f.weekday_str, badge, f.actual_in or "--", f.actual_out or "--", f.worked_hours or "--"])

    print(format_table(headers, rows, aligns))

    print(bold("\nSummary Breakdown:"))
    for flag_name, count in sorted(counts.items(), key=lambda x: -x[1]):
        print(f"  {badge_for_flag(flag_name)}: {bold(str(count))} day(s)")

    absents = get_absent_deductions(client)
    if absents:
        print(yellow(f"\nCurrently Flagged for Absent Deduction ({len(absents)} days):"))
        for ab in absents:
            print(f"  {red('✗')} {ab.get('absentDate')} ({ab.get('status')})")

    return 0


def handle_attendance_missing(args: argparse.Namespace) -> int:
    client = get_client(args)
    now = datetime.now()
    year = args.year or now.year
    month = args.month or now.month
    month_name = calendar.month_name[month]

    missing_dates, absent_records = get_missing_attendance_days(client, year, month)
    if args.json:
        print(format_json([d.strftime("%Y-%m-%d") for d in missing_dates]))
        return 0

    print(bold(f"\n=== Missing Attendance for {month_name} {year} ==="))
    print(f"Total absent days in calendar: {bold(str(len(absent_records)))}")
    print(f"Missing requests to submit:    {bold(str(len(missing_dates)))}\n")

    if not missing_dates:
        print(green("✓ All absent days already have attendance requests logged!"))
        return 0

    headers = ["Date", "Day", "Status", "Action Needed"]
    aligns = ["left", "left", "left", "left"]
    rows = [
        [
            d.strftime(DATE_FMT_API),
            d.strftime("%A"),
            red("✗ Absent (No Request)"),
            cyan(f"flowhcm attendance submit --year {year} --month {month} --days {d.day}"),
        ]
        for d in missing_dates
    ]
    print(format_table(headers, rows, aligns))
    print(yellow(f"\nTo auto-submit all {len(missing_dates)} missing day(s) in one step, run:"))
    print(bold(f"  flowhcm attendance auto-fill --year {year} --month {month}"))
    return 0


def handle_attendance_list(args: argparse.Namespace) -> int:
    client = get_client(args)
    records = get_attendance_requests(
        client,
        from_date=args.from_date,
        to_date=args.to_date,
        page_size=args.page_size or 30,
    )

    if args.json:
        print(format_json([r.raw_data for r in records]))
        return 0

    if not records:
        print(dim("No attendance requests found."))
        return 0

    print(bold(f"\n=== Submitted Attendance Requests ({len(records)} records) ===\n"))
    headers = ["ID", "Attendance Date", "Approval Status", "Reason", "Category"]
    aligns = ["right", "left", "center", "left", "left"]
    rows = [
        [r.request_id, r.attendance_date, badge_for_status(r.status), r.reason, r.reason_type or "--"]
        for r in records
    ]
    print(format_table(headers, rows, aligns))
    return 0


def handle_attendance_submit(args: argparse.Namespace) -> int:
    client = get_client(args)
    shift = ShiftConfig(
        sign_in=args.sign_in or client.auth.shift_in,
        sign_out=args.sign_out or client.auth.shift_out,
        overnight=args.overnight if args.overnight is not None else client.auth.shift_overnight,
    )

    weekdays = parse_weekdays(args.weekdays or "mon-sun")
    dates: List[date] = []

    if args.from_date or args.to_date:
        if not (args.from_date and args.to_date):
            print(red("Error: Must provide both --from and --to for a date range.", stream=sys.stderr), file=sys.stderr)
            return 1
        dates = generate_range_dates(parse_date(args.from_date), parse_date(args.to_date), weekdays)
    else:
        now = datetime.now()
        year = args.year or now.year
        months = [args.month or now.month]
        if args.months:
            months = parse_int_ranges(args.months)
        days = parse_int_ranges(args.days) if args.days else None

        for m in months:
            dates.extend(generate_month_dates(year, m, days, weekdays))

    if args.exclude:
        excluded = {parse_date(x.strip()) for x in args.exclude.split(",") if x.strip()}
        dates = [d for d in dates if d not in excluded]

    if not dates:
        if args.json:
            print(format_json({"ok": False, "error": "No dates matched criteria", "dates": []}))
            return 1
        print(yellow("No dates matched the specified criteria."), file=sys.stderr)
        return 1

    if not args.json:
        print(bold(f"\nSubmitting Attendance Request(s) for {len(dates)} day(s):"))
        for d in dates:
            out_d = d + timedelta(days=1) if shift.overnight else d
            print(f"  {d.strftime(DATE_FMT_API)}  in={shift.sign_in}  out={out_d.strftime(DATE_FMT_API)} {shift.sign_out}")

        if not args.yes and not args.dry_run:
            ans = input(bold(f"\nConfirm submitting {len(dates)} attendance request(s)? [y/N] ")).strip().lower()
            if ans not in {"y", "yes"}:
                print(dim("Aborted by user."))
                return 0
    elif not args.yes and not args.dry_run:
        print(format_error_json("Non-interactive --json submission requires -y/--yes or --dry-run.", "confirmation_required"), file=sys.stderr)
        return 1

    results: List[dict[str, Any]] = []

    def progress(work_day: date, success: bool, msg: str, req_id: Optional[int]) -> None:
        label = work_day.strftime(DATE_FMT_API)
        results.append({"date": work_day.strftime("%Y-%m-%d"), "ok": success, "message": msg, "request_id": req_id})
        if not args.json:
            if success:
                id_info = f" (id={req_id})" if req_id else ""
                print(f"[{label}] {green('✓')} {msg}{id_info}")
            else:
                print(f"[{label}] {red('✗', stream=sys.stderr)} {msg}", file=sys.stderr)

    ok, fail = submit_attendance_batch(
        client,
        dates,
        shift,
        reason=args.reason or "",
        reason_type_id=args.reason_type_id or "4",
        delay=args.delay,
        dry_run=args.dry_run,
        progress_callback=progress,
    )
    if args.json:
        print(format_json({"ok": fail == 0, "dry_run": args.dry_run, "succeeded": ok, "failed": fail, "results": results}))
        return 0 if fail == 0 else 1

    print(bold(f"\nCompleted. Succeeded: {green(str(ok))} | Failed: {red(str(fail))} | Total: {len(dates)}"))
    return 0 if fail == 0 else 1


def handle_attendance_auto_fill(args: argparse.Namespace) -> int:
    client = get_client(args)
    now = datetime.now()
    year = args.year or now.year
    month = args.month or now.month
    month_name = calendar.month_name[month]

    if not args.json:
        print(cyan(f"Scanning for missing attendance dates in {month_name} {year}..."))
    missing_dates, _ = get_missing_attendance_days(client, year, month)

    if not missing_dates:
        if args.json:
            print(format_json({"ok": True, "missing": [], "succeeded": 0, "failed": 0}))
            return 0
        print(green(f"✓ No missing attendance dates in {month_name} {year}. Everything is up to date!"))
        return 0

    if not args.json:
        print(bold(f"Found {len(missing_dates)} missing day(s) to auto-fill:"))
        for d in missing_dates:
            print(f"  - {d.strftime(DATE_FMT_API)} ({d.strftime('%A')})")

        if not args.yes and not args.dry_run:
            ans = input(bold(f"\nAuto-fill attendance for these {len(missing_dates)} day(s)? [y/N] ")).strip().lower()
            if ans not in {"y", "yes"}:
                print(dim("Aborted by user."))
                return 0
    elif not args.yes and not args.dry_run:
        print(format_error_json("Non-interactive --json auto-fill requires -y/--yes or --dry-run.", "confirmation_required"), file=sys.stderr)
        return 1

    shift = ShiftConfig(
        sign_in=args.sign_in or client.auth.shift_in,
        sign_out=args.sign_out or client.auth.shift_out,
        overnight=args.overnight if args.overnight is not None else client.auth.shift_overnight,
    )

    results: List[dict[str, Any]] = []

    def progress(work_day: date, success: bool, msg: str, req_id: Optional[int]) -> None:
        label = work_day.strftime(DATE_FMT_API)
        results.append({"date": work_day.strftime("%Y-%m-%d"), "ok": success, "message": msg, "request_id": req_id})
        if not args.json:
            if success:
                id_info = f" (id={req_id})" if req_id else ""
                print(f"[{label}] {green('✓')} {msg}{id_info}")
            else:
                print(f"[{label}] {red('✗', stream=sys.stderr)} {msg}", file=sys.stderr)

    ok, fail = submit_attendance_batch(
        client,
        missing_dates,
        shift,
        reason=args.reason or "",
        reason_type_id=args.reason_type_id or "4",
        delay=args.delay,
        dry_run=args.dry_run,
        progress_callback=progress,
    )
    if args.json:
        print(format_json({"ok": fail == 0, "dry_run": args.dry_run, "succeeded": ok, "failed": fail, "results": results}))
        return 0 if fail == 0 else 1

    print(bold(f"\nAuto-fill completed. Succeeded: {green(str(ok))} | Failed: {red(str(fail))} | Total: {len(missing_dates)}"))
    return 0 if fail == 0 else 1


def handle_attendance_cancel(args: argparse.Namespace) -> int:
    client = get_client(args)
    dry = bool(getattr(args, "dry_run", False))
    success, msg = cancel_attendance_request(client, args.request_id, comments=args.reason or "Cancelled by user", dry_run=dry)
    return _print_action_result(
        args.json,
        {"ok": success, "dry_run": dry, "request_id": args.request_id, "message": msg},
        f"Attendance request {args.request_id}: {msg}",
        f"Failed to cancel attendance request {args.request_id}: {msg}",
    )


def handle_attendance_route(args: argparse.Namespace) -> int:
    client = get_client(args)
    steps = get_attendance_approval_route(client, args.request_id)
    return _print_approval_route(f"Attendance Request #{args.request_id}", steps, args.json)


def handle_attendance_punch(args: argparse.Namespace) -> int:
    client = get_client(args)
    punch_type = getattr(args, "type", "in") or "in"
    remarks = getattr(args, "remarks", "") or f"Web Clock-{punch_type.capitalize()}"
    work_from = getattr(args, "work_from", "Office") or "Office"
    lat = float(getattr(args, "latitude", 0.0) or 0.0)
    lon = float(getattr(args, "longitude", 0.0) or 0.0)
    dry = bool(getattr(args, "dry_run", False))
    success, msg = punch_attendance(
        client, punch_type=punch_type, remarks=remarks, work_from=work_from, latitude=lat, longitude=lon, dry_run=dry
    )
    return _print_action_result(
        args.json,
        {"ok": success, "dry_run": dry, "type": punch_type, "work_from": work_from, "message": msg},
        msg,
        f"Failed to punch attendance: {msg}",
    )


def handle_attendance_remote(args: argparse.Namespace) -> int:
    client = get_client(args)
    day = parse_date(args.date) if getattr(args, "date", None) else date.today()
    remarks = getattr(args, "remarks", "") or "Work from home"
    lat = float(getattr(args, "latitude", 0.0) or 0.0)
    lon = float(getattr(args, "longitude", 0.0) or 0.0)
    dry = bool(getattr(args, "dry_run", False))
    success, msg = submit_remote_work(client, work_day=day, remarks=remarks, latitude=lat, longitude=lon, dry_run=dry)
    return _print_action_result(
        args.json,
        {"ok": success, "dry_run": dry, "date": day.strftime("%Y-%m-%d"), "message": msg},
        msg,
        f"Failed to submit remote work: {msg}",
    )


def handle_attendance_diff(args: argparse.Namespace) -> int:
    client = get_client(args)
    data = get_attendance_compare_data(client, args.request_id)
    if args.json:
        print(format_json(data))
        return 0
    print(bold(f"\n=== Attendance Compare for Request #{args.request_id} ==="))
    print(format_json(data))
    return 0


def handle_attendance_validate(args: argparse.Namespace) -> int:
    client = get_client(args)
    ok, msg = validate_manual_attendance(client)
    return _print_action_result(args.json, {"ok": ok, "message": msg}, msg, msg)


def handle_attendance_detail(args: argparse.Namespace) -> int:
    client = get_client(args)
    data = get_attendance_detail_data(client, args.date or date.today())
    print(format_json(data))
    return 0


def handle_attendance_summary(args: argparse.Namespace) -> int:
    client = get_client(args)
    data = get_attendance_dashboard_summary(client)
    print(format_json(data))
    return 0


# ---------------------------------------------------------------------------
# Leave Commands
# ---------------------------------------------------------------------------

def handle_leave_balance(args: argparse.Namespace) -> int:
    client = get_client(args)
    balances = get_leave_balances(client)
    if args.json:
        print(format_json([b.raw_data for b in balances]))
        return 0

    if not balances:
        print(dim("No leave balance data found."))
        return 0

    print(bold(f"\n=== Leave Balances ({client.auth.employee_name}) ===\n"))
    headers = ["Leave Type", "Entitled", "Taken", "Pending", "Remaining Balance", "Quota ID"]
    aligns = ["left", "right", "right", "right", "right", "right"]
    rows = []
    for b in balances:
        rem_str = f"{b.balance:.1f}"
        rem_badge = green(rem_str) if b.balance > 0 else dim(rem_str)
        rows.append([b.leave_type_name, f"{b.entitled:.1f}", f"{b.taken:.1f}", f"{b.pending:.1f}", rem_badge, b.quota_id])
    print(format_table(headers, rows, aligns))
    return 0


def handle_leave_check(args: argparse.Namespace) -> int:
    client = get_client(args)
    quota = resolve_leave_quota(client, args.type)
    if not quota:
        print(red(f"Error: Unknown leave type '{args.type}'.", stream=sys.stderr), file=sys.stderr)
        return 1
    res = get_leave_day_count(
        client,
        from_date=args.from_date,
        to_date=args.to_date,
        leave_type_id=quota.leave_type_id,
        duration_id=args.duration_id,
    )
    payload = {
        "leave_type": quota.leave_type_name,
        "balance": quota.balance,
        "from_date": args.from_date,
        "to_date": args.to_date or args.from_date,
        "club_count": res.club_count,
        "sandwich_count": res.sandwich_count,
        "message": res.message,
    }
    if args.json:
        print(format_json(payload))
        return 0
    print(bold(f"\n=== Leave Day Check ({quota.leave_type_name}) ==="))
    print(f"Remaining Balance: {green(str(quota.balance))}")
    print(f"Effective Days:    {cyan(str(res.club_count))}")
    print(f"Sandwich Days:     {yellow(str(res.sandwich_count)) if res.sandwich_count else '0'}")
    if res.message:
        print(f"Message:           {res.message}")
    return 0


def handle_leave_durations(args: argparse.Namespace) -> int:
    client = get_client(args)
    quota = resolve_leave_quota(client, args.type)
    if not quota:
        print(red(f"Error: Unknown leave type '{args.type}'.", stream=sys.stderr), file=sys.stderr)
        return 1
    durations = get_leave_durations(client, quota.leave_type_id)
    if args.json:
        print(format_json(durations))
        return 0
    if not durations:
        print(dim(f"No duration metadata returned for {quota.leave_type_name}."))
        return 0
    print(bold(f"\n=== Valid Durations for {quota.leave_type_name} ==="))
    for d in durations:
        did = d.get("pkLeaveDurationID") or d.get("id") or "--"
        name = d.get("durationName") or d.get("name") or str(d)
        print(f"  [{did}] {name}")
    return 0


def handle_leave_list(args: argparse.Namespace) -> int:
    client = get_client(args)
    records = get_leave_requests(client, page_size=args.page_size or 20)
    if args.json:
        print(format_json([r.raw_data for r in records]))
        return 0
    if not records:
        print(dim("No leave requests found."))
        return 0

    print(bold(f"\n=== Submitted Leave Requests ({len(records)} records) ===\n"))
    headers = ["ID", "Leave Type", "From Date", "To Date", "Status", "Reason"]
    aligns = ["right", "left", "left", "left", "center", "left"]
    rows = [
        [r.master_id, r.leave_type_name, r.from_date, r.to_date, badge_for_status(r.status), r.reason]
        for r in records
    ]
    print(format_table(headers, rows, aligns))
    return 0


def handle_leave_submit(args: argparse.Namespace) -> int:
    client = get_client(args)
    leave_type = args.type.strip()
    from_date_val = args.from_date
    to_date_val = args.to_date or from_date_val
    reason = args.reason

    quota = resolve_leave_quota(client, leave_type)
    if not quota:
        all_quotas = get_leave_balances(client)
        avail = ", ".join(q.leave_type_name for q in all_quotas)
        if args.json:
            print(format_error_json(f"Unknown leave type '{leave_type}'. Available: {avail}", "validation_error"), file=sys.stderr)
            return 1
        print(red(f"Error: Unknown leave type '{leave_type}'. Available types: {avail}", stream=sys.stderr), file=sys.stderr)
        return 1

    if not args.json:
        print(bold("\nSubmitting Leave Request:"))
        print(f"  Leave Category: {cyan(quota.leave_type_name)} (Current Balance: {quota.balance})")
        print(f"  Period:         {from_date_val} to {to_date_val}")
        print(f"  Reason:         {reason or quota.leave_type_name}")
        if getattr(args, "attach", None):
            print(f"  Attachment:     {args.attach}")

        if not args.yes and not args.dry_run:
            ans = input(bold(f"\nConfirm submitting {quota.leave_type_name} request? [y/N] ")).strip().lower()
            if ans not in {"y", "yes"}:
                print(dim("Aborted by user."))
                return 0
    elif not args.yes and not args.dry_run:
        print(format_error_json("Non-interactive --json submission requires -y/--yes or --dry-run.", "confirmation_required"), file=sys.stderr)
        return 1

    success, msg, leave_id = submit_leave_request(
        client,
        leave_type_query=leave_type,
        from_date=from_date_val,
        to_date=to_date_val,
        reason=reason,
        duration_id=getattr(args, "duration_id", 702) or 702,
        attachment_path=getattr(args, "attach", None),
        dry_run=args.dry_run,
    )
    return _print_action_result(
        args.json,
        {"ok": success, "dry_run": args.dry_run, "leave_id": leave_id, "message": msg},
        f"{msg}" + (f" (ID: {leave_id})" if leave_id else ""),
        f"Failed to create leave request: {msg}",
    )


def handle_leave_cancel(args: argparse.Namespace) -> int:
    client = get_client(args)
    dry = bool(getattr(args, "dry_run", False))
    success, msg = cancel_leave_request(
        client,
        args.request_id,
        leave_type_id=getattr(args, "type_id", None),
        comments=args.reason or "Cancelled by user",
        dry_run=dry,
    )
    return _print_action_result(
        args.json,
        {"ok": success, "dry_run": dry, "request_id": args.request_id, "message": msg},
        f"Leave request {args.request_id}: {msg}",
        f"Failed to cancel leave request {args.request_id}: {msg}",
    )


def handle_leave_route(args: argparse.Namespace) -> int:
    client = get_client(args)
    steps = get_leave_approval_route(client, args.request_id)
    return _print_approval_route(f"Leave Request #{args.request_id}", steps, args.json)


def handle_leave_download_attachment(args: argparse.Namespace) -> int:
    client = get_client(args)
    data, written = download_leave_attachment(
        client,
        file_name=args.file_name,
        leave_request_id=args.request_id,
        out_path=args.out or args.file_name,
    )
    return _print_action_result(
        args.json,
        {"ok": True, "path": str(written), "bytes": len(data)},
        f"Downloaded attachment to {written} ({len(data)} bytes)",
        "Download failed",
    )


# ---------------------------------------------------------------------------
# Expense Commands
# ---------------------------------------------------------------------------

def handle_expense_list(args: argparse.Namespace) -> int:
    client = get_client(args)
    records = list_expenses(
        client,
        page=getattr(args, "page", 1) or 1,
        page_size=getattr(args, "page_size", 20) or 20,
        approval_status=getattr(args, "status", 0) or 0,
        year=getattr(args, "year", 0) or 0,
        month=getattr(args, "month", 0) or 0,
    )
    if args.json:
        print(format_json([r.raw_data for r in records]))
        return 0
    if not records:
        print(dim("No expense claims found."))
        return 0

    print(bold(f"\n=== Expense Reimbursement Claims ({len(records)} records) ===\n"))
    headers = ["ID", "Date", "Category", "Amount", "Status", "Description"]
    aligns = ["right", "left", "left", "right", "center", "left"]
    rows = []
    for r in records:
        amt_str = f"{r.amount:,.2f}" + (f" {r.currency}" if r.currency else "")
        rows.append([r.master_id, r.expense_date, r.category_name, amt_str, badge_for_status(r.status), r.description or "--"])
    print(format_table(headers, rows, aligns))
    return 0


def handle_expense_categories(args: argparse.Namespace) -> int:
    client = get_client(args)
    data = get_expense_dropdowns(client)
    if args.json:
        print(format_json(data))
        return 0
    cats = data.get("reimbursementCategory", [])
    types = data.get("reimbursementType", [])
    print(bold("\n=== Expense Reimbursement Categories ==="))
    for c in cats:
        print(f"  [{c.get('categoryId')}] {bold(c.get('categoryName', ''))}")
    print(bold("\n=== Expense Reimbursement Types ==="))
    for t in types:
        print(f"  [{t.get('typeId')}] {t.get('typeName', '')} (Category ID: {t.get('fkCategoryId')})")
    return 0


def handle_expense_types(args: argparse.Namespace) -> int:
    client = get_client(args)
    data = get_expense_types_by_category(client, args.category_id, year=getattr(args, "year", None))
    if args.json:
        print(format_json(data))
        return 0
    print(format_json(data))
    return 0


def handle_expense_detail(args: argparse.Namespace) -> int:
    client = get_client(args)
    data = get_expense_detail(client, args.request_id)
    print(format_json(data))
    return 0


def handle_expense_submit(args: argparse.Namespace) -> int:
    client = get_client(args)
    d = parse_date(args.date) if getattr(args, "date", None) else date.today()
    dry = bool(getattr(args, "dry_run", False))
    success, msg, req_id = submit_expense(
        client,
        expense_date=d,
        category_id=args.category_id,
        type_id=args.type_id,
        amount=args.amount,
        description=args.description,
        is_advance=1 if getattr(args, "advance", False) else 0,
        attachment_path=getattr(args, "attach", None),
        dry_run=dry,
    )
    return _print_action_result(
        args.json,
        {"ok": success, "dry_run": dry, "request_id": req_id, "message": msg},
        f"Expense claim processed. Request ID: {req_id or '--'} ({msg})",
        f"Failed to submit expense: {msg}",
    )


def handle_expense_cancel(args: argparse.Namespace) -> int:
    client = get_client(args)
    dry = bool(getattr(args, "dry_run", False))
    success, msg = cancel_expense(client, [args.request_id], comments=getattr(args, "reason", "Cancelled by user"), dry_run=dry)
    return _print_action_result(
        args.json,
        {"ok": success, "dry_run": dry, "request_id": args.request_id, "message": msg},
        f"Expense claim #{args.request_id}: {msg}",
        f"Failed to cancel expense: {msg}",
    )


def handle_expense_route(args: argparse.Namespace) -> int:
    client = get_client(args)
    steps = get_expense_approval_route(client, args.request_id)
    if args.json:
        print(format_json([s.raw_data for s in steps]))
        return 0
    if not steps:
        print(dim(f"No approval routing found for expense request #{args.request_id}."))
        return 0
    print(bold(f"\n=== Approval Route for Expense Request #{args.request_id} ===\n"))
    headers = ["Approver Name", "Status", "Action", "Comments"]
    aligns = ["left", "center", "left", "left"]
    rows = [[s.employee_name, badge_for_status(s.status_name), s.action, s.comments] for s in steps]
    print(format_table(headers, rows, aligns))
    return 0


def handle_expense_download_attachment(args: argparse.Namespace) -> int:
    client = get_client(args)
    data, written = download_expense_attachment(
        client,
        file_name=args.file_name,
        expense_master_id=args.request_id,
        out_path=args.out or args.file_name,
        is_detail_file=bool(getattr(args, "detail_file", False)),
    )
    return _print_action_result(
        args.json,
        {"ok": True, "path": str(written), "bytes": len(data)},
        f"Downloaded expense attachment to {written} ({len(data)} bytes)",
        "Download failed",
    )


# ---------------------------------------------------------------------------
# Ticket Commands
# ---------------------------------------------------------------------------

def handle_ticket_list(args: argparse.Namespace) -> int:
    client = get_client(args)
    records = list_tickets(
        client,
        page=getattr(args, "page", 1) or 1,
        page_size=getattr(args, "page_size", 20) or 20,
        status_id=getattr(args, "status", 0) or 0,
        priority_id=getattr(args, "priority", 0) or 0,
        category_id=getattr(args, "category", 0) or 0,
    )
    if args.json:
        print(format_json([r.raw_data for r in records]))
        return 0
    if not records:
        print(dim("No support tickets found."))
        return 0

    print(bold(f"\n=== HelpDesk Support Tickets ({len(records)} records) ===\n"))
    headers = ["Ticket ID", "Code", "Title", "Category", "Priority", "Status", "Created On"]
    aligns = ["right", "left", "left", "left", "center", "center", "left"]
    rows = [
        [r.ticket_id, r.ticket_code, r.title, r.category, r.priority, badge_for_status(r.status), r.created_on]
        for r in records
    ]
    print(format_table(headers, rows, aligns))
    return 0


def handle_ticket_categories(args: argparse.Namespace) -> int:
    client = get_client(args)
    data = get_ticket_dropdowns(client)
    if args.json:
        print(format_json(data))
        return 0

    cats = data.get("Category", []) or data.get("Process", [])
    priorities = data.get("Priority", [])
    statuses = data.get("Status", [])
    print(bold("\n=== Ticket Categories / Processes ==="))
    for c in cats:
        print(f"  [{c.get('pkProcessID', c.get('id', 0))}] {c.get('processName', c.get('name', ''))}")
    print(bold("\n=== Ticket Priorities ==="))
    for p in priorities:
        print(f"  [{p.get('pkPriorityID', p.get('id', 0))}] {p.get('priorityName', p.get('name', ''))}")
    print(bold("\n=== Ticket Statuses ==="))
    for s in statuses:
        print(f"  [{s.get('pkStatusID', s.get('id', 0))}] {s.get('statusName', s.get('name', ''))}")
    return 0


def handle_ticket_submit(args: argparse.Namespace) -> int:
    client = get_client(args)
    dry = bool(getattr(args, "dry_run", False))
    success, msg, tid = submit_ticket(
        client,
        title=args.title,
        description=args.description,
        category_id=getattr(args, "category_id", 0) or 0,
        activity_id=getattr(args, "activity_id", 0) or 0,
        priority_id=getattr(args, "priority_id", 1) or 1,
        attachment_path=getattr(args, "attach", None),
        dry_run=dry,
    )
    return _print_action_result(
        args.json,
        {"ok": success, "dry_run": dry, "ticket_id": tid, "message": msg},
        f"Support ticket processed. Ticket ID: {tid or '--'} ({msg})",
        f"Failed to create support ticket: {msg}",
    )


def handle_ticket_cancel(args: argparse.Namespace) -> int:
    client = get_client(args)
    dry = bool(getattr(args, "dry_run", False))
    success, msg = cancel_ticket(client, ticket_id=args.ticket_id, remarks=getattr(args, "reason", "Cancelled by user"), dry_run=dry)
    return _print_action_result(
        args.json,
        {"ok": success, "dry_run": dry, "ticket_id": args.ticket_id, "message": msg},
        f"Ticket #{args.ticket_id}: {msg}",
        f"Failed to cancel ticket: {msg}",
    )


def handle_ticket_status(args: argparse.Namespace) -> int:
    client = get_client(args)
    dry = bool(getattr(args, "dry_run", False))
    success, msg = update_ticket_status(client, args.ticket_id, args.status_id, remarks=args.remarks or "", dry_run=dry)
    return _print_action_result(
        args.json,
        {"ok": success, "dry_run": dry, "ticket_id": args.ticket_id, "status_id": args.status_id, "message": msg},
        f"Ticket #{args.ticket_id}: {msg}",
        f"Failed to update ticket status: {msg}",
    )


def handle_ticket_chat(args: argparse.Namespace) -> int:
    client = get_client(args)
    if getattr(args, "message", None):
        dry = bool(getattr(args, "dry_run", False))
        success, msg = send_ticket_chat(client, ticket_id=args.ticket_id, message=args.message, dry_run=dry)
        return _print_action_result(
            args.json,
            {"ok": success, "dry_run": dry, "ticket_id": args.ticket_id, "message": msg},
            f"Message processed for ticket #{args.ticket_id}: {msg}",
            f"Failed to send message: {msg}",
        )

    chats = get_ticket_chats(client, args.ticket_id)
    if args.json:
        print(format_json(chats))
        return 0
    if not chats:
        print(dim(f"No messages found for ticket #{args.ticket_id}."))
        return 0

    print(bold(f"\n=== Chat Thread for Ticket #{args.ticket_id} ===\n"))
    for c in chats:
        sender = bold(c.get("senderName", "User"))
        t = dim(c.get("createdOn", ""))
        msg = c.get("message", "")
        print(f"{sender} [{t}]:\n  {msg}\n")
    return 0


def handle_ticket_download_attachment(args: argparse.Namespace) -> int:
    client = get_client(args)
    data, written = download_ticket_attachment(
        client,
        file_name=args.file_name,
        ticket_id=args.ticket_id,
        out_path=args.out or args.file_name,
    )
    return _print_action_result(
        args.json,
        {"ok": True, "path": str(written), "bytes": len(data)},
        f"Downloaded ticket attachment to {written} ({len(data)} bytes)",
        "Download failed",
    )


# ---------------------------------------------------------------------------
# Approvals Commands
# ---------------------------------------------------------------------------

def handle_approvals_list(args: argparse.Namespace) -> int:
    client = get_client(args)
    source = getattr(args, "source", "dashboard")
    approvals = get_pending_approvals(client)
    if source == "grid":
        approvals["attendance"] = get_pending_attendance_approvals(client)
        approvals["expense"] = get_pending_expense_approvals(client)
        approvals["payroll"] = get_pending_payroll_approvals(client)
        approvals["performance"] = get_pending_performance_approvals(client)
        approvals["recruitment"] = get_pending_recruitment_approvals(client)

    if args.json:
        print(format_json({k: [i.raw_data for i in v] for k, v in approvals.items()}))
        return 0

    total = sum(len(v) for v in approvals.values())
    if total == 0:
        print(green("\n✓ No pending approval requests! Everything is clear."))
        return 0

    print(bold(f"\n=== Pending Approvals ({total} items awaiting action) ==="))
    for key, label in (
        ("attendance", "Attendance"),
        ("leave", "Leave"),
        ("expense", "Expense"),
        ("ticket", "Ticket"),
        ("payroll", "Payroll"),
        ("performance", "Performance"),
        ("recruitment", "Recruitment"),
    ):
        items = approvals.get(key, [])
        if items:
            print(bold(f"\n{label} Requests ({len(items)}):"))
            headers = ["ID", "Employee", "Date", "Details"]
            rows = [[i.request_id, i.employee_name, i.submission_date, i.details] for i in items]
            print(format_table(headers, rows))
    return 0


def _dispatch_approval(client: FlowHCMClient, req_type: str, req_id: int, action: str, comments: str, dry_run: bool) -> tuple[bool, str]:
    rt = req_type.lower()
    if rt == "leave":
        return process_leave_approval(client, req_id, action=action, comments=comments, dry_run=dry_run)
    if rt == "attendance":
        return process_attendance_approval(client, req_id, action=action, comments=comments, dry_run=dry_run)
    if rt == "expense":
        return process_expense_approval(client, req_id, action=action, comments=comments, dry_run=dry_run)
    if rt == "training":
        return process_training_approval(client, req_id, action=action, comments=comments, dry_run=dry_run)
    if rt == "payroll":
        return process_payroll_approval(client, req_id, action=action, comments=comments, dry_run=dry_run)
    if rt == "performance":
        return process_performance_approval(client, req_id, action=action, comments=comments, dry_run=dry_run)
    if rt == "recruitment":
        return process_recruitment_approval(client, req_id, action=action, comments=comments, dry_run=dry_run)
    return process_employee_approval(client, req_id, action=action, comments=comments, dry_run=dry_run)


def handle_approvals_decide(args: argparse.Namespace, action: str) -> int:
    client = get_client(args)
    req_id = args.request_id
    req_type = getattr(args, "type", "leave") or "leave"
    default_comment = f"{action} via FlowHCM CLI"
    comments = getattr(args, "comments", default_comment) or default_comment
    dry = bool(getattr(args, "dry_run", False))
    success, msg = _dispatch_approval(client, req_type, req_id, action, comments, dry)
    return _print_action_result(
        args.json,
        {"ok": success, "dry_run": dry, "type": req_type, "request_id": req_id, "action": action, "message": msg},
        msg,
        f"Failed to {action.lower()} request: {msg}",
    )


def handle_approvals_approve_all(args: argparse.Namespace) -> int:
    client = get_client(args)
    req_type = args.type.lower()
    dry = bool(getattr(args, "dry_run", False))
    approvals = get_pending_approvals(client)
    items = approvals.get(req_type, [])
    if not items and req_type == "attendance":
        items = get_pending_attendance_approvals(client)
    elif not items and req_type == "expense":
        items = get_pending_expense_approvals(client)
    elif not items and req_type == "payroll":
        items = get_pending_payroll_approvals(client)
    elif not items and req_type == "performance":
        items = get_pending_performance_approvals(client)
    elif not items and req_type == "recruitment":
        items = get_pending_recruitment_approvals(client)

    if not items:
        if args.json:
            print(format_json({"ok": True, "type": req_type, "processed": 0, "results": []}))
            return 0
        print(green(f"✓ No pending {req_type} approvals found."))
        return 0

    if not args.json and not args.yes and not dry:
        ans = input(bold(f"\nApprove all {len(items)} pending {req_type} request(s)? [y/N] ")).strip().lower()
        if ans not in {"y", "yes"}:
            print(dim("Aborted by user."))
            return 0
    elif args.json and not args.yes and not dry:
        print(format_error_json("Non-interactive --json batch approve requires -y/--yes or --dry-run.", "confirmation_required"), file=sys.stderr)
        return 1

    comments = args.comments or "Batch approved via FlowHCM CLI"
    results = []
    ok_cnt = 0
    fail_cnt = 0
    for item in items:
        ok, msg = _dispatch_approval(client, req_type, item.request_id, "Approved", comments, dry)
        results.append({"request_id": item.request_id, "employee": item.employee_name, "ok": ok, "message": msg})
        if ok:
            ok_cnt += 1
        else:
            fail_cnt += 1
        if not args.json:
            mark = green("✓") if ok else red("✗")
            print(f"[{item.request_id}] {mark} {item.employee_name}: {msg}")

    if args.json:
        print(format_json({"ok": fail_cnt == 0, "dry_run": dry, "type": req_type, "succeeded": ok_cnt, "failed": fail_cnt, "results": results}))
    return 0 if fail_cnt == 0 else 1


# ---------------------------------------------------------------------------
# Payroll Commands
# ---------------------------------------------------------------------------

def handle_payroll_list(args: argparse.Namespace) -> int:
    client = get_client(args)
    records = get_payslip_records(client)
    if args.json:
        print(format_json([r.raw_data for r in records]))
        return 0
    if not records:
        print(dim("No payslip records found."))
        return 0

    print(bold(f"\n=== Monthly Payslips ({client.auth.employee_name}) ===\n"))
    headers = ["Period", "Month", "Year", "Status", "Protected"]
    aligns = ["left", "left", "center", "center", "center"]
    rows = []
    for r in records:
        st = yellow("⏳ Processing") if r.expected else green("✓ Available")
        prot = "🔒 Yes" if r.password_protected else "No"
        rows.append([f"{r.month} {r.year}", r.month, r.year, st, prot])
    print(format_table(headers, rows, aligns))
    return 0


def handle_payroll_link(args: argparse.Namespace) -> int:
    client = get_client(args)
    month = args.month
    year = args.year or datetime.now().year
    password = args.password or ""
    url = build_payslip_viewer_url(client, month, year, password)
    if not url:
        if args.json:
            print(format_error_json(f"No payslip found for {month} {year}.", "not_found"), file=sys.stderr)
            return 1
        print(red(f"Error: No payslip found for {month} {year}.", stream=sys.stderr), file=sys.stderr)
        return 1
    if args.json:
        print(format_json({"month": month, "year": year, "url": url}))
        return 0
    print(bold(f"\n=== Payslip Viewer URL: {month} {year} ==="))
    print(cyan(url))
    return 0


def handle_payroll_download(args: argparse.Namespace) -> int:
    client = get_client(args)
    year = args.year or datetime.now().year
    written, size = download_payslip_pdf(
        client,
        month=args.month,
        year=year,
        out_path=getattr(args, "out", None),
        password=getattr(args, "password", "") or "",
        pdf_password=getattr(args, "pdf_password", "") or "",
    )
    return _print_action_result(
        args.json,
        {"ok": True, "month": args.month, "year": year, "path": str(written), "bytes": size},
        f"Downloaded payslip PDF to {written} ({size} bytes)",
        "Download failed",
    )


def handle_payroll_tax_cert(args: argparse.Namespace) -> int:
    client = get_client(args)
    written, size = download_tax_certificate(
        client,
        fiscal_year_id=getattr(args, "fiscal_year_id", 0) or 0,
        fiscal_year=getattr(args, "fiscal_year", "") or "",
        out_path=getattr(args, "out", None),
    )
    return _print_action_result(
        args.json,
        {"ok": True, "path": str(written), "bytes": size},
        f"Downloaded tax certificate PDF to {written} ({size} bytes)",
        "Download failed",
    )


def handle_payroll_analytics(args: argparse.Namespace, mode: str) -> int:
    client = get_client(args)
    if mode == "summary":
        data = get_monthly_salary_summary(client)
    elif mode == "breakdown":
        data = get_salary_breakdown(client, month=getattr(args, "month", 0) or 0, year=getattr(args, "year", 0) or 0)
    elif mode == "yearly":
        data = get_yearly_salary(client)
    elif mode == "history":
        data = get_salary_history(client, page_size=getattr(args, "page_size", 20) or 20)
    else:
        data = get_payroll_trend(client)
    print(format_json(data))
    return 0


# ---------------------------------------------------------------------------
# Performance, Training, Workplace, Profile, Reports Commands
# ---------------------------------------------------------------------------

def handle_performance_list(args: argparse.Namespace) -> int:
    client = get_client(args)
    items = list_performance_evaluations(client, page_size=args.page_size or 20)
    if args.json:
        print(format_json([i.raw_data for i in items]))
        return 0
    if not items:
        print(dim("No performance evaluations found."))
        return 0
    headers = ["Review ID", "Title", "Employee", "Score", "Deadline", "Status"]
    rows = [[i.review_id, i.title, i.employee_name, i.final_score, i.deadline, badge_for_status(i.status)] for i in items]
    print(format_table(headers, rows))
    return 0


def handle_performance_kpis(args: argparse.Namespace) -> int:
    client = get_client(args)
    items = get_employee_kpis(client)
    print(format_json(items))
    return 0


def handle_performance_pending(args: argparse.Namespace) -> int:
    client = get_client(args)
    items = get_pending_evaluations(client)
    print(format_json(items))
    return 0


def handle_performance_route(args: argparse.Namespace) -> int:
    client = get_client(args)
    steps = get_performance_approval_route(client, args.request_id)
    return _print_approval_route(f"Performance Evaluation #{args.request_id}", steps, args.json)


def handle_performance_deadline(args: argparse.Namespace) -> int:
    client = get_client(args)
    res = validate_performance_deadline(client, args.approval_route_id, args.review_id)
    print(format_json(res))
    return 0


def handle_training_list(args: argparse.Namespace) -> int:
    client = get_client(args)
    items = list_training_requests(client, page_size=args.page_size or 20)
    if args.json:
        print(format_json([i.raw_data for i in items]))
        return 0
    if not items:
        print(dim("No training requests found."))
        return 0
    headers = ["ID", "Title", "Category", "Preferred Date", "Status"]
    rows = [[i.request_id, i.title, i.category, i.preferred_date, badge_for_status(i.status)] for i in items]
    print(format_table(headers, rows))
    return 0


def handle_training_upcoming(args: argparse.Namespace) -> int:
    client = get_client(args)
    data = get_training_dashboard(client)
    print(format_json(data))
    return 0


def handle_training_categories(args: argparse.Namespace) -> int:
    client = get_client(args)
    data = get_training_dropdowns(client)
    print(format_json(data))
    return 0


def handle_training_submit(args: argparse.Namespace) -> int:
    client = get_client(args)
    dry = bool(getattr(args, "dry_run", False))
    ok, msg, rid = submit_training_request(
        client,
        template_id=args.template_id,
        description=args.description,
        preferred_date=args.date,
        preferred_time=args.time or "10:00 AM",
        dry_run=dry,
    )
    return _print_action_result(
        args.json,
        {"ok": ok, "dry_run": dry, "request_id": rid, "message": msg},
        f"Training request processed (ID: {rid or '--'}): {msg}",
        f"Failed to submit training request: {msg}",
    )


def handle_training_cancel(args: argparse.Namespace) -> int:
    client = get_client(args)
    dry = bool(getattr(args, "dry_run", False))
    ok, msg = cancel_training_request(client, args.request_id, comments=args.reason or "Cancelled by user", dry_run=dry)
    return _print_action_result(
        args.json,
        {"ok": ok, "dry_run": dry, "request_id": args.request_id, "message": msg},
        msg,
        msg,
    )


def handle_training_route(args: argparse.Namespace) -> int:
    client = get_client(args)
    steps = get_training_approval_route(client, args.request_id)
    return _print_approval_route(f"Training Request #{args.request_id}", steps, args.json)


def handle_training_download(args: argparse.Namespace) -> int:
    client = get_client(args)
    data, written = download_training_document(client, args.file_name, args.template_id, out_path=args.out)
    return _print_action_result(
        args.json,
        {"ok": True, "path": str(written), "bytes": len(data)},
        f"Downloaded training document to {written} ({len(data)} bytes)",
        "Download failed",
    )


def handle_workplace_polls(args: argparse.Namespace) -> int:
    client = get_client(args)
    polls = get_polls(client, include_closed=bool(getattr(args, "all", False)))
    if args.json:
        print(format_json([p.raw_data for p in polls]))
        return 0
    if not polls:
        print(dim("No polls available."))
        return 0
    headers = ["Poll ID", "Title", "Status", "Total Votes"]
    rows = [[p.poll_id, p.title, badge_for_status(p.status), p.total_votes] for p in polls]
    print(format_table(headers, rows))
    return 0


def handle_workplace_poll_show(args: argparse.Namespace) -> int:
    client = get_client(args)
    data = get_poll_options(client, args.poll_id)
    print(format_json(data))
    return 0


def handle_workplace_vote(args: argparse.Namespace) -> int:
    client = get_client(args)
    dry = bool(getattr(args, "dry_run", False))
    ok, msg = vote_poll(client, args.option_id, dry_run=dry)
    return _print_action_result(args.json, {"ok": ok, "dry_run": dry, "option_id": args.option_id, "message": msg}, msg, msg)


def handle_workplace_undo_vote(args: argparse.Namespace) -> int:
    client = get_client(args)
    dry = bool(getattr(args, "dry_run", False))
    ok, msg = undo_vote(client, args.poll_id, dry_run=dry)
    return _print_action_result(args.json, {"ok": ok, "dry_run": dry, "poll_id": args.poll_id, "message": msg}, msg, msg)


def handle_workplace_desk_list(args: argparse.Namespace) -> int:
    client = get_client(args)
    items = list_desk_requests(client, page_size=args.page_size or 20)
    if args.json:
        print(format_json([i.raw_data for i in items]))
        return 0
    if not items:
        print(dim("No desk bookings found."))
        return 0
    headers = ["ID", "Office", "Floor", "Seat", "From", "To", "Status"]
    rows = [[i.request_id, i.office_name, i.floor_name, i.seat_name, i.from_date, i.to_date, badge_for_status(i.status)] for i in items]
    print(format_table(headers, rows))
    return 0


def handle_workplace_desk_options(args: argparse.Namespace) -> int:
    client = get_client(args)
    print(format_json(get_desk_dropdowns(client)))
    return 0


def handle_workplace_desk_seats(args: argparse.Namespace) -> int:
    client = get_client(args)
    data = get_room_seats(client, args.office_id, args.floor_id, args.room_id, args.from_date, args.to_date)
    print(format_json(data))
    return 0


def handle_workplace_desk_book(args: argparse.Namespace) -> int:
    client = get_client(args)
    dry = bool(getattr(args, "dry_run", False))
    ok, msg = submit_desk_request(
        client,
        office_id=args.office_id,
        floor_id=args.floor_id,
        room_id=args.room_id,
        seat_id=args.seat_id,
        start_date=args.from_date,
        end_date=args.to_date,
        remarks=args.remarks or "Booked via FlowHCM CLI",
        dry_run=dry,
    )
    return _print_action_result(args.json, {"ok": ok, "dry_run": dry, "message": msg}, msg, msg)


def handle_workplace_desk_cancel(args: argparse.Namespace) -> int:
    client = get_client(args)
    dry = bool(getattr(args, "dry_run", False))
    ok, msg = cancel_desk_request(client, args.request_id, comments=args.reason or "Cancelled by user", dry_run=dry)
    return _print_action_result(args.json, {"ok": ok, "dry_run": dry, "request_id": args.request_id, "message": msg}, msg, msg)


def handle_workplace_orgchart(args: argparse.Namespace) -> int:
    client = get_client(args)
    nodes = get_org_chart(client, department_id=args.department_id, station_id=args.station_id)
    print(format_json(nodes))
    return 0


def handle_profile_assets(args: argparse.Namespace) -> int:
    client = get_client(args)
    items = get_employee_assets(client)
    if args.json:
        print(format_json([i.raw_data for i in items]))
        return 0
    if not items:
        print(dim("No assigned company assets found."))
        return 0
    headers = ["ID", "Asset Name", "Category", "Serial / Code", "Assigned Date", "Status"]
    rows = [[i.asset_id, i.asset_name, i.category, i.serial_no, i.assigned_date, badge_for_status(i.status)] for i in items]
    print(format_table(headers, rows))
    return 0


def handle_profile_dependents(args: argparse.Namespace) -> int:
    client = get_client(args)
    items = get_employee_dependents(client)
    if args.json:
        print(format_json([i.raw_data for i in items]))
        return 0
    if not items:
        print(dim("No dependents found."))
        return 0
    headers = ["ID", "Name", "Relationship", "Birth Date", "CNIC"]
    rows = [[i.dependent_id, i.name, i.relationship, i.birth_date, i.cnic] for i in items]
    print(format_table(headers, rows))
    return 0


def handle_profile_docs(args: argparse.Namespace) -> int:
    client = get_client(args)
    items = get_employee_documents(client)
    if args.json:
        print(format_json([i.raw_data for i in items]))
        return 0
    if not items:
        print(dim("No employee documents found."))
        return 0
    headers = ["ID", "Title", "File Name", "Type", "Created On"]
    rows = [[i.document_id, i.title, i.file_name, i.document_type, i.created_on] for i in items]
    print(format_table(headers, rows))
    return 0


def handle_profile_doc_download(args: argparse.Namespace) -> int:
    client = get_client(args)
    data, written = download_employee_document(client, args.file_name, out_path=args.out)
    return _print_action_result(
        args.json,
        {"ok": True, "path": str(written), "bytes": len(data)},
        f"Downloaded document to {written} ({len(data)} bytes)",
        "Download failed",
    )


def handle_profile_schedule(args: argparse.Namespace) -> int:
    client = get_client(args)
    rows = get_employee_schedule(client, month=getattr(args, "month", None), year=getattr(args, "year", None))
    print(format_json(rows))
    return 0


def handle_profile_password(args: argparse.Namespace) -> int:
    client = get_client(args)
    dry = bool(getattr(args, "dry_run", False))
    email = args.email or get_user_profile(client).get("email", "")
    if not email:
        print(red("Error: Provide --email to update password.", stream=sys.stderr), file=sys.stderr)
        return 1
    cur_pw = args.current_password or ("" if dry else getpass.getpass(bold("Current password: ")))
    new_pw = args.new_password or ("" if dry else getpass.getpass(bold("New password: ")))
    ok, msg = change_password(client, cur_pw, new_pw, email=email, dry_run=dry)
    return _print_action_result(args.json, {"ok": ok, "dry_run": dry, "message": msg}, msg, msg)


def handle_report_catalog(args: argparse.Namespace) -> int:
    if args.json:
        print(format_json(REPORT_CATALOG))
        return 0
    print(bold("\n=== Available FlowHCM Reports ===\n"))
    headers = ["Name", "Tabular Query", "PDF / XLSX", "Description"]
    rows = []
    for name, spec in sorted(REPORT_CATALOG.items()):
        fmts = "/".join(x for x in ("pdf" if spec.get("download_pdf") else "", "xlsx" if spec.get("download_xlsx") else "") if x)
        rows.append([cyan(name), "Yes" if spec.get("endpoint") else "No", fmts or "--", spec["description"]])
    print(format_table(headers, rows))
    return 0


def handle_report_run(args: argparse.Namespace) -> int:
    client = get_client(args)
    rows, raw = run_report(client, args.name, from_date=args.from_date, to_date=args.to_date)
    if args.json:
        print(format_json(raw))
        return 0
    if not rows:
        print(format_json(raw))
        return 0
    keys = list(rows[0].keys())[:8]
    table_rows = [[r.get(k, "--") for k in keys] for r in rows]
    print(format_table(keys, table_rows))
    return 0


def handle_report_download(args: argparse.Namespace) -> int:
    client = get_client(args)
    written, size = download_report(
        client,
        args.name,
        fmt=args.format,
        from_date=args.from_date,
        to_date=args.to_date,
        out_path=args.out,
    )
    return _print_action_result(
        args.json,
        {"ok": True, "report": args.name, "format": args.format, "path": str(written), "bytes": size},
        f"Downloaded {args.name} ({args.format}) to {written} ({size} bytes)",
        "Download failed",
    )


# ---------------------------------------------------------------------------
# Team, Company, Dashboard, User, MCP, Completion Commands
# ---------------------------------------------------------------------------

def handle_team_list(args: argparse.Namespace) -> int:
    client = get_client(args)
    members = get_team_members(client)
    if args.json:
        print(format_json([m.raw_data for m in members]))
        return 0
    if not members:
        print(dim("No teammates found."))
        return 0
    print(bold(f"\n=== Active Team Members ({len(members)} teammates) ===\n"))
    headers = ["Team Member", "Employee ID"]
    aligns = ["left", "center"]
    rows = [[bold(m.name), str(m.employee_id) if m.employee_id else "--"] for m in members]
    print(format_table(headers, rows, aligns))
    return 0


def handle_managers_list(args: argparse.Namespace) -> int:
    client = get_client(args)
    managers = get_managers(client)
    if args.json:
        print(format_json([m.raw_data for m in managers]))
        return 0
    if not managers:
        print(dim("No managers found in reporting hierarchy."))
        return 0
    print(bold("\n=== Reporting Managers ===\n"))
    for m in managers:
        print(f"  {green('👤')} {bold(m.name)}")
    return 0


def handle_company_news(args: argparse.Namespace) -> int:
    client = get_client(args)
    news = get_company_news(client)
    if args.json:
        print(format_json(news))
        return 0
    if not news:
        print(dim("No company news or announcements found."))
        return 0
    print(bold("\n=== Company Announcements & News ===\n"))
    for item in news:
        title = item.get("title") or item.get("newsTitle") or "News"
        body = item.get("description") or item.get("newsDescription") or ""
        print(f"• {bold(title)}")
        if body:
            print(f"  {body}\n")
    return 0


def handle_company_policies(args: argparse.Namespace) -> int:
    client = get_client(args)
    policies = get_hr_policies(client)
    if args.json:
        print(format_json(policies))
        return 0
    if not policies:
        print(dim("No HR policies found."))
        return 0
    print(bold("\n=== Company HR Policies ===\n"))
    for pol in policies:
        title = pol.get("title") or pol.get("policyTitle") or pol.get("name") or "HR Policy"
        path = pol.get("filePath") or pol.get("documentPath") or ""
        print(f"• {bold(title)}")
        if path:
            print(f"  Document: {dim(path)}")
    return 0


def handle_company_download_attachment(args: argparse.Namespace) -> int:
    client = get_client(args)
    data, written = download_dashboard_attachment(
        client,
        file_name=args.file_name,
        announcement_id=args.announcement_id,
        title=args.title or "",
        created_on=args.created_on or "",
        out_path=args.out,
    )
    return _print_action_result(
        args.json,
        {"ok": True, "path": str(written), "bytes": len(data)},
        f"Downloaded attachment to {written} ({len(data)} bytes)",
        "Download failed",
    )


def handle_user_me(args: argparse.Namespace) -> int:
    client = get_client(args)
    profile = get_user_profile(client)
    if args.json:
        print(format_json(profile))
        return 0
    print(bold("\n=== Current FlowHCM User Profile ==="))
    print(f"Employee Name:    {green(profile.get('employee_name', ''))}")
    print(f"Employee ID:      {cyan(str(profile.get('employee_id', '')))}")
    print(f"Employee Code:    {cyan(str(profile.get('employee_code', '--') or '--'))}")
    print(f"Designation:      {profile.get('designation', '--')}")
    print(f"Department:       {profile.get('department', '--')}")
    print(f"Station:          {profile.get('station', '--')}")
    print(f"Employee Status:  {profile.get('employee_status', '--')}")
    print(f"Reporting To:     {bold(profile.get('manager_name', '--'))}")
    print(f"Joining Date:     {profile.get('joining_date', '--')}")
    print(f"Email:            {profile.get('email', '--')}")
    print(f"Mobile:           {profile.get('mobile', '--')}")
    print(f"CNIC:             {profile.get('cnic', '--')}")
    print(f"Current User:     {dim(str(profile.get('current_user', '')))}")
    print(f"Client ID:        {dim(str(profile.get('client_id', '')))}")
    return 0


def handle_dashboard(args: argparse.Namespace) -> int:
    client = get_client(args)
    dash = get_full_dashboard(client)
    if args.json:
        print(format_json(dash))
        return 0

    profile = get_user_profile(client)
    print(bold("\n=== FlowHCM ESS Portal Dashboard ==="))
    print(f"Employee:     {green(profile.get('employee_name', '--'))} ({cyan(str(profile.get('employee_id', '')))})")
    print(f"Designation:  {profile.get('designation', '--')}")
    print(f"Department:   {profile.get('department', '--')} | Station: {profile.get('station', '--')}")
    print(f"Manager:      {bold(profile.get('manager_name', '--'))}")
    print(f"Joining Date: {profile.get('joining_date', '--')}")
    print(f"Email:        {profile.get('email', '--')} | Mobile: {profile.get('mobile', '--')}")

    favs = dash.get("favouriteDashboard", [])
    if favs:
        print(bold("\nQuick Reports & Links:"))
        for f in favs:
            print(f"  • {f.get('description', '')} ({cyan(f.get('name', ''))})")
    return 0


def handle_company_celebrations(args: argparse.Namespace) -> int:
    client = get_client(args)
    items = get_celebrations(client)
    if args.json:
        print(format_json([i.raw_data for i in items]))
        return 0
    if not items:
        print(dim("No upcoming birthdays or work anniversaries found for this period."))
        return 0
    print(bold(f"\n=== Company Celebrations ({len(items)} upcoming) ===\n"))
    headers = ["Employee Name", "Event", "Date", "Department / Details"]
    aligns = ["left", "left", "left", "left"]
    rows = [[i.employee_name, i.event_type, i.event_date, i.details] for i in items]
    print(format_table(headers, rows, aligns))
    return 0


def handle_mcp(args: argparse.Namespace) -> int:
    srv = FlowHCMMCPServer(
        explicit_env=getattr(args, "env_file", None),
        profile=getattr(args, "profile", None),
    )
    return srv.serve_stdio()


def handle_completion(args: argparse.Namespace) -> int:
    parser = build_cli_parser()
    print(generate_completion(parser, args.shell), end="")
    return 0


# ---------------------------------------------------------------------------
# CLI Argument Parser Construction
# ---------------------------------------------------------------------------

def _add_global_options(parser: argparse.ArgumentParser, suppress_defaults: bool = False) -> None:
    d_none = argparse.SUPPRESS if suppress_defaults else None
    d_false = argparse.SUPPRESS if suppress_defaults else False
    parser.add_argument("--env-file", default=d_none, help="Path to custom .env file")
    parser.add_argument("--profile", default=d_none, help="Named profile under ~/.config/flowhcm/profiles/")
    parser.add_argument("--base-url", default=d_none, help="Override FLOWHCM_BASE_URL (e.g. https://apiXX.flowhcm.com/api)")
    parser.add_argument("--origin", default=d_none, help="Override FLOWHCM_ORIGIN (e.g. https://yourcompany.flowhcm.com)")
    parser.add_argument("--token", default=d_none, help="Override FLOWHCM_TOKEN")
    parser.add_argument("--current-user", default=d_none, help="Override FLOWHCM_CURRENT_USER")
    parser.add_argument("--client-id", default=d_none, help="Override FLOWHCM_CLIENT_ID")
    parser.add_argument("--employee-id", type=int, default=d_none, help="Override FLOWHCM_EMPLOYEE_ID")
    parser.add_argument("--employee-name", default=d_none, help="Override FLOWHCM_EMPLOYEE_NAME")
    parser.add_argument("--json", action="store_true", default=d_false, help="Output pure JSON instead of tables")
    parser.add_argument("--verbose", action="store_true", default=d_false, help="Log API requests to stderr")


def build_cli_parser() -> argparse.ArgumentParser:
    global_parent = argparse.ArgumentParser(add_help=False)
    _add_global_options(global_parent, suppress_defaults=True)

    p = argparse.ArgumentParser(
        prog="flowhcm",
        description="FlowHCM CLI: Terminal-First, Agent-Ready Employee & Manager Cockpit.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("-V", "--version", action="version", version=f"flowhcm {__version__}")
    _add_global_options(p, suppress_defaults=False)

    sub = p.add_subparsers(dest="command")

    def add_group(name: str, help_text: str) -> tuple[argparse.ArgumentParser, Any]:
        grp = sub.add_parser(name, parents=[global_parent], help=help_text)
        return grp, grp.add_subparsers(dest=f"{name}_action")

    def add_leaf(subparsers_obj: Any, name: str, help_text: str) -> argparse.ArgumentParser:
        return subparsers_obj.add_parser(name, parents=[global_parent], help=help_text)

    # 0. INIT & COCKPIT (today, inbox)
    p_init = sub.add_parser("init", parents=[global_parent], help="Interactive setup wizard to configure any FlowHCM server")
    p_init.set_defaults(func=handle_auth_setup)

    p_today = sub.add_parser("today", parents=[global_parent], help="Consolidated daily cockpit (attendance, leave, inbox, alerts)")
    p_today.add_argument("--year", type=int, help="Year (default: current)")
    p_today.add_argument("--month", type=int, help="Month 1-12 (default: current)")
    p_today.add_argument("--oneline", action="store_true", help="Compact single-line output for shell prompts / tmux")
    p_today.set_defaults(func=handle_today)

    p_inbox = sub.add_parser("inbox", parents=[global_parent], help="Unified actionable queue across approvals and unread alerts")
    p_inbox.add_argument("--all", action="store_true", help="Include read notifications as well")
    p_inbox.set_defaults(func=handle_inbox)

    # 1. AUTH
    _, sub_auth = add_group("auth", "Authentication, OTP, and multi-profile management")
    add_leaf(sub_auth, "setup", "Interactive setup wizard").set_defaults(func=handle_auth_setup)
    add_leaf(sub_auth, "status", "Check token validity and expiration").set_defaults(func=handle_auth_status)

    p_a_login = add_leaf(sub_auth, "login", "Directly authenticate with email & password")
    p_a_login.add_argument("--email", help="FlowHCM account email")
    p_a_login.add_argument("--password", help="FlowHCM account password (omit for hidden prompt)")
    p_a_login.set_defaults(func=handle_auth_login)

    p_a_otp = add_leaf(sub_auth, "verify-otp", "Verify login OTP code")
    p_a_otp.add_argument("otp", help="OTP code")
    p_a_otp.set_defaults(func=handle_auth_verify_otp)

    p_a_rotp = add_leaf(sub_auth, "resend-otp", "Resend login OTP code")
    p_a_rotp.add_argument("--email", required=True, help="Account email")
    p_a_rotp.set_defaults(func=handle_auth_resend_otp)

    p_a_tok = add_leaf(sub_auth, "set-token", "Save a new token to .env")
    p_a_tok.add_argument("new_token", help="The raw token string")
    p_a_tok.set_defaults(func=handle_auth_set_token)

    p_a_curl = add_leaf(sub_auth, "set-curl", "Extract credentials from a pasted cURL command")
    p_a_curl.add_argument("curl_text", nargs="?", help="cURL command string (or omit to paste interactively)")
    p_a_curl.set_defaults(func=handle_auth_set_curl)

    add_leaf(sub_auth, "profiles", "List saved multi-workspace profiles").set_defaults(func=handle_auth_profiles)
    p_a_use = add_leaf(sub_auth, "use-profile", "Set active named profile (or 'default' to clear)")
    p_a_use.add_argument("name", help="Profile name or 'default'")
    p_a_use.set_defaults(func=handle_auth_use_profile)

    # 2. NOTIFY
    _, sub_not = add_group("notify", "Notifications and alerts center")
    p_n_list = add_leaf(sub_not, "list", "List notifications")
    p_n_list.add_argument("--all", action="store_true", help="Fetch full notification history")
    p_n_list.set_defaults(func=handle_notify_list)

    p_n_read = add_leaf(sub_not, "read", "Mark notifications as read")
    p_n_read.add_argument("ids", nargs="*", type=int, help="Notification IDs")
    p_n_read.add_argument("--all", action="store_true", help="Mark all unread notifications as read")
    p_n_read.add_argument("--dry-run", action="store_true", help="Preview without modifying")
    p_n_read.set_defaults(func=handle_notify_read)

    p_n_ack = add_leaf(sub_not, "ack", "Mark alerts as notified")
    p_n_ack.add_argument("--dry-run", action="store_true", help="Preview without modifying")
    p_n_ack.set_defaults(func=handle_notify_ack)

    # 3. ATTENDANCE
    _, sub_att = add_group("attendance", "Attendance requests, flags, punches, and calendar")
    p_at_stat = add_leaf(sub_att, "status", "Show calendar flags and attendance summary for a month")
    p_at_stat.add_argument("--year", type=int, help="Year (default: current)")
    p_at_stat.add_argument("--month", type=int, help="Month 1-12 (default: current)")
    p_at_stat.set_defaults(func=handle_attendance_status)

    p_at_miss = add_leaf(sub_att, "missing", "List absent days without an active attendance request")
    p_at_miss.add_argument("--year", type=int, help="Year (default: current)")
    p_at_miss.add_argument("--month", type=int, help="Month 1-12 (default: current)")
    p_at_miss.set_defaults(func=handle_attendance_missing)

    p_at_list = add_leaf(sub_att, "list", "List submitted attendance requests")
    p_at_list.add_argument("--page-size", type=int, default=30, help="Number of records to show")
    p_at_list.add_argument("--from", dest="from_date", help="From date (YYYY-MM-DD)")
    p_at_list.add_argument("--to", dest="to_date", help="To date (YYYY-MM-DD)")
    p_at_list.set_defaults(func=handle_attendance_list)

    p_at_sub = add_leaf(sub_att, "submit", "Submit attendance request for specific days or ranges")
    p_at_sub.add_argument("--year", type=int, help="Year e.g. 2026")
    p_at_sub.add_argument("--month", type=int, help="Month 1-12")
    p_at_sub.add_argument("--months", help="Comma-separated months or range e.g. 8,9,10")
    p_at_sub.add_argument("--days", help="Specific day(s) e.g. 1-5,10,15")
    p_at_sub.add_argument("--from", dest="from_date", help="Start date (YYYY-MM-DD)")
    p_at_sub.add_argument("--to", dest="to_date", help="End date (YYYY-MM-DD)")
    p_at_sub.add_argument("--weekdays", default="mon-sun", help="Filter weekdays e.g. mon-fri (default: all)")
    p_at_sub.add_argument("--exclude", help="Exclude dates comma-separated")
    p_at_sub.add_argument("--sign-in", default=None, help="Sign-in time HH:MM:SS")
    p_at_sub.add_argument("--sign-out", default=None, help="Sign-out time HH:MM:SS")
    p_at_sub.add_argument("--overnight", action=BooleanOptionalAction, default=None, help="Overnight shift")
    p_at_sub.add_argument("--reason", default="", help="Reason text")
    p_at_sub.add_argument("--reason-type-id", default="4", help="Reason type ID (3=Other, 4=Forgot attendance)")
    p_at_sub.add_argument("--delay", type=float, default=3.0, help="Seconds between API requests (default: 3)")
    p_at_sub.add_argument("--dry-run", action="store_true", help="Print payloads without submitting")
    p_at_sub.add_argument("--yes", "-y", action="store_true", help="Skip confirmation prompt")
    p_at_sub.set_defaults(func=handle_attendance_submit)

    p_at_auto = add_leaf(sub_att, "auto-fill", "Auto-fill all missing/absent days for a month")
    p_at_auto.add_argument("--year", type=int, help="Year (default: current)")
    p_at_auto.add_argument("--month", type=int, help="Month 1-12 (default: current)")
    p_at_auto.add_argument("--sign-in", default=None, help="Sign-in time HH:MM:SS")
    p_at_auto.add_argument("--sign-out", default=None, help="Sign-out time HH:MM:SS")
    p_at_auto.add_argument("--overnight", action=BooleanOptionalAction, default=None, help="Overnight shift")
    p_at_auto.add_argument("--reason", default="", help="Reason text")
    p_at_auto.add_argument("--reason-type-id", default="4", help="Reason type ID")
    p_at_auto.add_argument("--delay", type=float, default=3.0, help="Seconds between API requests")
    p_at_auto.add_argument("--dry-run", action="store_true", help="Preview without submitting")
    p_at_auto.add_argument("--yes", "-y", action="store_true", help="Skip confirmation prompt")
    p_at_auto.set_defaults(func=handle_attendance_auto_fill)

    p_at_can = add_leaf(sub_att, "cancel", "Cancel an attendance request")
    p_at_can.add_argument("request_id", type=int, help="Attendance request ID to cancel")
    p_at_can.add_argument("--reason", default="Cancelled by user", help="Cancellation comment")
    p_at_can.add_argument("--dry-run", action="store_true", help="Preview without submitting")
    p_at_can.set_defaults(func=handle_attendance_cancel)

    p_at_rt = add_leaf(sub_att, "route", "View approval route hierarchy for an attendance request")
    p_at_rt.add_argument("request_id", type=int, help="Attendance request ID")
    p_at_rt.set_defaults(func=handle_attendance_route)

    p_at_pch = add_leaf(sub_att, "punch", "Punch web attendance (Clock-In / Clock-Out)")
    p_at_pch.add_argument("--type", choices=["in", "out"], default="in", help="Punch type: in or out")
    p_at_pch.add_argument("--remarks", default="", help="Punch remarks")
    p_at_pch.add_argument("--work-from", default="Office", help="Work location e.g. Office, Home")
    p_at_pch.add_argument("--latitude", type=float, default=0.0, help="GPS latitude")
    p_at_pch.add_argument("--longitude", type=float, default=0.0, help="GPS longitude")
    p_at_pch.add_argument("--dry-run", action="store_true", help="Preview without submitting")
    p_at_pch.set_defaults(func=handle_attendance_punch)

    p_at_rem = add_leaf(sub_att, "remote", "Submit Remote Work / WFH attendance")
    p_at_rem.add_argument("--date", help="Date (YYYY-MM-DD, default: today)")
    p_at_rem.add_argument("--remarks", default="Work from home", help="Remote work remarks")
    p_at_rem.add_argument("--latitude", type=float, default=0.0, help="GPS latitude")
    p_at_rem.add_argument("--longitude", type=float, default=0.0, help="GPS longitude")
    p_at_rem.add_argument("--dry-run", action="store_true", help="Preview without submitting")
    p_at_rem.set_defaults(func=handle_attendance_remote)

    p_at_diff = add_leaf(sub_att, "diff", "Compare original vs requested times for an attendance request")
    p_at_diff.add_argument("request_id", type=int, help="Attendance request ID")
    p_at_diff.set_defaults(func=handle_attendance_diff)

    add_leaf(sub_att, "validate", "Check manual attendance eligibility").set_defaults(func=handle_attendance_validate)

    p_at_det = add_leaf(sub_att, "detail", "Inspect shift and punch logs for a specific date")
    p_at_det.add_argument("--date", help="Date (YYYY-MM-DD, default: today)")
    p_at_det.set_defaults(func=handle_attendance_detail)

    add_leaf(sub_att, "summary", "Fetch high-level ESS attendance summary counters").set_defaults(func=handle_attendance_summary)

    # 4. LEAVE
    _, sub_lv = add_group("leave", "Leave balances, sandwich checks, requests, and approval routes")
    add_leaf(sub_lv, "balance", "Show remaining leave balances").set_defaults(func=handle_leave_balance)

    p_lv_chk = add_leaf(sub_lv, "check", "Preview effective leave days and sandwich-rule count before submitting")
    p_lv_chk.add_argument("--type", required=True, help="Leave type e.g. sick, annual")
    p_lv_chk.add_argument("--from", dest="from_date", required=True, help="Start date (YYYY-MM-DD)")
    p_lv_chk.add_argument("--to", dest="to_date", help="End date (defaults to --from)")
    p_lv_chk.add_argument("--duration-id", type=int, default=702, help="Leave duration ID (default: 702 Full Day)")
    p_lv_chk.set_defaults(func=handle_leave_check)

    p_lv_dur = add_leaf(sub_lv, "durations", "List valid duration options (Full/Half/Short) for a leave type")
    p_lv_dur.add_argument("--type", required=True, help="Leave type e.g. sick, annual")
    p_lv_dur.set_defaults(func=handle_leave_durations)

    p_lv_list = add_leaf(sub_lv, "list", "List submitted leave requests")
    p_lv_list.add_argument("--page-size", type=int, default=20, help="Number of records to show")
    p_lv_list.set_defaults(func=handle_leave_list)

    p_lv_sub = add_leaf(sub_lv, "submit", "Submit a leave request (Sick, Annual, Unpaid, etc.)")
    p_lv_sub.add_argument("--type", required=True, help="Leave type e.g. sick, annual, unpaid")
    p_lv_sub.add_argument("--from", dest="from_date", required=True, help="Start date (YYYY-MM-DD or DD/Mon/YYYY)")
    p_lv_sub.add_argument("--to", dest="to_date", help="End date (defaults to --from for single day)")
    p_lv_sub.add_argument("--reason", help="Reason text (defaults to leave type name)")
    p_lv_sub.add_argument("--duration-id", type=int, default=702, help="Duration ID (default: 702 Full Day)")
    p_lv_sub.add_argument("--attach", help="Path to medical note or supporting attachment")
    p_lv_sub.add_argument("--dry-run", action="store_true", help="Preview without submitting")
    p_lv_sub.add_argument("--yes", "-y", action="store_true", help="Skip confirmation prompt")
    p_lv_sub.set_defaults(func=handle_leave_submit)

    p_lv_can = add_leaf(sub_lv, "cancel", "Cancel a leave request")
    p_lv_can.add_argument("request_id", type=int, help="Leave request master ID to cancel")
    p_lv_can.add_argument("--type-id", type=int, default=None, help="Leave type ID (auto-detected if omitted)")
    p_lv_can.add_argument("--reason", default="Cancelled by user", help="Cancellation comment")
    p_lv_can.add_argument("--dry-run", action="store_true", help="Preview without cancelling")
    p_lv_can.set_defaults(func=handle_leave_cancel)

    p_lv_rt = add_leaf(sub_lv, "route", "View approval route hierarchy for a leave request")
    p_lv_rt.add_argument("request_id", type=int, help="Leave request master ID")
    p_lv_rt.set_defaults(func=handle_leave_route)

    p_lv_dl = add_leaf(sub_lv, "download-attachment", "Download attachment from a leave request")
    p_lv_dl.add_argument("request_id", type=int, help="Leave request master ID")
    p_lv_dl.add_argument("file_name", help="Attachment file name")
    p_lv_dl.add_argument("--out", help="Output path")
    p_lv_dl.set_defaults(func=handle_leave_download_attachment)

    # 5. EXPENSE
    _, sub_exp = add_group("expense", "Expense claims, reimbursement categories, details, and routes")
    p_exp_list = add_leaf(sub_exp, "list", "List submitted expense claims")
    p_exp_list.add_argument("--page", type=int, default=1, help="Page index")
    p_exp_list.add_argument("--page-size", type=int, default=20, help="Number of records")
    p_exp_list.add_argument("--status", type=int, default=0, help="Approval status filter")
    p_exp_list.add_argument("--year", type=int, default=0, help="Year filter")
    p_exp_list.add_argument("--month", type=int, default=0, help="Month filter")
    p_exp_list.set_defaults(func=handle_expense_list)

    add_leaf(sub_exp, "categories", "View expense categories and reimbursement types").set_defaults(func=handle_expense_categories)

    p_exp_typ = add_leaf(sub_exp, "types", "Fetch expense types and balances for a category")
    p_exp_typ.add_argument("category_id", type=int, help="Category ID")
    p_exp_typ.add_argument("--year", type=int, help="Year (default: current)")
    p_exp_typ.set_defaults(func=handle_expense_types)

    p_exp_det = add_leaf(sub_exp, "detail", "View line items and custom fields for an expense claim")
    p_exp_det.add_argument("request_id", type=int, help="Expense request ID")
    p_exp_det.set_defaults(func=handle_expense_detail)

    p_exp_sub = add_leaf(sub_exp, "submit", "Submit an expense claim")
    p_exp_sub.add_argument("--date", help="Expense date (YYYY-MM-DD, default: today)")
    p_exp_sub.add_argument("--category-id", type=int, required=True, help="Category ID")
    p_exp_sub.add_argument("--type-id", type=int, required=True, help="Reimbursement Type ID")
    p_exp_sub.add_argument("--amount", type=float, required=True, help="Expense amount")
    p_exp_sub.add_argument("--description", required=True, help="Expense description")
    p_exp_sub.add_argument("--advance", action="store_true", help="Claim is against advance payment")
    p_exp_sub.add_argument("--attach", help="Path to receipt file")
    p_exp_sub.add_argument("--dry-run", action="store_true", help="Preview without submitting")
    p_exp_sub.set_defaults(func=handle_expense_submit)

    p_exp_can = add_leaf(sub_exp, "cancel", "Cancel an expense claim")
    p_exp_can.add_argument("request_id", type=int, help="Expense request ID to cancel")
    p_exp_can.add_argument("--reason", default="Cancelled by user", help="Cancellation comment")
    p_exp_can.add_argument("--dry-run", action="store_true", help="Preview without cancelling")
    p_exp_can.set_defaults(func=handle_expense_cancel)

    p_exp_rt = add_leaf(sub_exp, "route", "View approval route hierarchy for an expense claim")
    p_exp_rt.add_argument("request_id", type=int, help="Expense request ID")
    p_exp_rt.set_defaults(func=handle_expense_route)

    p_exp_dl = add_leaf(sub_exp, "download-attachment", "Download receipt or attachment from an expense claim")
    p_exp_dl.add_argument("request_id", type=int, help="Expense master ID")
    p_exp_dl.add_argument("file_name", help="Attachment file name")
    p_exp_dl.add_argument("--detail-file", action="store_true", help="Download line-item detail receipt")
    p_exp_dl.add_argument("--out", help="Output path")
    p_exp_dl.set_defaults(func=handle_expense_download_attachment)

    # 6. TICKET
    _, sub_tk = add_group("ticket", "Support tickets, helpdesk categories, status, and message chats")
    p_tk_list = add_leaf(sub_tk, "list", "List submitted support tickets")
    p_tk_list.add_argument("--page", type=int, default=1, help="Page index")
    p_tk_list.add_argument("--page-size", type=int, default=20, help="Number of records")
    p_tk_list.add_argument("--status", type=int, default=0, help="Status filter")
    p_tk_list.add_argument("--priority", type=int, default=0, help="Priority filter")
    p_tk_list.add_argument("--category", type=int, default=0, help="Category filter")
    p_tk_list.set_defaults(func=handle_ticket_list)

    add_leaf(sub_tk, "categories", "View ticket categories, priorities, and statuses").set_defaults(func=handle_ticket_categories)

    p_tk_sub = add_leaf(sub_tk, "submit", "Submit a new support ticket")
    p_tk_sub.add_argument("--title", required=True, help="Ticket subject / title")
    p_tk_sub.add_argument("--description", required=True, help="Detailed description of issue")
    p_tk_sub.add_argument("--category-id", type=int, default=0, help="Category ID")
    p_tk_sub.add_argument("--activity-id", type=int, default=0, help="Activity ID")
    p_tk_sub.add_argument("--priority-id", type=int, default=1, help="Priority ID")
    p_tk_sub.add_argument("--attach", help="Path to attachment file")
    p_tk_sub.add_argument("--dry-run", action="store_true", help="Preview without submitting")
    p_tk_sub.set_defaults(func=handle_ticket_submit)

    p_tk_can = add_leaf(sub_tk, "cancel", "Cancel a support ticket")
    p_tk_can.add_argument("ticket_id", type=int, help="Ticket ID to cancel")
    p_tk_can.add_argument("--reason", default="Cancelled by user", help="Cancellation comment")
    p_tk_can.add_argument("--dry-run", action="store_true", help="Preview without cancelling")
    p_tk_can.set_defaults(func=handle_ticket_cancel)

    p_tk_st = add_leaf(sub_tk, "status", "Update a ticket status")
    p_tk_st.add_argument("ticket_id", type=int, help="Ticket ID")
    p_tk_st.add_argument("status_id", type=int, help="Target status ID")
    p_tk_st.add_argument("--remarks", default="", help="Status update remarks")
    p_tk_st.add_argument("--dry-run", action="store_true", help="Preview without updating")
    p_tk_st.set_defaults(func=handle_ticket_status)

    p_tk_chat = add_leaf(sub_tk, "chat", "View or send chat replies for a ticket")
    p_tk_chat.add_argument("ticket_id", type=int, help="Ticket ID")
    p_tk_chat.add_argument("--message", help="Message reply to post")
    p_tk_chat.add_argument("--dry-run", action="store_true", help="Preview without sending")
    p_tk_chat.set_defaults(func=handle_ticket_chat)

    p_tk_dl = add_leaf(sub_tk, "download-attachment", "Download ticket attachment")
    p_tk_dl.add_argument("ticket_id", type=int, help="Ticket ID")
    p_tk_dl.add_argument("file_name", help="Attachment file name")
    p_tk_dl.add_argument("--out", help="Output path")
    p_tk_dl.set_defaults(func=handle_ticket_download_attachment)

    # 7. APPROVALS
    _, sub_app = add_group("approvals", "View and action pending managerial approvals across all modules")
    p_app_list = add_leaf(sub_app, "list", "List pending approvals awaiting action")
    p_app_list.add_argument("--source", choices=["dashboard", "grid"], default="dashboard", help="Fetch from dashboard or FillGrid endpoints")
    p_app_list.set_defaults(func=handle_approvals_list)

    for act_name, act_val in (("approve", "Approved"), ("reject", "Rejected")):
        p_ap = add_leaf(sub_app, act_name, f"{act_name.capitalize()} a pending request")
        p_ap.add_argument("request_id", type=int, help="Request ID")
        p_ap.add_argument("--type", choices=["leave", "attendance", "expense", "training", "employee", "payroll", "performance", "recruitment"], default="leave", help="Request domain")
        p_ap.add_argument("--comments", default=f"{act_val} via FlowHCM CLI", help="Decision comments")
        p_ap.add_argument("--dry-run", action="store_true", help="Preview without submitting")
        p_ap.set_defaults(func=lambda a, _act=act_val: handle_approvals_decide(a, _act))

    p_app_all = add_leaf(sub_app, "approve-all", "Batch approve all pending requests of a given type")
    p_app_all.add_argument("--type", choices=["leave", "attendance", "expense", "payroll", "performance", "recruitment"], required=True, help="Request type to batch approve")
    p_app_all.add_argument("--comments", default="Batch approved via FlowHCM CLI", help="Approval comments")
    p_app_all.add_argument("--dry-run", action="store_true", help="Preview without submitting")
    p_app_all.add_argument("--yes", "-y", action="store_true", help="Skip confirmation prompt")
    p_app_all.set_defaults(func=handle_approvals_approve_all)

    # 8. PAYROLL
    _, sub_pay = add_group("payroll", "Payslips, PDF downloads, tax certificates, and salary analytics")
    add_leaf(sub_pay, "list", "List available monthly payslips").set_defaults(func=handle_payroll_list)

    p_pay_link = add_leaf(sub_pay, "link", "Generate web viewer link for a specific month's payslip")
    p_pay_link.add_argument("--month", required=True, help="Month name e.g. October, November")
    p_pay_link.add_argument("--year", type=int, help="Year (default: current)")
    p_pay_link.add_argument("--password", help="Password if payslip is protected")
    p_pay_link.set_defaults(func=handle_payroll_link)

    p_pay_dl = add_leaf(sub_pay, "download", "Download monthly payslip as a PDF file")
    p_pay_dl.add_argument("--month", required=True, help="Month name e.g. October, November")
    p_pay_dl.add_argument("--year", type=int, help="Year (default: current)")
    p_pay_dl.add_argument("--out", help="Output file path or directory")
    p_pay_dl.add_argument("--password", help="Payslip protection password")
    p_pay_dl.add_argument("--pdf-password", help="Optional PDF encryption password")
    p_pay_dl.set_defaults(func=handle_payroll_download)

    p_pay_tax = add_leaf(sub_pay, "tax-cert", "Download annual tax certificate PDF")
    p_pay_tax.add_argument("--fiscal-year-id", type=int, default=0, help="Fiscal year ID")
    p_pay_tax.add_argument("--fiscal-year", default="", help="Fiscal year label e.g. 2025-2026")
    p_pay_tax.add_argument("--out", help="Output file path or directory")
    p_pay_tax.set_defaults(func=handle_payroll_tax_cert)

    add_leaf(sub_pay, "summary", "Monthly salary summary").set_defaults(func=lambda a: handle_payroll_analytics(a, "summary"))
    p_pb = add_leaf(sub_pay, "breakdown", "Salary component breakdown")
    p_pb.add_argument("--month", type=int, default=0)
    p_pb.add_argument("--year", type=int, default=0)
    p_pb.set_defaults(func=lambda a: handle_payroll_analytics(a, "breakdown"))
    add_leaf(sub_pay, "yearly", "Yearly salary overview").set_defaults(func=lambda a: handle_payroll_analytics(a, "yearly"))
    p_ph = add_leaf(sub_pay, "history", "Salary revision history")
    p_ph.add_argument("--page-size", type=int, default=20)
    p_ph.set_defaults(func=lambda a: handle_payroll_analytics(a, "history"))
    add_leaf(sub_pay, "trends", "Loans, advances, and overtime payroll trends").set_defaults(func=lambda a: handle_payroll_analytics(a, "trends"))

    # 9. PERFORMANCE
    _, sub_perf = add_group("performance", "Performance appraisals, KPIs, and deadlines")
    p_pf_list = add_leaf(sub_perf, "list", "List performance evaluations")
    p_pf_list.add_argument("--page-size", type=int, default=20)
    p_pf_list.set_defaults(func=handle_performance_list)
    add_leaf(sub_perf, "kpis", "View assigned employee KPIs").set_defaults(func=handle_performance_kpis)
    add_leaf(sub_perf, "pending", "View pending evaluations").set_defaults(func=handle_performance_pending)
    p_pf_rt = add_leaf(sub_perf, "route", "View evaluation approval route")
    p_pf_rt.add_argument("request_id", type=int)
    p_pf_rt.set_defaults(func=handle_performance_route)
    p_pf_dl = add_leaf(sub_perf, "deadline", "Check performance submission deadline")
    p_pf_dl.add_argument("approval_route_id", type=int)
    p_pf_dl.add_argument("review_id", type=int)
    p_pf_dl.set_defaults(func=handle_performance_deadline)

    # 10. TRAINING
    _, sub_trn = add_group("training", "Training requests, schedules, and learning docs")
    p_tr_list = add_leaf(sub_trn, "list", "List submitted training requests")
    p_tr_list.add_argument("--page-size", type=int, default=20)
    p_tr_list.set_defaults(func=handle_training_list)
    add_leaf(sub_trn, "upcoming", "View today's and upcoming scheduled trainings").set_defaults(func=handle_training_upcoming)
    add_leaf(sub_trn, "categories", "View training categories, templates, and statuses").set_defaults(func=handle_training_categories)

    p_tr_sub = add_leaf(sub_trn, "submit", "Submit a training request")
    p_tr_sub.add_argument("--template-id", type=int, required=True, help="Training template ID")
    p_tr_sub.add_argument("--description", required=True, help="Training justification / notes")
    p_tr_sub.add_argument("--date", required=True, help="Preferred date (YYYY-MM-DD)")
    p_tr_sub.add_argument("--time", default="10:00 AM", help="Preferred time")
    p_tr_sub.add_argument("--dry-run", action="store_true", help="Preview without submitting")
    p_tr_sub.set_defaults(func=handle_training_submit)

    p_tr_can = add_leaf(sub_trn, "cancel", "Cancel a training request")
    p_tr_can.add_argument("request_id", type=int)
    p_tr_can.add_argument("--reason", default="Cancelled by user")
    p_tr_can.add_argument("--dry-run", action="store_true")
    p_tr_can.set_defaults(func=handle_training_cancel)

    p_tr_rt = add_leaf(sub_trn, "route", "View training approval route")
    p_tr_rt.add_argument("request_id", type=int)
    p_tr_rt.set_defaults(func=handle_training_route)

    p_tr_dl = add_leaf(sub_trn, "download", "Download training template document")
    p_tr_dl.add_argument("template_id", type=int)
    p_tr_dl.add_argument("file_name")
    p_tr_dl.add_argument("--out", help="Output path")
    p_tr_dl.set_defaults(func=handle_training_download)

    # 11. WORKPLACE (polls, desk booking, orgchart)
    _, sub_wp = add_group("workplace", "Polls, desk booking, and organization chart")
    p_wp_polls = add_leaf(sub_wp, "polls", "List open (or all) company polls")
    p_wp_polls.add_argument("--all", action="store_true", help="Include closed polls")
    p_wp_polls.set_defaults(func=handle_workplace_polls)

    p_wp_pshow = add_leaf(sub_wp, "poll-show", "Show poll question and options")
    p_wp_pshow.add_argument("poll_id", type=int)
    p_wp_pshow.set_defaults(func=handle_workplace_poll_show)

    p_wp_vote = add_leaf(sub_wp, "vote", "Vote for a poll option")
    p_wp_vote.add_argument("option_id", type=int)
    p_wp_vote.add_argument("--dry-run", action="store_true")
    p_wp_vote.set_defaults(func=handle_workplace_vote)

    p_wp_uvote = add_leaf(sub_wp, "undo-vote", "Undo vote on a poll")
    p_wp_uvote.add_argument("poll_id", type=int)
    p_wp_uvote.add_argument("--dry-run", action="store_true")
    p_wp_uvote.set_defaults(func=handle_workplace_undo_vote)

    p_wp_dl = add_leaf(sub_wp, "desk-list", "List desk booking requests")
    p_wp_dl.add_argument("--page-size", type=int, default=20)
    p_wp_dl.set_defaults(func=handle_workplace_desk_list)

    add_leaf(sub_wp, "desk-options", "Fetch offices, floors, and rooms dropdowns").set_defaults(func=handle_workplace_desk_options)

    p_wp_ds = add_leaf(sub_wp, "desk-seats", "Inspect room seat availability")
    p_wp_ds.add_argument("--office-id", type=int, required=True)
    p_wp_ds.add_argument("--floor-id", type=int, required=True)
    p_wp_ds.add_argument("--room-id", type=int, required=True)
    p_wp_ds.add_argument("--from", dest="from_date", required=True)
    p_wp_ds.add_argument("--to", dest="to_date")
    p_wp_ds.set_defaults(func=handle_workplace_desk_seats)

    p_wp_db = add_leaf(sub_wp, "desk-book", "Book a desk seat")
    p_wp_db.add_argument("--office-id", type=int, required=True)
    p_wp_db.add_argument("--floor-id", type=int, required=True)
    p_wp_db.add_argument("--room-id", type=int, required=True)
    p_wp_db.add_argument("--seat-id", type=int, required=True)
    p_wp_db.add_argument("--from", dest="from_date", required=True)
    p_wp_db.add_argument("--to", dest="to_date")
    p_wp_db.add_argument("--remarks", default="Booked via FlowHCM CLI")
    p_wp_db.add_argument("--dry-run", action="store_true")
    p_wp_db.set_defaults(func=handle_workplace_desk_book)

    p_wp_dc = add_leaf(sub_wp, "desk-cancel", "Cancel a desk booking request")
    p_wp_dc.add_argument("request_id", type=int)
    p_wp_dc.add_argument("--reason", default="Cancelled by user")
    p_wp_dc.add_argument("--dry-run", action="store_true")
    p_wp_dc.set_defaults(func=handle_workplace_desk_cancel)

    p_wp_org = add_leaf(sub_wp, "orgchart", "Fetch organization chart data")
    p_wp_org.add_argument("--department-id", type=int, default=0)
    p_wp_org.add_argument("--station-id", type=int, default=0)
    p_wp_org.set_defaults(func=handle_workplace_orgchart)

    # 12. PROFILE
    _, sub_prof = add_group("profile", "Personal ESS profile, assets, dependents, documents, roster, and password")
    add_leaf(sub_prof, "me", "Display current employee profile").set_defaults(func=handle_user_me)
    add_leaf(sub_prof, "assets", "List assigned company assets").set_defaults(func=handle_profile_assets)
    add_leaf(sub_prof, "dependents", "List registered dependents").set_defaults(func=handle_profile_dependents)
    add_leaf(sub_prof, "docs", "List employee documents and HR letters").set_defaults(func=handle_profile_docs)

    p_pr_dl = add_leaf(sub_prof, "doc-download", "Download an employee document")
    p_pr_dl.add_argument("file_name")
    p_pr_dl.add_argument("--out", help="Output path")
    p_pr_dl.set_defaults(func=handle_profile_doc_download)

    p_pr_sch = add_leaf(sub_prof, "schedule", "View monthly shift roster schedule")
    p_pr_sch.add_argument("--month", type=int)
    p_pr_sch.add_argument("--year", type=int)
    p_pr_sch.set_defaults(func=handle_profile_schedule)

    p_pr_pw = add_leaf(sub_prof, "password", "Change FlowHCM account password")
    p_pr_pw.add_argument("--email", help="Account email")
    p_pr_pw.add_argument("--current-password", help="Current password (prompted if omitted)")
    p_pr_pw.add_argument("--new-password", help="New password (prompted if omitted)")
    p_pr_pw.add_argument("--dry-run", action="store_true")
    p_pr_pw.set_defaults(func=handle_profile_password)

    # 13. TEAM & COMPANY & DASHBOARD & USER
    _, sub_tm = add_group("team", "View team members and reporting managers")
    add_leaf(sub_tm, "list", "List team members").set_defaults(func=handle_team_list)
    add_leaf(sub_tm, "managers", "List reporting managers").set_defaults(func=handle_managers_list)

    _, sub_co = add_group("company", "Company news, announcements, HR policies, and celebrations")
    add_leaf(sub_co, "news", "View company news and announcements").set_defaults(func=handle_company_news)
    add_leaf(sub_co, "policies", "View company HR policy documents").set_defaults(func=handle_company_policies)
    add_leaf(sub_co, "celebrations", "View upcoming birthdays and work anniversaries").set_defaults(func=handle_company_celebrations)
    p_co_dl = add_leaf(sub_co, "download-attachment", "Download HR policy or announcement attachment")
    p_co_dl.add_argument("file_name")
    p_co_dl.add_argument("--announcement-id", type=int, default=0)
    p_co_dl.add_argument("--title", default="")
    p_co_dl.add_argument("--created-on", default="")
    p_co_dl.add_argument("--out", help="Output path")
    p_co_dl.set_defaults(func=handle_company_download_attachment)

    p_dash = sub.add_parser("dashboard", parents=[global_parent], help="Display overview of ESS dashboard and quick report links")
    p_dash.set_defaults(func=handle_dashboard)

    _, sub_usr = add_group("user", "User and employee information")
    add_leaf(sub_usr, "me", "Display current user profile").set_defaults(func=handle_user_me)

    # 14. REPORT
    _, sub_rep = add_group("report", "Query and export Attendance, Leave, Expense, HelpDesk, and Payroll reports")
    add_leaf(sub_rep, "catalog", "List all supported report names").set_defaults(func=handle_report_catalog)

    p_rep_run = add_leaf(sub_rep, "run", "Run a tabular report and display rows or JSON")
    p_rep_run.add_argument("name", help="Report name (see `flowhcm report catalog`)")
    p_rep_run.add_argument("--from", dest="from_date", help="Start date (YYYY-MM-DD)")
    p_rep_run.add_argument("--to", dest="to_date", help="End date (YYYY-MM-DD)")
    p_rep_run.set_defaults(func=handle_report_run)

    p_rep_dl = add_leaf(sub_rep, "download", "Export a report to PDF or XLSX")
    p_rep_dl.add_argument("name", help="Report name (see `flowhcm report catalog`)")
    p_rep_dl.add_argument("--format", choices=["pdf", "xlsx"], default="pdf", help="Export format")
    p_rep_dl.add_argument("--from", dest="from_date", help="Start date (YYYY-MM-DD)")
    p_rep_dl.add_argument("--to", dest="to_date", help="End date (YYYY-MM-DD)")
    p_rep_dl.add_argument("--out", help="Output path or directory")
    p_rep_dl.set_defaults(func=handle_report_download)

    # 15. EXTENDED DOMAINS (Overtime, Payroll Requests, Attendance Sub-domains, Dashboards, Admin)
    register_extended_cli(
        sub=sub,
        global_parent=global_parent,
        add_group=add_group,
        add_leaf=add_leaf,
        sub_att=sub_att,
        sub_pay=sub_pay,
        p_dash=p_dash,
        get_client=get_client,
        print_action_result=_print_action_result,
        print_approval_route=_print_approval_route,
        handle_dashboard_overview=handle_dashboard,
    )

    # 16. MCP & COMPLETION
    p_mcp = sub.add_parser("mcp", parents=[global_parent], help="Start zero-dependency stdio MCP server for AI assistants")
    p_mcp.set_defaults(func=handle_mcp)

    p_comp = sub.add_parser("completion", parents=[global_parent], help="Print shell completion script (bash, zsh, fish)")
    p_comp.add_argument("shell", choices=["bash", "zsh", "fish"], help="Target shell")
    p_comp.set_defaults(func=handle_completion)

    return p


def _should_rewrite_legacy_attendance(args_list: List[str]) -> bool:
    """Detect pure legacy attendance-submit invocations without hijacking global flags or help."""
    if not args_list:
        return False
    if any(tok in ("-h", "--help", "-V", "--version") for tok in args_list):
        # Allow `--help` after legacy flags only if no known command exists? No: `flowhcm --help` must show root help.
        if not any(tok in _LEGACY_ATTENDANCE_FLAGS for tok in args_list):
            return False

    has_known_cmd = False
    has_legacy_flag = False
    skip_next = False
    for tok in args_list:
        if skip_next:
            skip_next = False
            continue
        if tok in _GLOBAL_VALUE_FLAGS:
            skip_next = True
            continue
        if any(tok.startswith(f + "=") for f in _GLOBAL_VALUE_FLAGS):
            continue
        if tok in _LEGACY_ATTENDANCE_FLAGS:
            has_legacy_flag = True
            continue
        if not tok.startswith("-") and tok in KNOWN_TOP_COMMANDS:
            has_known_cmd = True
            break

    return (not has_known_cmd) and has_legacy_flag


def main(argv: Optional[List[str]] = None) -> int:
    args_list = list(argv) if argv is not None else sys.argv[1:]
    if _should_rewrite_legacy_attendance(args_list):
        args_list = ["attendance", "submit"] + args_list

    parser = build_cli_parser()
    if not args_list:
        parser.print_help()
        return 0

    as_json = "--json" in args_list
    try:
        args = parser.parse_args(args_list)
        if hasattr(args, "func"):
            return args.func(args)
        parser.print_help()
        return 0
    except TokenExpiredError as e:
        if as_json:
            print(format_error_json(str(e), error_type="token_expired", status_code=401), file=sys.stderr)
        else:
            print(red(f"\nAuthentication Error: {e}", stream=sys.stderr), file=sys.stderr)
        return 1
    except FlowHCMAPIError as e:
        if as_json:
            print(format_error_json(str(e), error_type="api_error", status_code=e.status_code), file=sys.stderr)
        else:
            print(red(f"\nAPI Error: {e}", stream=sys.stderr), file=sys.stderr)
        return 1
    except Exception as e:
        if "--verbose" in args_list:
            import traceback
            traceback.print_exc(file=sys.stderr)
        if as_json:
            print(format_error_json(str(e), error_type=type(e).__name__), file=sys.stderr)
        else:
            print(red(f"\nError: {e}", stream=sys.stderr), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

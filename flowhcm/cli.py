"""Command-line interface for FlowHCM."""

from __future__ import annotations

import argparse
import calendar
import getpass
import json
import sys
from datetime import date, datetime, timedelta
from typing import List, Optional

from flowhcm.attendance import (
    cancel_attendance_request,
    get_absent_deductions,
    get_attendance_approval_route,
    get_attendance_flags,
    get_attendance_requests,
    get_missing_attendance_days,
    punch_attendance,
    submit_attendance_batch,
    submit_remote_work,
)
from flowhcm.approvals import (
    get_pending_approvals,
    process_employee_approval,
    process_leave_approval,
)
from flowhcm.client import FlowHCMClient, TokenExpiredError
from flowhcm.config import (
    find_env_file,
    load_env_file,
    parse_curl_command,
    resolve_auth_config,
    save_env_file,
)
from flowhcm.dashboard import get_celebrations, get_full_dashboard, get_user_profile
from flowhcm.expense import (
    cancel_expense,
    get_expense_approval_route,
    get_expense_dropdowns,
    list_expenses,
    submit_expense,
)
from flowhcm.formatters import (
    badge_for_flag,
    badge_for_status,
    bold,
    cyan,
    dim,
    format_json,
    format_table,
    green,
    red,
    yellow,
)
from flowhcm.leave import (
    cancel_leave_request,
    get_leave_approval_route,
    get_leave_balances,
    get_leave_requests,
    resolve_leave_quota,
    submit_leave_request,
)
from flowhcm.models import (
    DATE_FMT_API,
    ShiftConfig,
    generate_month_dates,
    generate_range_dates,
    parse_date,
    parse_int_ranges,
    parse_weekdays,
)
from flowhcm.payroll import (
    build_payslip_viewer_url,
    get_monthly_salary_summary,
    get_payslip_records,
)
from flowhcm.team import (
    get_company_news,
    get_hr_policies,
    get_managers,
    get_team_members,
)
from flowhcm.ticket import (
    cancel_ticket,
    get_ticket_chats,
    get_ticket_dropdowns,
    list_tickets,
    send_ticket_chat,
    submit_ticket,
)


def get_client(args: argparse.Namespace) -> FlowHCMClient:
    auth = resolve_auth_config(
        explicit_env=getattr(args, "env_file", None),
        token=getattr(args, "token", None),
        client_id=getattr(args, "client_id", None),
        current_user=getattr(args, "current_user", None),
        employee_id=getattr(args, "employee_id", None),
        employee_name=getattr(args, "employee_name", None),
        base_url=getattr(args, "base_url", None),
        origin=getattr(args, "origin", None),
    )
    return FlowHCMClient(auth)


# ---------------------------------------------------------------------------
# Auth Commands
# ---------------------------------------------------------------------------

def handle_auth_status(args: argparse.Namespace) -> int:
    client = get_client(args)
    print(bold("=== FlowHCM Configuration & Authentication Status ==="))
    print(f"Env file:      {cyan(str(client.auth.env_file))}")
    print(f"Employee ID:   {cyan(str(client.auth.employee_id))} ({client.auth.employee_name})")
    print(f"Current User:  {cyan(str(client.auth.current_user))}")
    print(f"Client ID:     {cyan(str(client.auth.client_id))}")
    token_preview = f"{client.auth.token[:12]}...{client.auth.token[-12:]}" if len(client.auth.token) > 24 else client.auth.token
    print(f"Token:         {dim(token_preview)}")

    try:
        res = client.check_token_expiry()
        if args.json:
            print(format_json(res))
            return 0

        is_exist = res.get("IsTokenExist")
        code = res.get("code")
        if code == 200 and is_exist is not False:
            print(green("\n✓ Token is VALID and active."))
            return 0
        else:
            print(red("\n✗ Token is EXPIRED or invalid (IsTokenExist: false)."))
            print(yellow("  Log into FlowHCM and run: flowhcm auth set-curl \"<copied-curl>\""))
            print(yellow("  Or run: flowhcm auth login --email <your-email>"))
            return 1
    except Exception as e:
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
    env_path = find_env_file(getattr(args, "env_file", None))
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

        print(red(f"Login failed: {resp}"), file=sys.stderr)
        return 1
    except Exception as e:
        print(red(f"Login error: {e}"), file=sys.stderr)
        return 1


def handle_auth_set_token(args: argparse.Namespace) -> int:
    new_token = args.new_token.strip()
    if not new_token:
        print(red("Error: Empty token provided."), file=sys.stderr)
        return 1

    env_path = find_env_file(getattr(args, "env_file", None))
    save_env_file(env_path, {"FLOWHCM_TOKEN": new_token})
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
        print(red("No cURL command received."), file=sys.stderr)
        return 1

    extracted = parse_curl_command(curl_input)
    if "FLOWHCM_TOKEN" not in extracted:
        print(red("Error: Could not locate 'token:' header in the provided curl command."), file=sys.stderr)
        return 1

    env_path = find_env_file(getattr(args, "env_file", None))
    save_env_file(env_path, extracted)
    print(green(f"✓ Successfully extracted and saved credentials to {env_path}:"))
    for k, v in extracted.items():
        masked = v if len(v) < 24 else f"{v[:8]}...{v[-8:]}"
        print(f"  {bold(k)} = {cyan(masked)}")

    _autofetch_profile_into_env(env_path, args)
    return handle_auth_status(args)


def handle_auth_setup(args: argparse.Namespace) -> int:
    """Interactive setup wizard for configuring any FlowHCM server."""
    env_path = find_env_file(getattr(args, "env_file", None))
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
        print(green(f"\n✓ Setup complete! Try running: flowhcm dashboard"))
    return rc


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
    if not flags:
        print(yellow(f"No attendance data found for {month_name} {year}."))
        return 0

    if args.json:
        print(format_json([f.raw_item for f in flags]))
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
    rows = []
    for d in missing_dates:
        rows.append([
            d.strftime(DATE_FMT_API),
            d.strftime("%A"),
            red("✗ Absent (No Request)"),
            cyan(f"flowhcm attendance submit --year {year} --month {month} --days {d.day}"),
        ])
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
    rows = []
    for r in records:
        rows.append([
            r.request_id,
            r.attendance_date,
            badge_for_status(r.status),
            r.reason,
            r.reason_type or "--",
        ])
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
            print(red("Error: Must provide both --from and --to for a date range."), file=sys.stderr)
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
        print(yellow("No dates matched the specified criteria."), file=sys.stderr)
        return 1

    print(bold(f"\nSubmitting Attendance Request(s) for {len(dates)} day(s):"))
    for d in dates:
        out_d = d + timedelta(days=1) if shift.overnight else d
        print(f"  {d.strftime(DATE_FMT_API)}  in={shift.sign_in}  out={out_d.strftime(DATE_FMT_API)} {shift.sign_out}")

    if not args.yes and not args.dry_run:
        ans = input(bold(f"\nConfirm submitting {len(dates)} attendance request(s)? [y/N] ")).strip().lower()
        if ans not in {"y", "yes"}:
            print(dim("Aborted by user."))
            return 0

    def progress(work_day: date, success: bool, msg: str, req_id: Optional[int]) -> None:
        label = work_day.strftime(DATE_FMT_API)
        if success:
            id_info = f" (id={req_id})" if req_id else ""
            print(f"[{label}] {green('✓')} {msg}{id_info}")
        else:
            print(f"[{label}] {red('✗')} {msg}", file=sys.stderr)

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
    print(bold(f"\nCompleted. Succeeded: {green(str(ok))} | Failed: {red(str(fail))} | Total: {len(dates)}"))
    return 0 if fail == 0 else 1


def handle_attendance_auto_fill(args: argparse.Namespace) -> int:
    client = get_client(args)
    now = datetime.now()
    year = args.year or now.year
    month = args.month or now.month
    month_name = calendar.month_name[month]

    print(cyan(f"Scanning for missing attendance dates in {month_name} {year}..."))
    missing_dates, absent_records = get_missing_attendance_days(client, year, month)

    if not missing_dates:
        print(green(f"✓ No missing attendance dates in {month_name} {year}. Everything is up to date!"))
        return 0

    print(bold(f"Found {len(missing_dates)} missing day(s) to auto-fill:"))
    for d in missing_dates:
        print(f"  - {d.strftime(DATE_FMT_API)} ({d.strftime('%A')})")

    shift = ShiftConfig(
        sign_in=args.sign_in or client.auth.shift_in,
        sign_out=args.sign_out or client.auth.shift_out,
        overnight=args.overnight if args.overnight is not None else client.auth.shift_overnight,
    )

    if not args.yes and not args.dry_run:
        ans = input(bold(f"\nAuto-fill attendance for these {len(missing_dates)} day(s)? [y/N] ")).strip().lower()
        if ans not in {"y", "yes"}:
            print(dim("Aborted by user."))
            return 0

    def progress(work_day: date, success: bool, msg: str, req_id: Optional[int]) -> None:
        label = work_day.strftime(DATE_FMT_API)
        if success:
            id_info = f" (id={req_id})" if req_id else ""
            print(f"[{label}] {green('✓')} {msg}{id_info}")
        else:
            print(f"[{label}] {red('✗')} {msg}", file=sys.stderr)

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
    print(bold(f"\nAuto-fill completed. Succeeded: {green(str(ok))} | Failed: {red(str(fail))} | Total: {len(missing_dates)}"))
    return 0 if fail == 0 else 1


def handle_attendance_cancel(args: argparse.Namespace) -> int:
    client = get_client(args)
    req_id = args.request_id
    comments = args.reason or "Cancelled by user"

    success, msg = cancel_attendance_request(client, req_id, comments=comments)
    if success:
        print(green(f"✓ Attendance request {req_id} cancelled successfully."))
        return 0
    else:
        print(red(f"✗ Failed to cancel attendance request {req_id}: {msg}"), file=sys.stderr)
        return 1


def handle_attendance_route(args: argparse.Namespace) -> int:
    client = get_client(args)
    req_id = args.request_id
    steps = get_attendance_approval_route(client, req_id)
    if args.json:
        print(format_json(steps))
        return 0

    if not steps:
        print(dim(f"No approval routing information returned for attendance request {req_id}."))
        return 0

    print(bold(f"\n=== Approval Route for Attendance Request #{req_id} ===\n"))
    headers = ["Level / Stage", "Approver Name", "Status", "Comments"]
    aligns = ["left", "left", "center", "left"]
    rows = []
    for s in steps:
        rows.append([
            s.get("statusName", "--"),
            bold(s.get("employeeName", "--")),
            badge_for_status(s.get("action", "--")),
            s.get("comments", "--"),
        ])
    print(format_table(headers, rows, aligns))
    return 0


def handle_attendance_punch(args: argparse.Namespace) -> int:
    client = get_client(args)
    punch_type = getattr(args, "type", "in") or "in"
    remarks = getattr(args, "remarks", "") or f"Web Clock-{punch_type.capitalize()}"
    work_from = getattr(args, "work_from", "Office") or "Office"
    lat = float(getattr(args, "latitude", 0.0) or 0.0)
    lon = float(getattr(args, "longitude", 0.0) or 0.0)

    success, msg = punch_attendance(client, punch_type=punch_type, remarks=remarks, work_from=work_from, latitude=lat, longitude=lon)
    if success:
        print(green(f"✓ {msg}"))
        return 0
    print(red(f"✗ Failed to punch attendance: {msg}"), file=sys.stderr)
    return 1


def handle_attendance_remote(args: argparse.Namespace) -> int:
    client = get_client(args)
    day = parse_date(args.date) if getattr(args, "date", None) else date.today()
    remarks = getattr(args, "remarks", "") or "Work from home"
    lat = float(getattr(args, "latitude", 0.0) or 0.0)
    lon = float(getattr(args, "longitude", 0.0) or 0.0)

    success, msg = submit_remote_work(client, work_day=day, remarks=remarks, latitude=lat, longitude=lon)
    if success:
        print(green(f"✓ {msg}"))
        return 0
    print(red(f"✗ Failed to submit remote work: {msg}"), file=sys.stderr)
    return 1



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
        rows.append([
            b.leave_type_name,
            f"{b.entitled:.1f}",
            f"{b.taken:.1f}",
            f"{b.pending:.1f}",
            rem_badge,
            b.quota_id,
        ])
    print(format_table(headers, rows, aligns))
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
    rows = []
    for r in records:
        rows.append([
            r.master_id,
            r.leave_type_name,
            r.from_date,
            r.to_date,
            badge_for_status(r.status),
            r.reason,
        ])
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
        print(red(f"Error: Unknown leave type '{leave_type}'. Available types: {avail}"), file=sys.stderr)
        return 1

    print(bold(f"\nSubmitting Leave Request:"))
    print(f"  Leave Category: {cyan(quota.leave_type_name)} (Current Balance: {quota.balance})")
    print(f"  Period:         {from_date_val} to {to_date_val}")
    print(f"  Reason:         {reason or quota.leave_type_name}")

    if not args.yes and not args.dry_run:
        ans = input(bold(f"\nConfirm submitting {quota.leave_type_name} request? [y/N] ")).strip().lower()
        if ans not in {"y", "yes"}:
            print(dim("Aborted by user."))
            return 0

    success, msg, leave_id = submit_leave_request(
        client,
        leave_type_query=leave_type,
        from_date=from_date_val,
        to_date=to_date_val,
        reason=reason,
        dry_run=args.dry_run,
    )
    if success:
        id_info = f" (ID: {leave_id})" if leave_id else ""
        print(green(f"\n✓ {msg}{id_info}"))
        return 0
    else:
        print(red(f"\n✗ Failed to create leave request: {msg}"), file=sys.stderr)
        return 1


def handle_leave_cancel(args: argparse.Namespace) -> int:
    client = get_client(args)
    req_id = args.request_id
    type_id = args.type_id or 9
    comments = args.reason or "Cancelled by user"

    success, msg = cancel_leave_request(client, req_id, leave_type_id=type_id, comments=comments)
    if success:
        print(green(f"✓ Leave request {req_id} cancelled successfully."))
        return 0
    else:
        print(red(f"✗ Failed to cancel leave request {req_id}: {msg}"), file=sys.stderr)
        return 1


def handle_leave_route(args: argparse.Namespace) -> int:
    client = get_client(args)
    req_id = args.request_id
    steps = get_leave_approval_route(client, req_id)
    if args.json:
        print(format_json(steps))
        return 0

    if not steps:
        print(dim(f"No approval routing information returned for leave request {req_id}."))
        return 0

    print(bold(f"\n=== Approval Route for Leave Request #{req_id} ===\n"))
    headers = ["Level / Stage", "Approver Name", "Status", "Comments"]
    aligns = ["left", "left", "center", "left"]
    rows = []
    for s in steps:
        rows.append([
            s.get("statusName", "--"),
            bold(s.get("employeeName", "--")),
            badge_for_status(s.get("action", "--")),
            s.get("comments", "--"),
        ])
    print(format_table(headers, rows, aligns))
    return 0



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
        print(red(f"Error: No payslip found for {month} {year}."), file=sys.stderr)
        return 1

    print(bold(f"\n=== Payslip Viewer URL: {month} {year} ==="))
    print(cyan(url))
    return 0


# ---------------------------------------------------------------------------
# Team & Organization Commands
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
    rows = []
    for m in members:
        rows.append([bold(m.name), str(m.employee_id) if m.employee_id else "--"])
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

    print(bold(f"\n=== Reporting Managers ===\n"))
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


# ---------------------------------------------------------------------------
# User & Dashboard Commands
# ---------------------------------------------------------------------------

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
    headers = ["ID", "Date", "Category", "Amount (PKR)", "Status", "Description"]
    aligns = ["right", "left", "left", "right", "center", "left"]
    rows = []
    for r in records:
        rows.append([
            r.master_id,
            r.expense_date,
            r.category_name,
            f"{r.amount:,.2f}",
            badge_for_status(r.status),
            r.description or "--",
        ])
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


def handle_expense_submit(args: argparse.Namespace) -> int:
    client = get_client(args)
    d = parse_date(args.date) if getattr(args, "date", None) else date.today()
    success, msg, req_id = submit_expense(
        client,
        expense_date=d,
        category_id=args.category_id,
        type_id=args.type_id,
        amount=args.amount,
        description=args.description,
        is_advance=1 if getattr(args, "advance", False) else 0,
    )
    if success:
        print(green(f"✓ Expense claim submitted successfully. Request ID: {req_id or '--'}"))
        return 0
    print(red(f"✗ Failed to submit expense: {msg}"), file=sys.stderr)
    return 1


def handle_expense_cancel(args: argparse.Namespace) -> int:
    client = get_client(args)
    success, msg = cancel_expense(client, [args.request_id], comments=getattr(args, "reason", "Cancelled by user"))
    if success:
        print(green(f"✓ Expense claim #{args.request_id} cancelled successfully."))
        return 0
    print(red(f"✗ Failed to cancel expense: {msg}"), file=sys.stderr)
    return 1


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
    rows = []
    for r in records:
        rows.append([
            r.ticket_id,
            r.ticket_code,
            r.title,
            r.category,
            r.priority,
            badge_for_status(r.status),
            r.created_on,
        ])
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
    success, msg, tid = submit_ticket(
        client,
        title=args.title,
        description=args.description,
        category_id=getattr(args, "category_id", 0) or 0,
        activity_id=getattr(args, "activity_id", 0) or 0,
        priority_id=getattr(args, "priority_id", 1) or 1,
    )
    if success:
        print(green(f"✓ Support ticket created successfully. Ticket ID: {tid or '--'}"))
        return 0
    print(red(f"✗ Failed to create support ticket: {msg}"), file=sys.stderr)
    return 1


def handle_ticket_cancel(args: argparse.Namespace) -> int:
    client = get_client(args)
    success, msg = cancel_ticket(client, ticket_id=args.ticket_id, remarks=getattr(args, "reason", "Cancelled by user"))
    if success:
        print(green(f"✓ Ticket #{args.ticket_id} cancelled successfully."))
        return 0
    print(red(f"✗ Failed to cancel ticket: {msg}"), file=sys.stderr)
    return 1


def handle_ticket_chat(args: argparse.Namespace) -> int:
    client = get_client(args)
    if getattr(args, "message", None):
        success, msg = send_ticket_chat(client, ticket_id=args.ticket_id, message=args.message)
        if success:
            print(green(f"✓ Message sent to ticket #{args.ticket_id}"))
            return 0
        print(red(f"✗ Failed to send message: {msg}"), file=sys.stderr)
        return 1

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


# ---------------------------------------------------------------------------
# Approvals Commands
# ---------------------------------------------------------------------------

def handle_approvals_list(args: argparse.Namespace) -> int:
    client = get_client(args)
    approvals = get_pending_approvals(client)
    if args.json:
        print(format_json({k: [i.raw_data for i in v] for k, v in approvals.items()}))
        return 0

    att_items = approvals.get("attendance", [])
    lv_items = approvals.get("leave", [])
    tk_items = approvals.get("ticket", [])
    total = len(att_items) + len(lv_items) + len(tk_items)

    if total == 0:
        print(green("\n✓ No pending approval requests! Everything is clear."))
        return 0

    print(bold(f"\n=== Pending Approvals ({total} items awaiting action) ==="))
    if att_items:
        print(bold(f"\nAttendance Requests ({len(att_items)}):"))
        headers = ["ID", "Employee", "Date", "Details"]
        rows = [[i.request_id, i.employee_name, i.submission_date, i.details] for i in att_items]
        print(format_table(headers, rows))

    if lv_items:
        print(bold(f"\nLeave Requests ({len(lv_items)}):"))
        headers = ["ID", "Employee", "Date", "Details"]
        rows = [[i.request_id, i.employee_name, i.submission_date, i.details] for i in lv_items]
        print(format_table(headers, rows))

    if tk_items:
        print(bold(f"\nTicket Requests ({len(tk_items)}):"))
        headers = ["ID", "Employee", "Date", "Details"]
        rows = [[i.request_id, i.employee_name, i.submission_date, i.details] for i in tk_items]
        print(format_table(headers, rows))
    return 0


def handle_approvals_approve(args: argparse.Namespace) -> int:
    client = get_client(args)
    req_id = args.request_id
    req_type = getattr(args, "type", "leave") or "leave"
    comments = getattr(args, "comments", "Approved via FlowHCM CLI") or "Approved via FlowHCM CLI"

    if req_type.lower() == "leave":
        success, msg = process_leave_approval(client, req_id, action="Approved", comments=comments)
    else:
        success, msg = process_employee_approval(client, req_id, action="Approved", comments=comments)

    if success:
        print(green(f"✓ {msg}"))
        return 0
    print(red(f"✗ Failed to approve request: {msg}"), file=sys.stderr)
    return 1


def handle_approvals_reject(args: argparse.Namespace) -> int:
    client = get_client(args)
    req_id = args.request_id
    req_type = getattr(args, "type", "leave") or "leave"
    comments = getattr(args, "comments", "Rejected via FlowHCM CLI") or "Rejected via FlowHCM CLI"

    if req_type.lower() == "leave":
        success, msg = process_leave_approval(client, req_id, action="Rejected", comments=comments)
    else:
        success, msg = process_employee_approval(client, req_id, action="Rejected", comments=comments)

    if success:
        print(green(f"✓ {msg}"))
        return 0
    print(red(f"✗ Failed to reject request: {msg}"), file=sys.stderr)
    return 1




# ---------------------------------------------------------------------------
# CLI Argument Parser Construction
# ---------------------------------------------------------------------------

def build_cli_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="flowhcm",
        description="FlowHCM CLI: Attendance, Leaves, Payroll, Team, and Auth Management.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )

    # Global options
    p.add_argument("--env-file", help="Path to custom .env file")
    p.add_argument("--base-url", help="Override FLOWHCM_BASE_URL (e.g. https://apiXX.flowhcm.com/api)")
    p.add_argument("--origin", help="Override FLOWHCM_ORIGIN (e.g. https://yourcompany.flowhcm.com)")
    p.add_argument("--token", help="Override FLOWHCM_TOKEN")
    p.add_argument("--current-user", help="Override FLOWHCM_CURRENT_USER")
    p.add_argument("--client-id", help="Override FLOWHCM_CLIENT_ID")
    p.add_argument("--employee-id", type=int, help="Override FLOWHCM_EMPLOYEE_ID")
    p.add_argument("--employee-name", help="Override FLOWHCM_EMPLOYEE_NAME")
    p.add_argument("--json", action="store_true", help="Output raw JSON instead of tables")

    sub = p.add_subparsers(dest="command")

    # 0. INIT (Alias for auth setup)
    p_init = sub.add_parser("init", help="Interactive setup wizard to configure any FlowHCM server")
    p_init.set_defaults(func=handle_auth_setup)

    # 1. AUTH
    p_auth = sub.add_parser("auth", help="Authentication and token management")
    sub_auth = p_auth.add_subparsers(dest="auth_action")

    p_a_setup = sub_auth.add_parser("setup", help="Interactive setup wizard to configure server & credentials")
    p_a_setup.set_defaults(func=handle_auth_setup)

    p_a_stat = sub_auth.add_parser("status", help="Check token validity and expiration")
    p_a_stat.set_defaults(func=handle_auth_status)

    p_a_login = sub_auth.add_parser("login", help="Directly authenticate with email & password")
    p_a_login.add_argument("--email", help="FlowHCM account email")
    p_a_login.add_argument("--password", help="FlowHCM account password (omit for hidden prompt)")
    p_a_login.set_defaults(func=handle_auth_login)

    p_a_tok = sub_auth.add_parser("set-token", help="Save a new token to .env")
    p_a_tok.add_argument("new_token", help="The raw token string")
    p_a_tok.set_defaults(func=handle_auth_set_token)

    p_a_curl = sub_auth.add_parser("set-curl", help="Extract credentials from a pasted cURL command")
    p_a_curl.add_argument("curl_text", nargs="?", help="cURL command string (or omit to paste interactively)")
    p_a_curl.set_defaults(func=handle_auth_set_curl)

    # 2. ATTENDANCE
    p_att = sub.add_parser("attendance", help="Attendance requests, flags, and calendar")
    sub_att = p_att.add_subparsers(dest="att_action")

    p_at_stat = sub_att.add_parser("status", help="Show calendar flags and attendance summary for a month")
    p_at_stat.add_argument("--year", type=int, help="Year (default: current)")
    p_at_stat.add_argument("--month", type=int, help="Month 1-12 (default: current)")
    p_at_stat.set_defaults(func=handle_attendance_status)

    p_at_miss = sub_att.add_parser("missing", help="List absent days that have NO attendance request logged yet")
    p_at_miss.add_argument("--year", type=int, help="Year (default: current)")
    p_at_miss.add_argument("--month", type=int, help="Month 1-12 (default: current)")
    p_at_miss.set_defaults(func=handle_attendance_missing)

    p_at_list = sub_att.add_parser("list", help="List submitted attendance requests")
    p_at_list.add_argument("--page-size", type=int, default=30, help="Number of records to show")
    p_at_list.add_argument("--from", dest="from_date", help="From date (YYYY-MM-DD)")
    p_at_list.add_argument("--to", dest="to_date", help="To date (YYYY-MM-DD)")
    p_at_list.set_defaults(func=handle_attendance_list)

    p_at_sub = sub_att.add_parser("submit", help="Submit attendance request for specific days or ranges")
    p_at_sub.add_argument("--year", type=int, help="Year e.g. 2026")
    p_at_sub.add_argument("--month", type=int, help="Month 1-12")
    p_at_sub.add_argument("--months", help="Comma-separated months or range e.g. 8,9,10")
    p_at_sub.add_argument("--days", help="Specific day(s) e.g. 1-5,10,15")
    p_at_sub.add_argument("--from", dest="from_date", help="Start date (YYYY-MM-DD)")
    p_at_sub.add_argument("--to", dest="to_date", help="End date (YYYY-MM-DD)")
    p_at_sub.add_argument("--weekdays", default="mon-sun", help="Filter weekdays e.g. mon-fri (default: all)")
    p_at_sub.add_argument("--exclude", help="Exclude dates comma-separated")
    p_at_sub.add_argument("--sign-in", default=None, help="Sign-in time HH:MM:SS (default: FLOWHCM_SHIFT_IN or 09:00:00)")
    p_at_sub.add_argument("--sign-out", default=None, help="Sign-out time HH:MM:SS (default: FLOWHCM_SHIFT_OUT or 18:00:00)")
    p_at_sub.add_argument("--overnight", action=argparse.BooleanOptionalAction, default=None, help="Overnight shift (default: FLOWHCM_SHIFT_OVERNIGHT or false)")
    p_at_sub.add_argument("--reason", default="", help="Reason text")
    p_at_sub.add_argument("--reason-type-id", default="4", help="Reason type ID (3=Other, 4=Forgot attendance)")
    p_at_sub.add_argument("--delay", type=float, default=3.0, help="Seconds between API requests (default: 3)")
    p_at_sub.add_argument("--dry-run", action="store_true", help="Print payloads without submitting")
    p_at_sub.add_argument("--yes", "-y", action="store_true", help="Skip confirmation prompt")
    p_at_sub.set_defaults(func=handle_attendance_submit)

    p_at_auto = sub_att.add_parser("auto-fill", help="Auto-fill all missing/absent days for a month")
    p_at_auto.add_argument("--year", type=int, help="Year (default: current)")
    p_at_auto.add_argument("--month", type=int, help="Month 1-12 (default: current)")
    p_at_auto.add_argument("--sign-in", default=None, help="Sign-in time HH:MM:SS (default: FLOWHCM_SHIFT_IN or 09:00:00)")
    p_at_auto.add_argument("--sign-out", default=None, help="Sign-out time HH:MM:SS (default: FLOWHCM_SHIFT_OUT or 18:00:00)")
    p_at_auto.add_argument("--overnight", action=argparse.BooleanOptionalAction, default=None, help="Overnight shift (default: FLOWHCM_SHIFT_OVERNIGHT or false)")
    p_at_auto.add_argument("--reason", default="", help="Reason text")
    p_at_auto.add_argument("--reason-type-id", default="4", help="Reason type ID (3=Other, 4=Forgot attendance)")
    p_at_auto.add_argument("--delay", type=float, default=3.0, help="Seconds between API requests (default: 3)")
    p_at_auto.add_argument("--dry-run", action="store_true", help="Preview without submitting")
    p_at_auto.add_argument("--yes", "-y", action="store_true", help="Skip confirmation prompt")
    p_at_auto.set_defaults(func=handle_attendance_auto_fill)

    p_at_can = sub_att.add_parser("cancel", help="Cancel an attendance request")
    p_at_can.add_argument("request_id", type=int, help="Attendance request ID to cancel")
    p_at_can.add_argument("--reason", default="Cancelled by user", help="Cancellation comment")
    p_at_can.set_defaults(func=handle_attendance_cancel)

    p_at_rt = sub_att.add_parser("route", help="View approval route hierarchy for an attendance request")
    p_at_rt.add_argument("request_id", type=int, help="Attendance request ID")
    p_at_rt.set_defaults(func=handle_attendance_route)

    p_at_pch = sub_att.add_parser("punch", help="Punch web attendance (Clock-In / Clock-Out)")
    p_at_pch.add_argument("--type", choices=["in", "out"], default="in", help="Punch type: in or out (default: in)")
    p_at_pch.add_argument("--remarks", default="", help="Punch remarks")
    p_at_pch.add_argument("--work-from", default="Office", help="Work location e.g. Office, Home")
    p_at_pch.add_argument("--latitude", type=float, default=0.0, help="GPS latitude")
    p_at_pch.add_argument("--longitude", type=float, default=0.0, help="GPS longitude")
    p_at_pch.set_defaults(func=handle_attendance_punch)

    p_at_rem = sub_att.add_parser("remote", help="Submit Remote Work / WFH attendance")
    p_at_rem.add_argument("--date", help="Date (YYYY-MM-DD, default: today)")
    p_at_rem.add_argument("--remarks", default="Work from home", help="Remote work remarks")
    p_at_rem.add_argument("--latitude", type=float, default=0.0, help="GPS latitude")
    p_at_rem.add_argument("--longitude", type=float, default=0.0, help="GPS longitude")
    p_at_rem.set_defaults(func=handle_attendance_remote)

    # 3. LEAVE
    p_lv = sub.add_parser("leave", help="Leave balances, requests, and approval routes")
    sub_lv = p_lv.add_subparsers(dest="leave_action")

    p_lv_bal = sub_lv.add_parser("balance", help="Show remaining leave balances")
    p_lv_bal.set_defaults(func=handle_leave_balance)

    p_lv_list = sub_lv.add_parser("list", help="List submitted leave requests")
    p_lv_list.add_argument("--page-size", type=int, default=20, help="Number of records to show")
    p_lv_list.set_defaults(func=handle_leave_list)

    p_lv_sub = sub_lv.add_parser("submit", help="Submit a leave request (Sick, Annual, Unpaid, etc.)")
    p_lv_sub.add_argument("--type", required=True, help="Leave type e.g. sick, annual, unpaid")
    p_lv_sub.add_argument("--from", dest="from_date", required=True, help="Start date (YYYY-MM-DD or DD/Mon/YYYY)")
    p_lv_sub.add_argument("--to", dest="to_date", help="End date (defaults to --from for single day)")
    p_lv_sub.add_argument("--reason", help="Reason text (defaults to leave type name)")
    p_lv_sub.add_argument("--dry-run", action="store_true", help="Preview without submitting")
    p_lv_sub.add_argument("--yes", "-y", action="store_true", help="Skip confirmation prompt")
    p_lv_sub.set_defaults(func=handle_leave_submit)

    p_lv_can = sub_lv.add_parser("cancel", help="Cancel a leave request")
    p_lv_can.add_argument("request_id", type=int, help="Leave request master ID to cancel")
    p_lv_can.add_argument("--type-id", type=int, default=9, help="Leave type ID (default: 9 for Sick)")
    p_lv_can.add_argument("--reason", default="Cancelled by user", help="Cancellation comment")
    p_lv_can.set_defaults(func=handle_leave_cancel)

    p_lv_rt = sub_lv.add_parser("route", help="View approval route hierarchy for a leave request")
    p_lv_rt.add_argument("request_id", type=int, help="Leave request master ID")
    p_lv_rt.set_defaults(func=handle_leave_route)

    # 4. EXPENSE
    p_exp = sub.add_parser("expense", help="Expense claims, reimbursement categories, and routes")
    sub_exp = p_exp.add_subparsers(dest="expense_action")

    p_exp_list = sub_exp.add_parser("list", help="List submitted expense claims")
    p_exp_list.add_argument("--page", type=int, default=1, help="Page index (default: 1)")
    p_exp_list.add_argument("--page-size", type=int, default=20, help="Number of records to show")
    p_exp_list.add_argument("--status", type=int, default=0, help="Approval status filter (0=All)")
    p_exp_list.add_argument("--year", type=int, default=0, help="Year filter")
    p_exp_list.add_argument("--month", type=int, default=0, help="Month filter")
    p_exp_list.set_defaults(func=handle_expense_list)

    p_exp_cat = sub_exp.add_parser("categories", help="View expense categories and reimbursement types")
    p_exp_cat.set_defaults(func=handle_expense_categories)

    p_exp_sub = sub_exp.add_parser("submit", help="Submit an expense claim")
    p_exp_sub.add_argument("--date", help="Expense date (YYYY-MM-DD, default: today)")
    p_exp_sub.add_argument("--category-id", type=int, required=True, help="Category ID (see `expense categories`)")
    p_exp_sub.add_argument("--type-id", type=int, required=True, help="Reimbursement Type ID (see `expense categories`)")
    p_exp_sub.add_argument("--amount", type=float, required=True, help="Expense amount (PKR)")
    p_exp_sub.add_argument("--description", required=True, help="Expense description")
    p_exp_sub.add_argument("--advance", action="store_true", help="Claim is against advance payment")
    p_exp_sub.set_defaults(func=handle_expense_submit)

    p_exp_can = sub_exp.add_parser("cancel", help="Cancel an expense claim")
    p_exp_can.add_argument("request_id", type=int, help="Expense request ID to cancel")
    p_exp_can.add_argument("--reason", default="Cancelled by user", help="Cancellation comment")
    p_exp_can.set_defaults(func=handle_expense_cancel)

    p_exp_rt = sub_exp.add_parser("route", help="View approval route hierarchy for an expense claim")
    p_exp_rt.add_argument("request_id", type=int, help="Expense request ID")
    p_exp_rt.set_defaults(func=handle_expense_route)

    # 5. TICKET (HelpDesk)
    p_tk = sub.add_parser("ticket", help="Support tickets, helpdesk categories, and message chats")
    sub_tk = p_tk.add_subparsers(dest="ticket_action")

    p_tk_list = sub_tk.add_parser("list", help="List submitted support tickets")
    p_tk_list.add_argument("--page", type=int, default=1, help="Page index (default: 1)")
    p_tk_list.add_argument("--page-size", type=int, default=20, help="Number of records to show")
    p_tk_list.add_argument("--status", type=int, default=0, help="Status filter (0=All)")
    p_tk_list.add_argument("--priority", type=int, default=0, help="Priority filter (0=All)")
    p_tk_list.add_argument("--category", type=int, default=0, help="Category filter (0=All)")
    p_tk_list.set_defaults(func=handle_ticket_list)

    p_tk_cat = sub_tk.add_parser("categories", help="View ticket categories, priorities, and statuses")
    p_tk_cat.set_defaults(func=handle_ticket_categories)

    p_tk_sub = sub_tk.add_parser("submit", help="Submit a new support ticket")
    p_tk_sub.add_argument("--title", required=True, help="Ticket subject / title")
    p_tk_sub.add_argument("--description", required=True, help="Detailed description of issue")
    p_tk_sub.add_argument("--category-id", type=int, default=0, help="Category ID (default: 0)")
    p_tk_sub.add_argument("--activity-id", type=int, default=0, help="Activity ID (default: 0)")
    p_tk_sub.add_argument("--priority-id", type=int, default=1, help="Priority ID (default: 1)")
    p_tk_sub.set_defaults(func=handle_ticket_submit)

    p_tk_can = sub_tk.add_parser("cancel", help="Cancel a support ticket")
    p_tk_can.add_argument("ticket_id", type=int, help="Ticket ID to cancel")
    p_tk_can.add_argument("--reason", default="Cancelled by user", help="Cancellation comment")
    p_tk_can.set_defaults(func=handle_ticket_cancel)

    p_tk_chat = sub_tk.add_parser("chat", help="View or send chat replies for a ticket")
    p_tk_chat.add_argument("ticket_id", type=int, help="Ticket ID")
    p_tk_chat.add_argument("--message", help="Message reply to post")
    p_tk_chat.set_defaults(func=handle_ticket_chat)

    # 6. APPROVALS
    p_app = sub.add_parser("approvals", help="View pending managerial approvals for attendance, leaves, and tickets")
    sub_app = p_app.add_subparsers(dest="approvals_action")

    p_app_list = sub_app.add_parser("list", help="List all pending approvals awaiting action")
    p_app_list.set_defaults(func=handle_approvals_list)

    p_app_app = sub_app.add_parser("approve", help="Approve a pending request (Leave or Employee)")
    p_app_app.add_argument("request_id", type=int, help="Request ID to approve")
    p_app_app.add_argument("--type", choices=["leave", "employee"], default="leave", help="Request type (default: leave)")
    p_app_app.add_argument("--comments", default="Approved via FlowHCM CLI", help="Approval comments")
    p_app_app.set_defaults(func=handle_approvals_approve)

    p_app_rej = sub_app.add_parser("reject", help="Reject a pending request (Leave or Employee)")
    p_app_rej.add_argument("request_id", type=int, help="Request ID to reject")
    p_app_rej.add_argument("--type", choices=["leave", "employee"], default="leave", help="Request type (default: leave)")
    p_app_rej.add_argument("--comments", default="Rejected via FlowHCM CLI", help="Rejection comments")
    p_app_rej.set_defaults(func=handle_approvals_reject)


    # 7. PAYROLL
    p_pay = sub.add_parser("payroll", help="Payslips and monthly salary statements")
    sub_pay = p_pay.add_subparsers(dest="payroll_action")

    p_pay_list = sub_pay.add_parser("list", help="List all available monthly payslips")
    p_pay_list.set_defaults(func=handle_payroll_list)

    p_pay_link = sub_pay.add_parser("link", help="Generate web viewer link for a specific month's payslip")
    p_pay_link.add_argument("--month", required=True, help="Month name e.g. October, November")
    p_pay_link.add_argument("--year", type=int, help="Year (default: current)")
    p_pay_link.add_argument("--password", help="Password if payslip is protected")
    p_pay_link.set_defaults(func=handle_payroll_link)

    # 8. TEAM
    p_tm = sub.add_parser("team", help="View team members and reporting managers")
    sub_tm = p_tm.add_subparsers(dest="team_action")

    p_tm_list = sub_tm.add_parser("list", help="List team members")
    p_tm_list.set_defaults(func=handle_team_list)

    p_tm_mgr = sub_tm.add_parser("managers", help="List reporting managers")
    p_tm_mgr.set_defaults(func=handle_managers_list)

    # 9. COMPANY
    p_co = sub.add_parser("company", help="Company news, announcements, HR policies, and celebrations")
    sub_co = p_co.add_subparsers(dest="company_action")

    p_co_news = sub_co.add_parser("news", help="View company news and announcements")
    p_co_news.set_defaults(func=handle_company_news)

    p_co_pol = sub_co.add_parser("policies", help="View company HR policy documents")
    p_co_pol.set_defaults(func=handle_company_policies)

    p_co_cel = sub_co.add_parser("celebrations", help="View upcoming birthdays and work anniversaries")
    p_co_cel.set_defaults(func=handle_company_celebrations)

    # 10. DASHBOARD
    p_dash = sub.add_parser("dashboard", help="Display overview of ESS dashboard and quick report links")
    p_dash.set_defaults(func=handle_dashboard)

    # 11. USER
    p_usr = sub.add_parser("user", help="User and employee information")
    sub_usr = p_usr.add_subparsers(dest="user_action")

    p_u_me = sub_usr.add_parser("me", help="Display current user profile")
    p_u_me.set_defaults(func=handle_user_me)

    return p


def main(argv: Optional[List[str]] = None) -> int:
    args_list = list(argv) if argv is not None else sys.argv[1:]

    # Backward compatibility: if top-level arguments look like the legacy attendance tool
    # (e.g. `flowhcm_attendance.py --year 2026 --month 11 --days 1,2 -y`), route to `attendance submit`
    known_commands = {
        "init", "auth", "attendance", "leave", "expense", "ticket", "approvals",
        "payroll", "team", "company", "dashboard", "user", "-h", "--help"
    }
    if args_list and not any(args_list[0] == c for c in known_commands):
        args_list = ["attendance", "submit"] + args_list

    parser = build_cli_parser()
    if not args_list:
        parser.print_help()
        return 0

    try:
        args = parser.parse_args(args_list)
        if hasattr(args, "func"):
            return args.func(args)
        parser.print_help()
        return 0
    except TokenExpiredError as e:
        print(red(f"\nAuthentication Error: {e}"), file=sys.stderr)
        return 1
    except Exception as e:
        print(red(f"\nError: {e}"), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())

"""CLI handlers and registration for init, auth, today, inbox, and notifications."""

from __future__ import annotations

import argparse
import getpass
import json
import sys
import tempfile
from pathlib import Path
from typing import Any, Optional

from flowhcm.cli_app.common import print_action_result, resolve_client
from flowhcm.client import FlowHCMClient
from flowhcm.cockpit import format_today_oneline, get_unified_inbox
from flowhcm.config import (
    find_env_file,
    get_active_profile_name,
    list_profiles,
    load_env_file,
    parse_curl_command,
    profile_env_path,
    save_env_file,
    set_active_profile,
)
from flowhcm.dashboard import get_full_dashboard
from flowhcm.formatters import badge_for_status, bold, cyan, dim, format_json, format_table, green, red, yellow
from flowhcm.notifications import get_notifications, mark_notified, mark_notifications_read
from flowhcm.services.auth_browser import capture_browser_auth, default_browser_profile_dir
from flowhcm.ui import render_box_table, render_panel, render_progress_bar, render_stat_grid, spinner


def handle_auth_status(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    as_json = bool(getattr(args, "json", False))
    try:
        res = client.check_token_expiry()
        is_exist = res.get("IsTokenExist")
        valid = res.get("code") == 200 and is_exist is not False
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
        preview = f"{tok[:12]}...{tok[-12:]}" if len(tok) > 24 else tok
        print(f"Token:         {dim(preview)}")

        if valid:
            print(green("\n✓ Token is VALID and active."))
            return 0
        print(red("\n✗ Token is EXPIRED or invalid (IsTokenExist: false)."))
        print(yellow("  Refresh automatically in browser: flowhcm auth refresh"))
        print(yellow('  Or paste cURL:                    flowhcm auth set-curl "<copied-curl>"'))
        print(yellow("  Or log in directly:               flowhcm auth login --email <your-email>"))
        return 1
    except Exception as e:
        if as_json:
            print(format_json({"valid": False, "env_file": str(client.auth.env_file), "error": str(e)}))
            return 1
        print(red(f"\n✗ Error checking token: {e}"))
        return 1


def _autofetch_profile_into_env(env_path, args: argparse.Namespace) -> None:
    file_env = load_env_file(env_path)
    if file_env.get("FLOWHCM_EMPLOYEE_ID") and file_env.get("FLOWHCM_EMPLOYEE_NAME"):
        return
    try:
        client = resolve_client(args)
        dash = get_full_dashboard(client)
        updates = {}
        emp_list = dash.get("employeeDashboard", []) if isinstance(dash, dict) else []
        if emp_list and isinstance(emp_list, list) and emp_list[0].get("employeeName"):
            updates["FLOWHCM_EMPLOYEE_NAME"] = emp_list[0]["employeeName"]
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
    password = args.password or getpass.getpass(bold("Password: "))

    print(cyan(f"Authenticating as {email}..."))
    try:
        resp = FlowHCMClient.login(email=email, password=password, client_id=client_id, base_url=base_url, origin=origin)
        if isinstance(resp, dict) and resp.get("success") is not False:
            msg_obj = resp.get("message", {})
            token = msg_obj.get("token")
            cu = msg_obj.get("currentUser", {})
            user_rights = cu.get("userRights", [])
            cu_len = str(len(json.dumps(user_rights))) if user_rights else file_env.get("FLOWHCM_CURRENT_USER", "")
            emp_id = str(cu.get("pkEmployeeID", "") or file_env.get("FLOWHCM_EMPLOYEE_ID", ""))
            emp_name = cu.get("employeeName", "")

            if token:
                updates = {"FLOWHCM_TOKEN": token, "FLOWHCM_BASE_URL": base_url.rstrip("/"), "FLOWHCM_CLIENT_ID": client_id}
                if origin:
                    updates["FLOWHCM_ORIGIN"] = origin.rstrip("/")
                if cu_len:
                    updates["FLOWHCM_CURRENT_USER"] = cu_len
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


def _handle_otp(args: argparse.Namespace, resend: bool) -> int:
    env_path = find_env_file(getattr(args, "env_file", None), profile=getattr(args, "profile", None))
    file_env = load_env_file(env_path)
    base_url = getattr(args, "base_url", None) or file_env.get("FLOWHCM_BASE_URL", "")
    origin = getattr(args, "origin", None) or file_env.get("FLOWHCM_ORIGIN", "")
    client_id = getattr(args, "client_id", None) or file_env.get("FLOWHCM_CLIENT_ID", "")
    token = getattr(args, "token", None) or file_env.get("FLOWHCM_TOKEN", "")
    if resend:
        resp = FlowHCMClient.resend_otp(args.email, token=token, client_id=client_id, base_url=base_url, origin=origin)
        label = "Resend OTP"
    else:
        resp = FlowHCMClient.verify_otp(args.otp, token=token, client_id=client_id, base_url=base_url, origin=origin)
        label = "OTP"
    if args.json:
        print(format_json(resp))
        return 0
    print(green(f"✓ {label} response: {resp.get('message', resp)}"))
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


def _run_browser_auth(
    args: argparse.Namespace,
    *,
    default_domain: str = "",
    force_new_login: bool = False,
) -> int:
    """Shared handler for ``auth browser`` and ``auth refresh``."""
    env_path = find_env_file(getattr(args, "env_file", None), profile=getattr(args, "profile", None))
    file_env = load_env_file(env_path)
    as_json = bool(getattr(args, "json", False))

    domain = (getattr(args, "domain", None) or default_domain or file_env.get("FLOWHCM_ORIGIN", "")).strip()
    if not domain:
        if as_json or not sys.stdin.isatty():
            msg = "Missing FlowHCM domain. Pass --domain <company.flowhcm.com> or set FLOWHCM_ORIGIN."
            if as_json:
                print(format_json({"ok": False, "error": msg}))
            else:
                print(red(f"✗ {msg}"), file=sys.stderr)
            return 1
        domain = input(bold("FlowHCM web domain (e.g. futurenostics.flowhcm.com): ")).strip()
    if not domain:
        print(red("✗ FlowHCM domain is required."), file=sys.stderr)
        return 1

    timeout_seconds = float(getattr(args, "timeout", 300.0) or 300.0)
    no_persist = bool(getattr(args, "no_persist", False))
    profile_name = getattr(args, "profile", None) or get_active_profile_name()

    if not as_json:
        print(bold("\n=== FlowHCM Browser Authentication ==="))
        print(f"Portal:  {cyan(domain)}")
        print(f"Target:  {cyan(str(env_path))}")
        print(dim("Opening Chrome... Sign in if prompted; the browser will close automatically once captured."))

    try:
        if no_persist:
            with tempfile.TemporaryDirectory(prefix="flowhcm-browser-") as tmpdir:
                creds = capture_browser_auth(
                    domain,
                    profile_dir=Path(tmpdir),
                    timeout_seconds=timeout_seconds,
                    existing_token=file_env.get("FLOWHCM_TOKEN", ""),
                    force_new_login=force_new_login,
                )
        else:
            creds = capture_browser_auth(
                domain,
                profile_dir=default_browser_profile_dir(profile_name),
                timeout_seconds=timeout_seconds,
                existing_token=file_env.get("FLOWHCM_TOKEN", ""),
                force_new_login=force_new_login,
            )
    except Exception as exc:
        if as_json:
            print(format_json({"ok": False, "error": str(exc)}))
        else:
            print(red(f"\n✗ Browser capture failed: {exc}"), file=sys.stderr)
        return 1

    save_env_file(env_path, creds)
    if not as_json:
        print(green(f"\n✓ Captured and saved credentials to {env_path}:"))
        for k, v in creds.items():
            masked = v if len(v) < 24 else f"{v[:8]}...{v[-8:]}"
            print(f"  {bold(k)} = {cyan(masked)}")
        _autofetch_profile_into_env(env_path, args)
    return handle_auth_status(args)


def handle_auth_browser(args: argparse.Namespace) -> int:
    return _run_browser_auth(
        args,
        force_new_login=bool(getattr(args, "force", False)),
    )


def handle_auth_refresh(args: argparse.Namespace) -> int:
    return _run_browser_auth(
        args,
        force_new_login=bool(getattr(args, "force", False)),
    )


def handle_auth_setup(args: argparse.Namespace) -> int:
    env_path = find_env_file(getattr(args, "env_file", None), profile=getattr(args, "profile", None))
    print(bold("\n=== FlowHCM CLI Setup Wizard ==="))
    print(f"Config will be saved to: {cyan(str(env_path))}\n")
    print("Choose setup method:")
    print(f"  {bold('1.')} Open FlowHCM in Chrome & auto-capture credentials {green('(Recommended - works with SSO/OTP)')}")
    print(f"  {bold('2.')} Paste a cURL command from browser DevTools")
    print(f"  {bold('3.')} Enter FlowHCM server details and log in with email/password\n")

    choice = input(bold("Select option [1/2/3] (default 1): ")).strip() or "1"
    if choice == "1":
        rc = handle_auth_browser(args)
    elif choice == "2":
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


def handle_today(args: argparse.Namespace) -> int:
    import flowhcm.cli as cli_mod

    client = resolve_client(args)
    oneline = bool(getattr(args, "oneline", False))
    with spinner("Fetching daily cockpit...", enabled=None if not (args.json or oneline) else False):
        snap = cli_mod.get_today_snapshot(client, year=getattr(args, "year", None), month=getattr(args, "month", None))

    if oneline:
        print(format_today_oneline(snap))
        return 0
    if args.json:
        print(format_json(snap))
        return 0

    prof = snap.get("profile", {})
    print(render_panel(
        f"FlowHCM Daily Cockpit — {snap['date']}",
        [
            f"{bold(prof.get('employee_name', '--'))}  |  {cyan(prof.get('designation', '--'))} ({prof.get('department', '--')})",
            f"Station: {prof.get('station', '--')}  |  Manager: {prof.get('manager_name', '--')}",
        ],
    ))

    missing = snap.get("missing_days", [])
    approvals_tot = snap.get("pending_approvals_total", 0)
    unread = snap.get("unread_notifications_count", 0)
    polls = snap.get("open_polls_count", 0)
    print(render_stat_grid([
        ("Missing Days", str(len(missing)), "31" if missing else "32"),
        ("Pending Approvals", str(approvals_tot), "33" if approvals_tot else "32"),
        ("Unread Alerts", str(unread), "36" if unread else "32"),
        ("Open Polls", str(polls), "35" if polls else "32"),
    ]))

    if missing:
        lines = [
            f"Dates: {', '.join(missing[:10])}" + (f" (+{len(missing) - 10} more)" if len(missing) > 10 else ""),
            dim(f"Run: flowhcm attendance auto-fill --year {snap['year']} --month {snap['month']} --dry-run"),
        ]
        print(render_panel(f"Missing Attendance ({len(missing)})", lines, border_color="33"))

    balances = snap.get("leave_balances", [])
    if balances:
        bal_lines = [
            f"{b['leave_type']:16s}  {render_progress_bar(b['balance'], max(1.0, float(b.get('entitled') or b['balance'] or 1.0)))}  ({b['balance']} left)"
            for b in balances[:6]
        ]
        print(render_panel("Leave Balances", bal_lines, border_color="32"))

    notifs = snap.get("notifications", [])
    if notifs:
        n_lines = [
            f"{yellow('●') if not n['is_read'] else dim('○')} [{n['id']}] {bold(n['title'])}: {n['message']}"
            for n in notifs[:5]
        ]
        print(render_panel("Recent Notifications", n_lines, border_color="36"))

    cels = snap.get("celebrations", [])
    if cels:
        c_lines = [f"• {c['employee_name']} — {c['event_type']} ({c['event_date']})" for c in cels[:5]]
        print(render_panel("Upcoming Celebrations", c_lines, border_color="35"))
    print(dim("Tip: Run `flowhcm ui` for the interactive terminal UI."))
    return 0


def handle_inbox(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    with spinner("Loading inbox...", enabled=None if not args.json else False):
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
        print(render_panel("FlowHCM Actionable Inbox", [green("✓ Inbox is clear! No pending approvals or unread notifications.")], border_color="32"))
        return 0

    print(render_panel(
        f"FlowHCM Actionable Inbox ({inbox['total_items']} items)",
        [f"Approvals: {bold(str(inbox['total_approvals']))}  |  Notifications: {bold(str(inbox['total_notifications']))}"],
    ))
    for kind in ("attendance", "leave", "expense", "ticket", "payroll", "performance", "recruitment"):
        items = inbox["approvals"].get(kind, [])
        if items:
            print(render_box_table(
                ["ID", "Employee", "Date", "Details"],
                [[i.request_id, i.employee_name, i.submission_date, i.details] for i in items],
                title=f"Pending {kind.capitalize()} Approvals ({len(items)})",
            ))

    notifs = inbox["notifications"]
    if notifs:
        rows = [[n.notification_id, n.title, n.message[:60], n.created_on, badge_for_status("Read" if n.is_read else "Unread")] for n in notifs]
        print(render_box_table(["ID", "Title", "Message", "Date", "Status"], rows, title=f"Notifications ({len(notifs)})"))
    return 0


def handle_notify_list(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    items = get_notifications(client, include_all=bool(getattr(args, "all", False)))
    if args.json:
        print(format_json([n.__dict__ for n in items]))
        return 0
    if not items:
        print(dim("No notifications found."))
        return 0
    print(bold(f"\n=== Notifications ({len(items)}) ===\n"))
    rows = [[n.notification_id, n.title, n.message, n.created_on, badge_for_status("Read" if n.is_read else "Unread")] for n in items]
    print(format_table(["ID", "Title", "Message", "Date", "Status"], rows))
    return 0


def handle_notify_read(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    dry = bool(getattr(args, "dry_run", False))
    ids = list(getattr(args, "ids", []) or [])
    if getattr(args, "all", False):
        ids = [n.notification_id for n in get_notifications(client, include_all=False) if not n.is_read and n.notification_id]
        if not ids:
            if args.json:
                print(format_json({"ok": True, "marked_ids": [], "message": "No unread notifications"}))
                return 0
            print(green("✓ No unread notifications."))
            return 0
    ok, msg = mark_notifications_read(client, ids, dry_run=dry)
    return print_action_result(args.json, {"ok": ok, "dry_run": dry, "ids": ids, "message": msg}, msg, msg)


def register_auth_and_cockpit(sub: Any, global_parent: argparse.ArgumentParser, add_group: Any, add_leaf: Any) -> None:
    """Register init, today, inbox, auth, and notify parsers."""
    sub.add_parser("init", parents=[global_parent], help="Interactive setup wizard to configure any FlowHCM server").set_defaults(func=handle_auth_setup)

    p_today = sub.add_parser("today", parents=[global_parent], help="Consolidated daily cockpit (attendance, leave, inbox, alerts)")
    p_today.add_argument("--year", type=int, help="Year (default: current)")
    p_today.add_argument("--month", type=int, help="Month 1-12 (default: current)")
    p_today.add_argument("--oneline", action="store_true", help="Compact single-line output for shell prompts / tmux")
    p_today.set_defaults(func=handle_today)

    p_inbox = sub.add_parser("inbox", parents=[global_parent], help="Unified actionable queue across approvals and unread alerts")
    p_inbox.add_argument("--all", action="store_true", help="Include read notifications as well")
    p_inbox.set_defaults(func=handle_inbox)

    _, sub_auth = add_group("auth", "Authentication, OTP, and multi-profile management")
    add_leaf(sub_auth, "setup", "Interactive setup wizard").set_defaults(func=handle_auth_setup)
    add_leaf(sub_auth, "status", "Check token validity and expiration").set_defaults(func=handle_auth_status)

    p_a_login = add_leaf(sub_auth, "login", "Directly authenticate with email & password")
    p_a_login.add_argument("--email", help="FlowHCM account email")
    p_a_login.add_argument("--password", help="FlowHCM account password (omit for hidden prompt)")
    p_a_login.set_defaults(func=handle_auth_login)

    p_a_otp = add_leaf(sub_auth, "verify-otp", "Verify login OTP code")
    p_a_otp.add_argument("otp", help="OTP code")
    p_a_otp.set_defaults(func=lambda a: _handle_otp(a, resend=False))

    p_a_rotp = add_leaf(sub_auth, "resend-otp", "Resend login OTP code")
    p_a_rotp.add_argument("--email", required=True, help="Account email")
    p_a_rotp.set_defaults(func=lambda a: _handle_otp(a, resend=True))

    p_a_tok = add_leaf(sub_auth, "set-token", "Save a new token to .env")
    p_a_tok.add_argument("new_token", help="The raw token string")
    p_a_tok.set_defaults(func=handle_auth_set_token)

    p_a_curl = add_leaf(sub_auth, "set-curl", "Extract credentials from a pasted cURL command")
    p_a_curl.add_argument("curl_text", nargs="?", help="cURL command string (or omit to paste interactively)")
    p_a_curl.set_defaults(func=handle_auth_set_curl)

    p_a_browser = add_leaf(sub_auth, "browser", "Open FlowHCM portal in Chrome and auto-capture login credentials")
    p_a_browser.add_argument("--domain", help="FlowHCM web domain or URL (e.g. futurenostics.flowhcm.com)")
    p_a_browser.add_argument("--timeout", type=float, default=300.0, help="Seconds to wait for login (default: 300)")
    p_a_browser.add_argument("--no-persist", action="store_true", help="Use an ephemeral browser profile (do not remember session)")
    p_a_browser.add_argument("--force", action="store_true", help="Clear saved browser session and force a fresh login")
    p_a_browser.set_defaults(func=handle_auth_browser)

    p_a_refresh = add_leaf(sub_auth, "refresh", "Refresh FlowHCM token via browser session (auto-opens saved domain)")
    p_a_refresh.add_argument("--domain", help="Override saved FLOWHCM_ORIGIN domain")
    p_a_refresh.add_argument("--timeout", type=float, default=300.0, help="Seconds to wait for login (default: 300)")
    p_a_refresh.add_argument("--no-persist", action="store_true", help="Use an ephemeral browser profile")
    p_a_refresh.add_argument("--force", action="store_true", help="Clear saved browser session and require fresh sign-in")
    p_a_refresh.set_defaults(func=handle_auth_refresh)

    add_leaf(sub_auth, "profiles", "List saved multi-workspace profiles").set_defaults(func=handle_auth_profiles)
    p_a_use = add_leaf(sub_auth, "use-profile", "Set active named profile (or 'default' to clear)")
    p_a_use.add_argument("name", help="Profile name or 'default'")
    p_a_use.set_defaults(func=handle_auth_use_profile)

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
    p_n_ack.set_defaults(func=lambda a: (lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": bool(getattr(a, "dry_run", False)), "message": msg}, msg, msg))(*mark_notified(resolve_client(a), dry_run=bool(getattr(a, "dry_run", False)))))

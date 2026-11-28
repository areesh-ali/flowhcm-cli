"""CLI handlers and registration for attendance, exemptions, shifts, and remote work."""

from __future__ import annotations

import argparse
import calendar
import sys
from datetime import date, datetime, timedelta
from typing import Any, List, Optional

from flowhcm.attendance import (
    cancel_attendance_request,
    cancel_exemption_request,
    cancel_remote_work_request,
    cancel_shift_request,
    get_absent_deductions,
    get_attendance_approval_route,
    get_attendance_compare_data,
    get_attendance_detail_data,
    get_attendance_flags,
    get_attendance_requests,
    get_current_shift,
    get_exemption_approval_route,
    get_missing_attendance_days,
    get_remote_work_approval_route,
    get_shift_approval_route,
    list_exemption_requests,
    list_remote_work_requests,
    list_shift_requests,
    punch_attendance,
    submit_attendance_batch,
    submit_exemption_request,
    submit_remote_work,
    validate_manual_attendance,
)
from flowhcm.cli_app.common import (
    BooleanOptionalAction,
    confirm_action,
    print_action_result,
    print_approval_route,
    print_dict_rows,
    resolve_client,
)
from flowhcm.dashboard import get_attendance_dashboard_summary
from flowhcm.formatters import badge_for_flag, badge_for_status, bold, cyan, dim, format_json, format_table, green, red, yellow
from flowhcm.ui import render_box_table, render_panel, render_progress_bar, spinner
from flowhcm.models import (
    DATE_FMT_API,
    ShiftConfig,
    generate_month_dates,
    generate_range_dates,
    parse_date,
    parse_int_ranges,
    parse_weekdays,
)


def _run_attendance_batch(args: argparse.Namespace, client: Any, dates: List[date], *, action_label: str) -> int:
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

    print(bold(f"\n{action_label}. Succeeded: {green(str(ok))} | Failed: {red(str(fail))} | Total: {len(dates)}"))
    return 0 if fail == 0 else 1


def handle_attendance_status(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    now = datetime.now()
    year, month = args.year or now.year, args.month or now.month
    month_name = calendar.month_name[month]

    with spinner(f"Fetching {month_name} {year} attendance...", enabled=None if not args.json else False):
        flags = get_attendance_flags(client, year, month)
    if args.json:
        print(format_json([f.raw_item for f in flags]))
        return 0
    if not flags:
        print(yellow(f"No attendance data found for {month_name} {year}."))
        return 0

    rows = []
    counts: dict[str, int] = {}
    for f in flags:
        counts[f.flag_name] = counts.get(f.flag_name, 0) + 1
        rows.append([f.day_str, f.weekday_str, badge_for_flag(f.flag_name), f.actual_in or "--", f.actual_out or "--", f.worked_hours or "--"])
    print(render_box_table(
        ["Date", "Day", "Status", "Actual In", "Actual Out", "Worked Hours"],
        rows,
        ["left", "left", "left", "center", "center", "center"],
        title=f"Attendance Summary: {month_name} {year} ({client.auth.employee_name})",
    ))

    total_days = len(flags)
    breakdown_lines = [
        f"{badge_for_flag(flag_name):24s}  {render_progress_bar(count, total_days)}  ({count}d)"
        for flag_name, count in sorted(counts.items(), key=lambda x: -x[1])
    ]
    print(render_panel("Summary Breakdown", breakdown_lines, border_color="36"))

    absents = get_absent_deductions(client)
    if absents:
        ab_lines = [f"{red('✗')} {ab.get('absentDate')} ({ab.get('status')})" for ab in absents]
        print(render_panel(f"Flagged for Absent Deduction ({len(absents)})", ab_lines, border_color="31"))
    return 0


def handle_attendance_missing(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    now = datetime.now()
    year, month = args.year or now.year, args.month or now.month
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

    rows = [
        [d.strftime(DATE_FMT_API), d.strftime("%A"), red("✗ Absent (No Request)"), cyan(f"flowhcm attendance submit --year {year} --month {month} --days {d.day}")]
        for d in missing_dates
    ]
    print(format_table(["Date", "Day", "Status", "Action Needed"], rows))
    print(yellow(f"\nTo auto-submit all {len(missing_dates)} missing day(s) in one step, run:"))
    print(bold(f"  flowhcm attendance auto-fill --year {year} --month {month}"))
    return 0


def handle_attendance_list(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    records = get_attendance_requests(client, from_date=args.from_date, to_date=args.to_date, page_size=args.page_size or 30)
    if args.json:
        print(format_json([r.raw_data for r in records]))
        return 0
    if not records:
        print(dim("No attendance requests found."))
        return 0
    print(bold(f"\n=== Submitted Attendance Requests ({len(records)} records) ===\n"))
    rows = [[r.request_id, r.attendance_date, badge_for_status(r.status), r.reason, r.reason_type or "--"] for r in records]
    print(format_table(["ID", "Attendance Date", "Approval Status", "Reason", "Category"], rows, ["right", "left", "center", "left", "left"]))
    return 0


def handle_attendance_submit(args: argparse.Namespace) -> int:
    client = resolve_client(args)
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
        months = parse_int_ranges(args.months) if args.months else [args.month or now.month]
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
        shift_in = args.sign_in or client.auth.shift_in
        shift_out = args.sign_out or client.auth.shift_out
        ov = args.overnight if args.overnight is not None else client.auth.shift_overnight
        print(bold(f"\nSubmitting Attendance Request(s) for {len(dates)} day(s):"))
        for d in dates:
            out_d = d + timedelta(days=1) if ov else d
            print(f"  {d.strftime(DATE_FMT_API)}  in={shift_in}  out={out_d.strftime(DATE_FMT_API)} {shift_out}")

    rc = confirm_action(args, f"Confirm submitting {len(dates)} attendance request(s)?", "Non-interactive --json submission requires -y/--yes or --dry-run.")
    if rc is not None:
        return rc
    return _run_attendance_batch(args, client, dates, action_label="Completed")


def handle_attendance_auto_fill(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    now = datetime.now()
    year, month = args.year or now.year, args.month or now.month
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

    rc = confirm_action(args, f"Auto-fill attendance for these {len(missing_dates)} day(s)?", "Non-interactive --json auto-fill requires -y/--yes or --dry-run.")
    if rc is not None:
        return rc
    return _run_attendance_batch(args, client, missing_dates, action_label="Auto-fill completed")


def handle_attendance_punch(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    punch_type = getattr(args, "type", "in") or "in"
    remarks = getattr(args, "remarks", "") or f"Web Clock-{punch_type.capitalize()}"
    work_from = getattr(args, "work_from", "Office") or "Office"
    dry = bool(getattr(args, "dry_run", False))
    ok, msg = punch_attendance(
        client,
        punch_type=punch_type,
        remarks=remarks,
        work_from=work_from,
        latitude=float(getattr(args, "latitude", 0.0) or 0.0),
        longitude=float(getattr(args, "longitude", 0.0) or 0.0),
        dry_run=dry,
    )
    return print_action_result(args.json, {"ok": ok, "dry_run": dry, "type": punch_type, "work_from": work_from, "message": msg}, msg, f"Failed to punch attendance: {msg}")


def handle_attendance_remote(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    day = parse_date(args.date) if getattr(args, "date", None) else date.today()
    dry = bool(getattr(args, "dry_run", False))
    ok, msg = submit_remote_work(
        client,
        work_day=day,
        remarks=getattr(args, "remarks", "") or "Work from home",
        latitude=float(getattr(args, "latitude", 0.0) or 0.0),
        longitude=float(getattr(args, "longitude", 0.0) or 0.0),
        dry_run=dry,
    )
    return print_action_result(args.json, {"ok": ok, "dry_run": dry, "date": day.strftime("%Y-%m-%d"), "message": msg}, msg, f"Failed to submit remote work: {msg}")


def register_attendance(add_group: Any, add_leaf: Any) -> Any:
    """Register the `attendance` command group and return its subparsers object."""
    _, sub_att = add_group("attendance", "Attendance requests, flags, punches, exemptions, shifts, and remote work")

    p_stat = add_leaf(sub_att, "status", "Show calendar flags and attendance summary for a month")
    p_stat.add_argument("--year", type=int)
    p_stat.add_argument("--month", type=int)
    p_stat.set_defaults(func=handle_attendance_status)

    p_miss = add_leaf(sub_att, "missing", "List absent days without an active attendance request")
    p_miss.add_argument("--year", type=int)
    p_miss.add_argument("--month", type=int)
    p_miss.set_defaults(func=handle_attendance_missing)

    p_list = add_leaf(sub_att, "list", "List submitted attendance requests")
    p_list.add_argument("--page-size", type=int, default=30)
    p_list.add_argument("--from", dest="from_date")
    p_list.add_argument("--to", dest="to_date")
    p_list.set_defaults(func=handle_attendance_list)

    p_sub = add_leaf(sub_att, "submit", "Submit attendance request for specific days or ranges")
    p_sub.add_argument("--year", type=int)
    p_sub.add_argument("--month", type=int)
    p_sub.add_argument("--months")
    p_sub.add_argument("--days")
    p_sub.add_argument("--from", dest="from_date")
    p_sub.add_argument("--to", dest="to_date")
    p_sub.add_argument("--weekdays", default="mon-sun")
    p_sub.add_argument("--exclude")
    p_sub.add_argument("--sign-in", default=None)
    p_sub.add_argument("--sign-out", default=None)
    p_sub.add_argument("--overnight", action=BooleanOptionalAction, default=None)
    p_sub.add_argument("--reason", default="")
    p_sub.add_argument("--reason-type-id", default="4")
    p_sub.add_argument("--delay", type=float, default=3.0)
    p_sub.add_argument("--dry-run", action="store_true")
    p_sub.add_argument("--yes", "-y", action="store_true")
    p_sub.set_defaults(func=handle_attendance_submit)

    p_auto = add_leaf(sub_att, "auto-fill", "Auto-fill all missing/absent days for a month")
    p_auto.add_argument("--year", type=int)
    p_auto.add_argument("--month", type=int)
    p_auto.add_argument("--sign-in", default=None)
    p_auto.add_argument("--sign-out", default=None)
    p_auto.add_argument("--overnight", action=BooleanOptionalAction, default=None)
    p_auto.add_argument("--reason", default="")
    p_auto.add_argument("--reason-type-id", default="4")
    p_auto.add_argument("--delay", type=float, default=3.0)
    p_auto.add_argument("--dry-run", action="store_true")
    p_auto.add_argument("--yes", "-y", action="store_true")
    p_auto.set_defaults(func=handle_attendance_auto_fill)

    p_can = add_leaf(sub_att, "cancel", "Cancel an attendance request")
    p_can.add_argument("request_id", type=int)
    p_can.add_argument("--reason", default="Cancelled by user")
    p_can.add_argument("--dry-run", action="store_true")
    p_can.set_defaults(func=lambda a: (lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "request_id": a.request_id, "message": msg}, f"Attendance request {a.request_id}: {msg}", f"Failed to cancel attendance request {a.request_id}: {msg}"))(*cancel_attendance_request(resolve_client(a), a.request_id, comments=a.reason or "Cancelled by user", dry_run=bool(getattr(a, "dry_run", False)))))

    p_rt = add_leaf(sub_att, "route", "View approval route hierarchy for an attendance request")
    p_rt.add_argument("request_id", type=int)
    p_rt.set_defaults(func=lambda a: print_approval_route(f"Attendance Request #{a.request_id}", get_attendance_approval_route(resolve_client(a), a.request_id), a.json))

    p_pch = add_leaf(sub_att, "punch", "Punch web attendance (Clock-In / Clock-Out)")
    p_pch.add_argument("--type", choices=["in", "out"], default="in")
    p_pch.add_argument("--remarks", default="")
    p_pch.add_argument("--work-from", default="Office")
    p_pch.add_argument("--latitude", type=float, default=0.0)
    p_pch.add_argument("--longitude", type=float, default=0.0)
    p_pch.add_argument("--dry-run", action="store_true")
    p_pch.set_defaults(func=handle_attendance_punch)

    p_rem = add_leaf(sub_att, "remote", "Submit Remote Work / WFH attendance")
    p_rem.add_argument("--date")
    p_rem.add_argument("--remarks", default="Work from home")
    p_rem.add_argument("--latitude", type=float, default=0.0)
    p_rem.add_argument("--longitude", type=float, default=0.0)
    p_rem.add_argument("--dry-run", action="store_true")
    p_rem.set_defaults(func=handle_attendance_remote)

    p_diff = add_leaf(sub_att, "diff", "Compare original vs requested times for an attendance request")
    p_diff.add_argument("request_id", type=int)
    p_diff.set_defaults(func=lambda a: (print(format_json(get_attendance_compare_data(resolve_client(a), a.request_id))), 0)[1])

    add_leaf(sub_att, "validate", "Check manual attendance eligibility").set_defaults(
        func=lambda a: (lambda ok, msg: print_action_result(a.json, {"ok": ok, "message": msg}, msg, msg))(*validate_manual_attendance(resolve_client(a)))
    )

    p_det = add_leaf(sub_att, "detail", "Inspect shift and punch logs for a specific date")
    p_det.add_argument("--date")
    p_det.set_defaults(func=lambda a: (print(format_json(get_attendance_detail_data(resolve_client(a), a.date or date.today()))), 0)[1])

    add_leaf(sub_att, "summary", "Fetch high-level ESS attendance summary counters").set_defaults(
        func=lambda a: (print(format_json(get_attendance_dashboard_summary(resolve_client(a)))), 0)[1]
    )

    # Sub-domains: exemption, shift, remote work requests
    p_ex_l = add_leaf(sub_att, "exemption-list", "List attendance exemption requests")
    p_ex_l.add_argument("--page", type=int, default=1)
    p_ex_l.add_argument("--page-size", type=int, default=30)
    p_ex_l.set_defaults(func=lambda a: print_dict_rows(list_exemption_requests(resolve_client(a), page=a.page, page_size=a.page_size), a.json, "No exemption requests found."))

    p_ex_s = add_leaf(sub_att, "exemption-submit", "Submit an attendance exemption request")
    p_ex_s.add_argument("--date", required=True)
    p_ex_s.add_argument("--reason", required=True)
    p_ex_s.add_argument("--flag-id", type=int, default=0)
    p_ex_s.add_argument("--reason-type-id", type=int, default=0)
    p_ex_s.add_argument("--dry-run", action="store_true")
    p_ex_s.set_defaults(func=lambda a: (lambda ok, msg, rid: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "request_id": rid, "message": msg}, msg, msg))(*submit_exemption_request(resolve_client(a), a.date, a.reason, a.flag_id, a.reason_type_id, dry_run=a.dry_run)))

    p_ex_c = add_leaf(sub_att, "exemption-cancel", "Cancel an attendance exemption request")
    p_ex_c.add_argument("request_id", type=int)
    p_ex_c.add_argument("--reason", default="Cancelled by user")
    p_ex_c.add_argument("--dry-run", action="store_true")
    p_ex_c.set_defaults(func=lambda a: (lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "request_id": a.request_id, "message": msg}, msg, msg))(*cancel_exemption_request(resolve_client(a), a.request_id, comments=a.reason, dry_run=a.dry_run)))

    p_ex_r = add_leaf(sub_att, "exemption-route", "View approval route for an exemption request")
    p_ex_r.add_argument("request_id", type=int)
    p_ex_r.set_defaults(func=lambda a: print_approval_route(f"Exemption #{a.request_id}", get_exemption_approval_route(resolve_client(a), a.request_id), a.json))

    p_sh_l = add_leaf(sub_att, "shift-list", "List shift change requests")
    p_sh_l.add_argument("--page", type=int, default=1)
    p_sh_l.add_argument("--page-size", type=int, default=30)
    p_sh_l.set_defaults(func=lambda a: print_dict_rows(list_shift_requests(resolve_client(a), page=a.page, page_size=a.page_size), a.json, "No shift requests found."))

    p_sh_cur = add_leaf(sub_att, "shift-current", "Fetch employee current shift assignment")
    p_sh_cur.add_argument("--emp-id", type=int, default=None)
    p_sh_cur.set_defaults(func=lambda a: (print(format_json(get_current_shift(resolve_client(a), a.emp_id))), 0)[1])

    p_sh_c = add_leaf(sub_att, "shift-cancel", "Cancel a shift request")
    p_sh_c.add_argument("request_id", type=int)
    p_sh_c.add_argument("--reason", default="Cancelled by user")
    p_sh_c.add_argument("--dry-run", action="store_true")
    p_sh_c.set_defaults(func=lambda a: (lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "request_id": a.request_id, "message": msg}, msg, msg))(*cancel_shift_request(resolve_client(a), a.request_id, comments=a.reason, dry_run=a.dry_run)))

    p_sh_r = add_leaf(sub_att, "shift-route", "View approval route for a shift request")
    p_sh_r.add_argument("request_id", type=int)
    p_sh_r.set_defaults(func=lambda a: print_approval_route(f"Shift #{a.request_id}", get_shift_approval_route(resolve_client(a), a.request_id), a.json))

    p_rw_l = add_leaf(sub_att, "remote-list", "List submitted remote work requests")
    p_rw_l.add_argument("--page", type=int, default=1)
    p_rw_l.add_argument("--page-size", type=int, default=30)
    p_rw_l.set_defaults(func=lambda a: print_dict_rows(list_remote_work_requests(resolve_client(a), page=a.page, page_size=a.page_size), a.json, "No remote work requests found."))

    p_rw_c = add_leaf(sub_att, "remote-cancel", "Cancel a remote work request")
    p_rw_c.add_argument("request_id", type=int)
    p_rw_c.add_argument("--reason", default="Cancelled by user")
    p_rw_c.add_argument("--dry-run", action="store_true")
    p_rw_c.set_defaults(func=lambda a: (lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "request_id": a.request_id, "message": msg}, msg, msg))(*cancel_remote_work_request(resolve_client(a), a.request_id, comments=a.reason, dry_run=a.dry_run)))

    p_rw_r = add_leaf(sub_att, "remote-route", "View approval route for a remote work request")
    p_rw_r.add_argument("request_id", type=int)
    p_rw_r.set_defaults(func=lambda a: print_approval_route(f"Remote Work #{a.request_id}", get_remote_work_approval_route(resolve_client(a), a.request_id), a.json))

    return sub_att

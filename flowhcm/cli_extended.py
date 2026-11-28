"""Extended CLI subcommands for Overtime, Payroll Requests, Attendance Sub-domains, Dashboards, and Admin."""

from __future__ import annotations

import argparse
from typing import Any, Callable, Dict, List, Optional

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
from flowhcm.attendance import (
    cancel_exemption_request,
    cancel_remote_work_request,
    cancel_shift_request,
    get_current_shift,
    get_exemption_approval_route,
    get_remote_work_approval_route,
    get_shift_approval_route,
    list_exemption_requests,
    list_remote_work_requests,
    list_shift_requests,
    submit_exemption_request,
)
from flowhcm.dashboard import (
    DASHBOARD_PANELS,
    fetch_dashboard_panel,
    get_helpdesk_dashboard,
    get_payroll_stats_dashboard,
    get_recruitment_dashboard,
    list_dashboard_panels,
)
from flowhcm.formatters import (
    badge_for_status,
    bold,
    cyan,
    dim,
    format_json,
    format_table,
)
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


def _print_dict_rows(rows: List[Dict[str, Any]], as_json: bool, empty_msg: str, preferred_cols: Optional[List[str]] = None) -> int:
    if as_json:
        print(format_json(rows))
        return 0
    if not rows:
        print(dim(empty_msg))
        return 0
    if preferred_cols:
        cols = [c for c in preferred_cols if any(c in r for r in rows)]
        if not cols:
            cols = list(rows[0].keys())[:8]
    else:
        cols = list(rows[0].keys())[:8]
    table_rows = []
    for r in rows:
        row_vals = []
        for c in cols:
            v = r.get(c, "--")
            if "status" in c.lower() and isinstance(v, str):
                row_vals.append(badge_for_status(v))
            else:
                row_vals.append(v if v is not None else "--")
        table_rows.append(row_vals)
    print(format_table(cols, table_rows))
    return 0


def register_extended_cli(
    *,
    sub: Any,
    global_parent: argparse.ArgumentParser,
    add_group: Callable[[str, str], tuple[argparse.ArgumentParser, Any]],
    add_leaf: Callable[[Any, str, str], argparse.ArgumentParser],
    sub_att: Any,
    sub_pay: Any,
    p_dash: argparse.ArgumentParser,
    get_client: Callable[[argparse.Namespace], Any],
    print_action_result: Callable[[bool, dict[str, Any], str, str], int],
    print_approval_route: Callable[[str, List[dict[str, Any]], bool], int],
    handle_dashboard_overview: Callable[[argparse.Namespace], int],
) -> None:
    """Register extended CLI groups and leaves onto the main FlowHCM parser."""

    # ------------------------------------------------------------------
    # OVERTIME GROUP
    # ------------------------------------------------------------------
    def _ot_list(args: argparse.Namespace) -> int:
        client = get_client(args)
        rows = list_overtime_requests(
            client,
            page=args.page,
            page_size=args.page_size,
            employee_id=args.emp_id,
            approval_status_id=args.status,
            title=args.title or "",
            year=args.year,
            month=args.month,
            from_date=args.from_date or "",
            to_date=args.to_date or "",
        )
        return _print_dict_rows(
            rows,
            args.json,
            "No overtime requests found.",
            [
                "pkOvertimeRequestId",
                "timeline",
                "title",
                "WeekdayOvertimeHours",
                "HolidayOvertimeHours",
                "GazzettedHolidayOvertimeHours",
                "approvalStatusName",
                "description",
            ],
        )

    def _ot_hours(args: argparse.Namespace) -> int:
        client = get_client(args)
        info = get_overtime_hours_data(client, args.date, employee_id=args.emp_id)
        if args.json:
            print(format_json(info))
            return 0
        print(bold(f"\n=== Calculated Overtime Hours ({info.get('ot_date', args.date)}) ==="))
        print(f"Detected Type: {cyan(str(info.get('detected_type', '--')))}")
        print(f"OT Hours:      {bold(str(info.get('ot_hours', 0.0)))}")
        return 0

    def _ot_submit(args: argparse.Namespace) -> int:
        client = get_client(args)
        dry = bool(getattr(args, "dry_run", False))
        ok, msg, rid, payload = submit_overtime_request(
            client,
            ot_date=args.date,
            title=args.title,
            description=args.description or args.title,
            overtime_type=args.type,
            hours=args.hours,
            is_prior=bool(args.prior),
            send_email=not args.no_email,
            dry_run=dry,
        )
        return print_action_result(
            args.json,
            {"ok": ok, "dry_run": dry, "request_id": rid, "message": msg, "payload": payload},
            f"Overtime request processed (ID: {rid or '--'}): {msg}",
            f"Failed to submit overtime request: {msg}",
        )

    def _ot_cancel(args: argparse.Namespace) -> int:
        client = get_client(args)
        dry = bool(getattr(args, "dry_run", False))
        ok, msg = cancel_payroll_request(
            client,
            args.request_id,
            payroll_route_type_id=3,
            route_type_name="Overtime Request",
            comments=args.reason,
            dry_run=dry,
        )
        return print_action_result(args.json, {"ok": ok, "dry_run": dry, "request_id": args.request_id, "message": msg}, msg, msg)

    def _ot_route(args: argparse.Namespace) -> int:
        client = get_client(args)
        steps = get_payroll_approval_route(client, args.request_id, payroll_route_type_id=3)
        return print_approval_route(f"Overtime Request #{args.request_id}", steps, args.json)

    _, sub_ot = add_group("overtime", "Overtime hours check, submission, listing, and cancellation")
    p_ot_list = add_leaf(sub_ot, "list", "List submitted overtime requests")
    p_ot_list.add_argument("--page", type=int, default=1)
    p_ot_list.add_argument("--page-size", type=int, default=50)
    p_ot_list.add_argument("--emp-id", type=int, default=None, help="Filter by employee ID (0=all)")
    p_ot_list.add_argument("--status", type=int, default=0, help="Approval status filter")
    p_ot_list.add_argument("--title", default="")
    p_ot_list.add_argument("--year", type=int, default=0)
    p_ot_list.add_argument("--month", type=int, default=0)
    p_ot_list.add_argument("--from", dest="from_date", default="")
    p_ot_list.add_argument("--to", dest="to_date", default="")
    p_ot_list.set_defaults(func=_ot_list)

    p_ot_hrs = add_leaf(sub_ot, "hours", "Check auto-calculated overtime hours and type for a date")
    p_ot_hrs.add_argument("--date", required=True, help="Date (YYYY-MM-DD or DD/Mon/YYYY)")
    p_ot_hrs.add_argument("--emp-id", type=int, default=None)
    p_ot_hrs.set_defaults(func=_ot_hours)

    p_ot_sub = add_leaf(sub_ot, "submit", "Submit an overtime request (auto-detects type & hours if omitted)")
    p_ot_sub.add_argument("--date", required=True, help="Work date (YYYY-MM-DD or DD/Mon/YYYY)")
    p_ot_sub.add_argument("--title", required=True, help="Request title")
    p_ot_sub.add_argument("--description", default="", help="Detailed description (defaults to title)")
    p_ot_sub.add_argument("--type", choices=["weekday", "holiday", "gazetted", "special"], default=None, help="Override detected OT type")
    p_ot_sub.add_argument("--hours", type=float, default=None, help="Override calculated OT hours")
    p_ot_sub.add_argument("--prior", action="store_true", help="Mark as prior overtime request")
    p_ot_sub.add_argument("--no-email", action="store_true", help="Skip SendEmail notification")
    p_ot_sub.add_argument("--dry-run", action="store_true", help="Preview without submitting")
    p_ot_sub.set_defaults(func=_ot_submit)

    p_ot_can = add_leaf(sub_ot, "cancel", "Cancel a submitted overtime request")
    p_ot_can.add_argument("request_id", type=int)
    p_ot_can.add_argument("--reason", default="Cancelled by user")
    p_ot_can.add_argument("--dry-run", action="store_true")
    p_ot_can.set_defaults(func=_ot_cancel)

    p_ot_rt = add_leaf(sub_ot, "route", "View approval route for an overtime request")
    p_ot_rt.add_argument("request_id", type=int)
    p_ot_rt.set_defaults(func=_ot_route)

    # ------------------------------------------------------------------
    # PAYROLL REQUEST EXTENSIONS (Advance Salary, Loan, Loan Adjustment)
    # ------------------------------------------------------------------
    def _adv_list(args: argparse.Namespace) -> int:
        client = get_client(args)
        rows = list_advance_salary_requests(client, page=args.page, page_size=args.page_size, employee_id=args.emp_id)
        return _print_dict_rows(rows, args.json, "No advance salary requests found.")

    def _adv_hist(args: argparse.Namespace) -> int:
        client = get_client(args)
        print(format_json(get_advance_salary_history(client, employee_id=args.emp_id)))
        return 0

    def _adv_sub(args: argparse.Namespace) -> int:
        client = get_client(args)
        dry = bool(getattr(args, "dry_run", False))
        ok, msg, rid = submit_advance_salary_request(
            client,
            name=args.title,
            amount=args.amount,
            request_date=args.date,
            description=args.description,
            dry_run=dry,
        )
        return print_action_result(args.json, {"ok": ok, "dry_run": dry, "request_id": rid, "message": msg}, msg, msg)

    def _loan_list(args: argparse.Namespace) -> int:
        client = get_client(args)
        rows = list_loan_requests(client, page=args.page, page_size=args.page_size, employee_id=args.emp_id)
        return _print_dict_rows(rows, args.json, "No loan requests found.")

    def _loan_bal(args: argparse.Namespace) -> int:
        client = get_client(args)
        print(format_json(get_loan_balance(client, employee_id=args.emp_id)))
        return 0

    def _loan_sub(args: argparse.Namespace) -> int:
        client = get_client(args)
        dry = bool(getattr(args, "dry_run", False))
        ok, msg, rid = submit_loan_request(
            client,
            title=args.title,
            amount=args.amount,
            installments=args.installments,
            loan_type_id=args.loan_type_id,
            loan_date=args.date,
            description=args.description,
            dry_run=dry,
        )
        return print_action_result(args.json, {"ok": ok, "dry_run": dry, "request_id": rid, "message": msg}, msg, msg)

    def _loan_adj(args: argparse.Namespace) -> int:
        client = get_client(args)
        rows = list_loan_adjustments(client, page=args.page, page_size=args.page_size, employee_id=args.emp_id)
        return _print_dict_rows(rows, args.json, "No loan adjustment requests found.")

    def _pay_cancel(args: argparse.Namespace) -> int:
        client = get_client(args)
        dry = bool(getattr(args, "dry_run", False))
        ok, msg = cancel_payroll_request(
            client,
            args.request_id,
            payroll_route_type_id=args.route_type_id,
            route_type_name=args.route_type_name,
            comments=args.reason,
            dry_run=dry,
        )
        return print_action_result(args.json, {"ok": ok, "dry_run": dry, "request_id": args.request_id, "message": msg}, msg, msg)

    def _pay_route(args: argparse.Namespace) -> int:
        client = get_client(args)
        steps = get_payroll_approval_route(client, args.request_id, payroll_route_type_id=args.route_type_id)
        return print_approval_route(f"Payroll Request #{args.request_id}", steps, args.json)

    for name, fn, help_txt in (
        ("advance-list", _adv_list, "List advance salary requests"),
        ("loan-list", _loan_list, "List loan requests"),
        ("loan-adjustments", _loan_adj, "List loan adjustment requests"),
    ):
        p = add_leaf(sub_pay, name, help_txt)
        p.add_argument("--page", type=int, default=1)
        p.add_argument("--page-size", type=int, default=30)
        p.add_argument("--emp-id", type=int, default=None)
        p.set_defaults(func=fn)

    p_ah = add_leaf(sub_pay, "advance-history", "Fetch advance salary history")
    p_ah.add_argument("--emp-id", type=int, default=None)
    p_ah.set_defaults(func=_adv_hist)

    p_as = add_leaf(sub_pay, "advance-submit", "Submit an advance salary request")
    p_as.add_argument("--title", required=True)
    p_as.add_argument("--amount", type=float, required=True)
    p_as.add_argument("--date", default=None)
    p_as.add_argument("--description", default="")
    p_as.add_argument("--dry-run", action="store_true")
    p_as.set_defaults(func=_adv_sub)

    p_lb = add_leaf(sub_pay, "loan-balance", "Fetch current loan balance")
    p_lb.add_argument("--emp-id", type=int, default=None)
    p_lb.set_defaults(func=_loan_bal)

    p_ls = add_leaf(sub_pay, "loan-submit", "Submit a loan request")
    p_ls.add_argument("--title", required=True)
    p_ls.add_argument("--amount", type=float, required=True)
    p_ls.add_argument("--installments", type=int, required=True)
    p_ls.add_argument("--loan-type-id", type=int, required=True)
    p_ls.add_argument("--date", default=None)
    p_ls.add_argument("--description", default="")
    p_ls.add_argument("--dry-run", action="store_true")
    p_ls.set_defaults(func=_loan_sub)

    p_pc = add_leaf(sub_pay, "cancel", "Cancel a payroll request (overtime, advance salary, loan)")
    p_pc.add_argument("request_id", type=int)
    p_pc.add_argument("--route-type-id", type=int, default=3, help="1=AdvanceSalary, 2=Loan, 3=Overtime")
    p_pc.add_argument("--route-type-name", default="Overtime Request")
    p_pc.add_argument("--reason", default="Cancelled by user")
    p_pc.add_argument("--dry-run", action="store_true")
    p_pc.set_defaults(func=_pay_cancel)

    p_pr = add_leaf(sub_pay, "route", "View approval route for a payroll request")
    p_pr.add_argument("request_id", type=int)
    p_pr.add_argument("--route-type-id", type=int, default=3, help="1=AdvanceSalary, 2=Loan, 3=Overtime")
    p_pr.set_defaults(func=_pay_route)

    # ------------------------------------------------------------------
    # ATTENDANCE SUB-DOMAINS (Exemption, Shift, Remote Work Requests)
    # ------------------------------------------------------------------
    p_ex_l = add_leaf(sub_att, "exemption-list", "List attendance exemption requests")
    p_ex_l.add_argument("--page", type=int, default=1)
    p_ex_l.add_argument("--page-size", type=int, default=30)
    p_ex_l.set_defaults(func=lambda a: _print_dict_rows(list_exemption_requests(get_client(a), page=a.page, page_size=a.page_size), a.json, "No exemption requests found."))

    p_ex_s = add_leaf(sub_att, "exemption-submit", "Submit an attendance exemption request")
    p_ex_s.add_argument("--date", required=True)
    p_ex_s.add_argument("--reason", required=True)
    p_ex_s.add_argument("--flag-id", type=int, default=0)
    p_ex_s.add_argument("--reason-type-id", type=int, default=0)
    p_ex_s.add_argument("--dry-run", action="store_true")
    p_ex_s.set_defaults(
        func=lambda a: (
            lambda ok, msg, rid: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "request_id": rid, "message": msg}, msg, msg)
        )(*submit_exemption_request(get_client(a), a.date, a.reason, a.flag_id, a.reason_type_id, dry_run=a.dry_run))
    )

    p_ex_c = add_leaf(sub_att, "exemption-cancel", "Cancel an attendance exemption request")
    p_ex_c.add_argument("request_id", type=int)
    p_ex_c.add_argument("--reason", default="Cancelled by user")
    p_ex_c.add_argument("--dry-run", action="store_true")
    p_ex_c.set_defaults(
        func=lambda a: (
            lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "request_id": a.request_id, "message": msg}, msg, msg)
        )(*cancel_exemption_request(get_client(a), a.request_id, comments=a.reason, dry_run=a.dry_run))
    )

    p_ex_r = add_leaf(sub_att, "exemption-route", "View approval route for an exemption request")
    p_ex_r.add_argument("request_id", type=int)
    p_ex_r.set_defaults(func=lambda a: print_approval_route(f"Exemption #{a.request_id}", get_exemption_approval_route(get_client(a), a.request_id), a.json))

    p_sh_l = add_leaf(sub_att, "shift-list", "List shift change requests")
    p_sh_l.add_argument("--page", type=int, default=1)
    p_sh_l.add_argument("--page-size", type=int, default=30)
    p_sh_l.set_defaults(func=lambda a: _print_dict_rows(list_shift_requests(get_client(a), page=a.page, page_size=a.page_size), a.json, "No shift requests found."))

    p_sh_cur = add_leaf(sub_att, "shift-current", "Fetch employee current shift assignment")
    p_sh_cur.add_argument("--emp-id", type=int, default=None)
    p_sh_cur.set_defaults(func=lambda a: (print(format_json(get_current_shift(get_client(a), a.emp_id))), 0)[1])

    p_sh_c = add_leaf(sub_att, "shift-cancel", "Cancel a shift request")
    p_sh_c.add_argument("request_id", type=int)
    p_sh_c.add_argument("--reason", default="Cancelled by user")
    p_sh_c.add_argument("--dry-run", action="store_true")
    p_sh_c.set_defaults(
        func=lambda a: (
            lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "request_id": a.request_id, "message": msg}, msg, msg)
        )(*cancel_shift_request(get_client(a), a.request_id, comments=a.reason, dry_run=a.dry_run))
    )

    p_sh_r = add_leaf(sub_att, "shift-route", "View approval route for a shift request")
    p_sh_r.add_argument("request_id", type=int)
    p_sh_r.set_defaults(func=lambda a: print_approval_route(f"Shift #{a.request_id}", get_shift_approval_route(get_client(a), a.request_id), a.json))

    p_rw_l = add_leaf(sub_att, "remote-list", "List submitted remote work requests")
    p_rw_l.add_argument("--page", type=int, default=1)
    p_rw_l.add_argument("--page-size", type=int, default=30)
    p_rw_l.set_defaults(func=lambda a: _print_dict_rows(list_remote_work_requests(get_client(a), page=a.page, page_size=a.page_size), a.json, "No remote work requests found."))

    p_rw_c = add_leaf(sub_att, "remote-cancel", "Cancel a remote work request")
    p_rw_c.add_argument("request_id", type=int)
    p_rw_c.add_argument("--reason", default="Cancelled by user")
    p_rw_c.add_argument("--dry-run", action="store_true")
    p_rw_c.set_defaults(
        func=lambda a: (
            lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "request_id": a.request_id, "message": msg}, msg, msg)
        )(*cancel_remote_work_request(get_client(a), a.request_id, comments=a.reason, dry_run=a.dry_run))
    )

    p_rw_r = add_leaf(sub_att, "remote-route", "View approval route for a remote work request")
    p_rw_r.add_argument("request_id", type=int)
    p_rw_r.set_defaults(func=lambda a: print_approval_route(f"Remote Work #{a.request_id}", get_remote_work_approval_route(get_client(a), a.request_id), a.json))

    # ------------------------------------------------------------------
    # DASHBOARD SUBCOMMANDS (All EssDashboard panels)
    # ------------------------------------------------------------------
    sub_dash = p_dash.add_subparsers(dest="dashboard_action")

    def _dash_catalog(args: argparse.Namespace) -> int:
        cat = list_dashboard_panels()
        if args.json:
            print(format_json(cat))
            return 0
        print(bold(f"\n=== FlowHCM Dashboard Panels ({len(cat)}) ===\n"))
        rows = [[cyan(k), v["category"], v["method"], v["description"]] for k, v in sorted(cat.items())]
        print(format_table(["Panel", "Category", "Method", "Description"], rows))
        return 0

    def _dash_panel_args(args: argparse.Namespace) -> Dict[str, Any]:
        return {
            "date": getattr(args, "date", None),
            "from_date": getattr(args, "from_date", None),
            "to_date": getattr(args, "to_date", None),
            "month": getattr(args, "month", 0) or 0,
            "year": getattr(args, "year", 0) or 0,
            "department_id": getattr(args, "department_id", 0) or 0,
            "sub_department_id": getattr(args, "sub_department_id", 0) or 0,
            "station_id": getattr(args, "station_id", 0) or 0,
            "employee_id": getattr(args, "emp_id", 0) or 0,
            "page": getattr(args, "page", 1) or 1,
        }

    def _add_dash_filter_args(parser: argparse.ArgumentParser) -> None:
        parser.add_argument("--date", default=None, help="Date filter (YYYY-MM-DD)")
        parser.add_argument("--from", dest="from_date", default=None, help="From date (YYYY-MM-DD)")
        parser.add_argument("--to", dest="to_date", default=None, help="To date (YYYY-MM-DD)")
        parser.add_argument("--month", type=int, default=0)
        parser.add_argument("--year", type=int, default=0)
        parser.add_argument("--department-id", type=int, default=0)
        parser.add_argument("--sub-department-id", type=int, default=0)
        parser.add_argument("--station-id", type=int, default=0)
        parser.add_argument("--emp-id", type=int, default=0)
        parser.add_argument("--page", type=int, default=1)

    add_leaf(sub_dash, "catalog", "List all 50+ supported ESS & company dashboard panels").set_defaults(func=_dash_catalog)
    add_leaf(sub_dash, "overview", "Default ESS portal dashboard overview").set_defaults(func=handle_dashboard_overview)

    p_dp = add_leaf(sub_dash, "panel", "Query any dashboard panel by slug (see `flowhcm dashboard catalog`)")
    p_dp.add_argument("name", help="Panel slug")
    _add_dash_filter_args(p_dp)
    p_dp.set_defaults(func=lambda a: (print(format_json(fetch_dashboard_panel(get_client(a), a.name, **_dash_panel_args(a)))), 0)[1])

    for panel_slug in (
        "requests",
        "approvals",
        "missing-entries",
        "absent",
        "leave-summary",
        "attendance-summary",
        "attendance-trend",
        "leave-trend",
        "reminders",
        "last-sync",
        "company-attendance",
        "quick-view",
        "company-missing",
        "company-absent",
        "company-activity",
        "station-dept-attendance",
        "employee-matrices",
        "employee-trends",
        "training",
        "birthdays",
    ):
        p_leaf = add_leaf(sub_dash, panel_slug, DASHBOARD_PANELS[panel_slug]["description"])
        _add_dash_filter_args(p_leaf)
        p_leaf.set_defaults(
            func=lambda a, _slug=panel_slug: (print(format_json(fetch_dashboard_panel(get_client(a), _slug, **_dash_panel_args(a)))), 0)[1]
        )

    p_dh = add_leaf(sub_dash, "helpdesk", "HelpDesk dashboard analytics and breakdowns")
    p_dh.add_argument(
        "--breakdown",
        choices=["overview", "station", "department", "subdept", "group", "category", "type", "agent"],
        default="overview",
    )
    _add_dash_filter_args(p_dh)
    p_dh.set_defaults(func=lambda a: (print(format_json(get_helpdesk_dashboard(get_client(a), breakdown=a.breakdown, **_dash_panel_args(a)))), 0)[1])

    p_dr = add_leaf(sub_dash, "recruitment", "Aggregated recruitment dashboard (job requests, hiring, posts, interviews)")
    _add_dash_filter_args(p_dr)
    p_dr.set_defaults(func=lambda a: (print(format_json(get_recruitment_dashboard(get_client(a), **_dash_panel_args(a)))), 0)[1])

    p_dps = add_leaf(sub_dash, "payroll-stats", "Aggregated payroll analytics (station/dept/designation spend & brackets)")
    _add_dash_filter_args(p_dps)
    p_dps.set_defaults(func=lambda a: (print(format_json(get_payroll_stats_dashboard(get_client(a), **_dash_panel_args(a)))), 0)[1])

    # ------------------------------------------------------------------
    # ADMIN GROUP
    # ------------------------------------------------------------------
    _, sub_adm = add_group("admin", "Admin & HR directory, holidays, closing periods, system logs, and HR actions")

    p_adm_emps = add_leaf(sub_adm, "employees", "List company employees via Employee/FillGrid")
    p_adm_emps.add_argument("--page", type=int, default=1)
    p_adm_emps.add_argument("--page-size", type=int, default=30)
    p_adm_emps.add_argument("--name", default="")
    p_adm_emps.add_argument("--code", default="")
    p_adm_emps.add_argument("--department-id", type=int, default=0)
    p_adm_emps.add_argument("--station-id", type=int, default=0)
    p_adm_emps.set_defaults(
        func=lambda a: _print_dict_rows(
            list_employees(
                get_client(a),
                page=a.page,
                page_size=a.page_size,
                name=a.name,
                code=a.code,
                department_id=a.department_id,
                station_id=a.station_id,
            ),
            a.json,
            "No employees found.",
        )
    )

    p_adm_emp = add_leaf(sub_adm, "employee", "Inspect detailed record for a specific employee ID")
    p_adm_emp.add_argument("emp_id", type=int)
    p_adm_emp.set_defaults(func=lambda a: (print(format_json(get_employee_detail(get_client(a), a.emp_id))), 0)[1])

    p_adm_unblk = add_leaf(sub_adm, "unblock-user", "Unblock a locked-out employee account")
    p_adm_unblk.add_argument("emp_id", type=int)
    p_adm_unblk.add_argument("--dry-run", action="store_true")
    p_adm_unblk.set_defaults(
        func=lambda a: (
            lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "employee_id": a.emp_id, "message": msg}, msg, msg)
        )(*unblock_user(get_client(a), a.emp_id, dry_run=a.dry_run))
    )

    p_adm_dept = add_leaf(sub_adm, "departments", "List company departments")
    p_adm_dept.add_argument("--name", default="")
    p_adm_dept.add_argument("--page", type=int, default=1)
    p_adm_dept.add_argument("--page-size", type=int, default=50)
    p_adm_dept.set_defaults(func=lambda a: _print_dict_rows(list_departments(get_client(a), name=a.name, page=a.page, page_size=a.page_size), a.json, "No departments found."))

    p_adm_hol = add_leaf(sub_adm, "holidays", "List company off-day / holiday definitions")
    p_adm_hol.add_argument("--year", type=int, default=0)
    p_adm_hol.add_argument("--month", type=int, default=0)
    p_adm_hol.add_argument("--name", default="")
    p_adm_hol.set_defaults(func=lambda a: _print_dict_rows(list_holidays(get_client(a), year=a.year, month=a.month, name=a.name), a.json, "No holidays found."))

    p_adm_ghol = add_leaf(sub_adm, "gazetted-holidays", "List gazetted public holidays")
    p_adm_ghol.add_argument("--year", type=int, default=0)
    p_adm_ghol.add_argument("--month", type=int, default=0)
    p_adm_ghol.add_argument("--name", default="")
    p_adm_ghol.set_defaults(func=lambda a: _print_dict_rows(list_gazetted_holidays(get_client(a), year=a.year, month=a.month, name=a.name), a.json, "No gazetted holidays found."))

    p_adm_logs = add_leaf(sub_adm, "logs", "Query FlowHCM system logs (login, data, exception)")
    p_adm_logs.add_argument("--type", choices=["login", "data", "exception"], default="login")
    p_adm_logs.add_argument("--page", type=int, default=1)
    p_adm_logs.add_argument("--page-size", type=int, default=30)
    p_adm_logs.add_argument("--from", dest="from_date", default="")
    p_adm_logs.add_argument("--to", dest="to_date", default="")
    p_adm_logs.add_argument("--emp-id", type=int, default=0)
    p_adm_logs.set_defaults(
        func=lambda a: _print_dict_rows(
            list_system_logs(get_client(a), log_type=a.type, page=a.page, page_size=a.page_size, start_date=a.from_date, end_date=a.to_date, employee_id=a.emp_id),
            a.json,
            "No system logs found.",
        )
    )

    p_adm_dc = add_leaf(sub_adm, "day-close", "List day-close records")
    p_adm_dc.add_argument("--page", type=int, default=1)
    p_adm_dc.add_argument("--page-size", type=int, default=30)
    p_adm_dc.set_defaults(func=lambda a: _print_dict_rows(list_day_close(get_client(a), page=a.page, page_size=a.page_size), a.json, "No day-close records found."))

    p_adm_mc = add_leaf(sub_adm, "month-close", "List month-close records")
    p_adm_mc.add_argument("--year", type=int, default=0)
    p_adm_mc.add_argument("--month", type=int, default=0)
    p_adm_mc.set_defaults(func=lambda a: _print_dict_rows(list_month_close(get_client(a), year=a.year, month=a.month), a.json, "No month-close records found."))

    p_adm_ac = add_leaf(sub_adm, "attendance-close", "List attendance-close records")
    p_adm_ac.add_argument("--year", type=int, default=0)
    p_adm_ac.add_argument("--month", type=int, default=0)
    p_adm_ac.set_defaults(func=lambda a: _print_dict_rows(list_attendance_close(get_client(a), year=a.year, month=a.month), a.json, "No attendance-close records found."))

    p_adm_am = add_leaf(sub_adm, "amend-attendance", "List attendance register rows for amendment")
    p_adm_am.add_argument("--from", dest="from_date", default=None)
    p_adm_am.add_argument("--to", dest="to_date", default=None)
    p_adm_am.add_argument("--emp-ids", default=None)
    p_adm_am.set_defaults(func=lambda a: _print_dict_rows(list_amend_attendance(get_client(a), from_date=a.from_date, to_date=a.to_date, employee_ids=a.emp_ids), a.json, "No attendance amendment rows found."))

    p_adm_sme = add_leaf(sub_adm, "send-missing-email", "Send missing-attendance reminder email to an employee")
    p_adm_sme.add_argument("--email", required=True)
    p_adm_sme.add_argument("--name", required=True)
    p_adm_sme.add_argument("--date", required=True)
    p_adm_sme.add_argument("--attendance-id", type=int, default=0)
    p_adm_sme.add_argument("--dry-run", action="store_true")
    p_adm_sme.set_defaults(
        func=lambda a: (
            lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "message": msg}, msg, msg)
        )(*send_missing_attendance_email(get_client(a), a.email, a.name, a.date, attendance_id=a.attendance_id, dry_run=a.dry_run))
    )

    p_adm_sae = add_leaf(sub_adm, "send-absent-email", "Send absent-days reminder email to an employee")
    p_adm_sae.add_argument("--email", required=True)
    p_adm_sae.add_argument("--name", required=True)
    p_adm_sae.add_argument("--date", required=True)
    p_adm_sae.add_argument("--dry-run", action="store_true")
    p_adm_sae.set_defaults(
        func=lambda a: (
            lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "message": msg}, msg, msg)
        )(*send_absent_days_email(get_client(a), a.email, a.name, a.date, dry_run=a.dry_run))
    )

    p_adm_lq = add_leaf(sub_adm, "leave-quota-update", "Trigger leave quota update for a year")
    p_adm_lq.add_argument("--year-id", type=int, required=True)
    p_adm_lq.add_argument("--emp-ids", default="")
    p_adm_lq.add_argument("--dry-run", action="store_true")
    p_adm_lq.set_defaults(
        func=lambda a: (
            lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "message": msg}, msg, msg)
        )(*update_leave_quota(get_client(a), a.year_id, employee_ids=a.emp_ids, dry_run=a.dry_run))
    )

"""CLI handlers and registration for `payroll` and `overtime` command groups."""

from __future__ import annotations

import argparse
import sys
from datetime import datetime
from typing import Any

from flowhcm.cli_app.common import print_action_result, print_approval_route, print_dict_rows, resolve_client
from flowhcm.formatters import bold, cyan, dim, format_error_json, format_json, format_table, green, red, yellow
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


def handle_payroll_list(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    records = get_payslip_records(client)
    if args.json:
        print(format_json([r.raw_data for r in records]))
        return 0
    if not records:
        print(dim("No payslip records found."))
        return 0
    print(bold(f"\n=== Monthly Payslips ({client.auth.employee_name}) ===\n"))
    rows = [[f"{r.month} {r.year}", r.month, r.year, yellow("⏳ Processing") if r.expected else green("✓ Available"), "🔒 Yes" if r.password_protected else "No"] for r in records]
    print(format_table(["Period", "Month", "Year", "Status", "Protected"], rows, ["left", "left", "center", "center", "center"]))
    return 0


def handle_payroll_link(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    year = args.year or datetime.now().year
    url = build_payslip_viewer_url(client, args.month, year, args.password or "")
    if not url:
        if args.json:
            print(format_error_json(f"No payslip found for {args.month} {year}.", "not_found"), file=sys.stderr)
            return 1
        print(red(f"Error: No payslip found for {args.month} {year}.", stream=sys.stderr), file=sys.stderr)
        return 1
    if args.json:
        print(format_json({"month": args.month, "year": year, "url": url}))
        return 0
    print(bold(f"\n=== Payslip Viewer URL: {args.month} {year} ==="))
    print(cyan(url))
    return 0


def handle_payroll_analytics(args: argparse.Namespace, mode: str) -> int:
    client = resolve_client(args)
    dispatch = {
        "summary": lambda: get_monthly_salary_summary(client),
        "breakdown": lambda: get_salary_breakdown(client, month=getattr(args, "month", 0) or 0, year=getattr(args, "year", 0) or 0),
        "yearly": lambda: get_yearly_salary(client),
        "history": lambda: get_salary_history(client, page_size=getattr(args, "page_size", 20) or 20),
        "trends": lambda: get_payroll_trend(client),
    }
    print(format_json(dispatch[mode]()))
    return 0


def handle_overtime_list(args: argparse.Namespace) -> int:
    client = resolve_client(args)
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
    return print_dict_rows(
        rows,
        args.json,
        "No overtime requests found.",
        ["pkOvertimeRequestId", "timeline", "title", "WeekdayOvertimeHours", "HolidayOvertimeHours", "GazzettedHolidayOvertimeHours", "approvalStatusName", "description"],
    )


def handle_overtime_submit(args: argparse.Namespace) -> int:
    client = resolve_client(args)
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
    return print_action_result(args.json, {"ok": ok, "dry_run": dry, "request_id": rid, "message": msg, "payload": payload}, f"Overtime request processed (ID: {rid or '--'}): {msg}", f"Failed to submit overtime request: {msg}")


def register_payroll_and_overtime(add_group: Any, add_leaf: Any) -> None:
    """Register `payroll` and `overtime` command groups."""
    _, sub_pay = add_group("payroll", "Payslips, salary analytics, advance salary, loans, and payroll requests")
    add_leaf(sub_pay, "list", "List available monthly payslips").set_defaults(func=handle_payroll_list)

    p_link = add_leaf(sub_pay, "link", "Generate web viewer link for a specific month's payslip")
    p_link.add_argument("--month", required=True)
    p_link.add_argument("--year", type=int)
    p_link.add_argument("--password")
    p_link.set_defaults(func=handle_payroll_link)

    p_dl = add_leaf(sub_pay, "download", "Download monthly payslip as a PDF file")
    p_dl.add_argument("--month", required=True)
    p_dl.add_argument("--year", type=int)
    p_dl.add_argument("--out")
    p_dl.add_argument("--password")
    p_dl.add_argument("--pdf-password")
    p_dl.set_defaults(func=lambda a: (lambda yr: (lambda w, sz: print_action_result(a.json, {"ok": True, "month": a.month, "year": yr, "path": str(w), "bytes": sz}, f"Downloaded payslip PDF to {w} ({sz} bytes)", "Download failed"))(*download_payslip_pdf(resolve_client(a), month=a.month, year=yr, out_path=a.out, password=a.password or "", pdf_password=a.pdf_password or "")))(a.year or datetime.now().year))

    p_tax = add_leaf(sub_pay, "tax-cert", "Download annual tax certificate PDF")
    p_tax.add_argument("--fiscal-year-id", type=int, default=0)
    p_tax.add_argument("--fiscal-year", default="")
    p_tax.add_argument("--out")
    p_tax.set_defaults(func=lambda a: (lambda w, sz: print_action_result(a.json, {"ok": True, "path": str(w), "bytes": sz}, f"Downloaded tax certificate PDF to {w} ({sz} bytes)", "Download failed"))(*download_tax_certificate(resolve_client(a), fiscal_year_id=a.fiscal_year_id or 0, fiscal_year=a.fiscal_year or "", out_path=a.out)))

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

    for leaf, fn, msg in (
        ("advance-list", lambda a: print_dict_rows(list_advance_salary_requests(resolve_client(a), page=a.page, page_size=a.page_size, employee_id=a.emp_id), a.json, "No advance salary requests found."), "List advance salary requests"),
        ("loan-list", lambda a: print_dict_rows(list_loan_requests(resolve_client(a), page=a.page, page_size=a.page_size, employee_id=a.emp_id), a.json, "No loan requests found."), "List loan requests"),
        ("loan-adjustments", lambda a: print_dict_rows(list_loan_adjustments(resolve_client(a), page=a.page, page_size=a.page_size, employee_id=a.emp_id), a.json, "No loan adjustment requests found."), "List loan adjustment requests"),
    ):
        p = add_leaf(sub_pay, leaf, msg)
        p.add_argument("--page", type=int, default=1)
        p.add_argument("--page-size", type=int, default=30)
        p.add_argument("--emp-id", type=int, default=None)
        p.set_defaults(func=fn)

    p_ah = add_leaf(sub_pay, "advance-history", "Fetch advance salary history")
    p_ah.add_argument("--emp-id", type=int, default=None)
    p_ah.set_defaults(func=lambda a: (print(format_json(get_advance_salary_history(resolve_client(a), employee_id=a.emp_id))), 0)[1])

    p_as = add_leaf(sub_pay, "advance-submit", "Submit an advance salary request")
    p_as.add_argument("--title", required=True)
    p_as.add_argument("--amount", type=float, required=True)
    p_as.add_argument("--date", default=None)
    p_as.add_argument("--description", default="")
    p_as.add_argument("--dry-run", action="store_true")
    p_as.set_defaults(func=lambda a: (lambda ok, msg, rid: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "request_id": rid, "message": msg}, msg, msg))(*submit_advance_salary_request(resolve_client(a), name=a.title, amount=a.amount, request_date=a.date, description=a.description, dry_run=a.dry_run)))

    p_lb = add_leaf(sub_pay, "loan-balance", "Fetch current loan balance")
    p_lb.add_argument("--emp-id", type=int, default=None)
    p_lb.set_defaults(func=lambda a: (print(format_json(get_loan_balance(resolve_client(a), employee_id=a.emp_id))), 0)[1])

    p_ls = add_leaf(sub_pay, "loan-submit", "Submit a loan request")
    p_ls.add_argument("--title", required=True)
    p_ls.add_argument("--amount", type=float, required=True)
    p_ls.add_argument("--installments", type=int, required=True)
    p_ls.add_argument("--loan-type-id", type=int, required=True)
    p_ls.add_argument("--date", default=None)
    p_ls.add_argument("--description", default="")
    p_ls.add_argument("--dry-run", action="store_true")
    p_ls.set_defaults(func=lambda a: (lambda ok, msg, rid: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "request_id": rid, "message": msg}, msg, msg))(*submit_loan_request(resolve_client(a), title=a.title, amount=a.amount, installments=a.installments, loan_type_id=a.loan_type_id, loan_date=a.date, description=a.description, dry_run=a.dry_run)))

    p_pc = add_leaf(sub_pay, "cancel", "Cancel a payroll request (overtime, advance salary, loan)")
    p_pc.add_argument("request_id", type=int)
    p_pc.add_argument("--route-type-id", type=int, default=3)
    p_pc.add_argument("--route-type-name", default="Overtime Request")
    p_pc.add_argument("--reason", default="Cancelled by user")
    p_pc.add_argument("--dry-run", action="store_true")
    p_pc.set_defaults(func=lambda a: (lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "request_id": a.request_id, "message": msg}, msg, msg))(*cancel_payroll_request(resolve_client(a), a.request_id, payroll_route_type_id=a.route_type_id, route_type_name=a.route_type_name, comments=a.reason, dry_run=a.dry_run)))

    p_pr = add_leaf(sub_pay, "route", "View approval route for a payroll request")
    p_pr.add_argument("request_id", type=int)
    p_pr.add_argument("--route-type-id", type=int, default=3)
    p_pr.set_defaults(func=lambda a: print_approval_route(f"Payroll Request #{a.request_id}", get_payroll_approval_route(resolve_client(a), a.request_id, payroll_route_type_id=a.route_type_id), a.json))

    # OVERTIME GROUP
    _, sub_ot = add_group("overtime", "Overtime hours check, submission, listing, and cancellation")
    p_ot_list = add_leaf(sub_ot, "list", "List submitted overtime requests")
    p_ot_list.add_argument("--page", type=int, default=1)
    p_ot_list.add_argument("--page-size", type=int, default=50)
    p_ot_list.add_argument("--emp-id", type=int, default=None)
    p_ot_list.add_argument("--status", type=int, default=0)
    p_ot_list.add_argument("--title", default="")
    p_ot_list.add_argument("--year", type=int, default=0)
    p_ot_list.add_argument("--month", type=int, default=0)
    p_ot_list.add_argument("--from", dest="from_date", default="")
    p_ot_list.add_argument("--to", dest="to_date", default="")
    p_ot_list.set_defaults(func=handle_overtime_list)

    p_ot_hrs = add_leaf(sub_ot, "hours", "Check auto-calculated overtime hours and type for a date")
    p_ot_hrs.add_argument("--date", required=True)
    p_ot_hrs.add_argument("--emp-id", type=int, default=None)
    p_ot_hrs.set_defaults(func=lambda a: (lambda info: (print(format_json(info)), 0)[1] if a.json else (print(bold(f"\n=== Calculated Overtime Hours ({info.get('ot_date', a.date)}) ===")), print(f"Detected Type: {cyan(str(info.get('detected_type', '--')))}"), print(f"OT Hours:      {bold(str(info.get('ot_hours', 0.0)))}"))[0] or 0)(get_overtime_hours_data(resolve_client(a), a.date, employee_id=a.emp_id)))

    p_ot_sub = add_leaf(sub_ot, "submit", "Submit an overtime request (auto-detects type & hours if omitted)")
    p_ot_sub.add_argument("--date", required=True)
    p_ot_sub.add_argument("--title", required=True)
    p_ot_sub.add_argument("--description", default="")
    p_ot_sub.add_argument("--type", choices=["weekday", "holiday", "gazetted", "special"], default=None)
    p_ot_sub.add_argument("--hours", type=float, default=None)
    p_ot_sub.add_argument("--prior", action="store_true")
    p_ot_sub.add_argument("--no-email", action="store_true")
    p_ot_sub.add_argument("--dry-run", action="store_true")
    p_ot_sub.set_defaults(func=handle_overtime_submit)

    p_ot_can = add_leaf(sub_ot, "cancel", "Cancel a submitted overtime request")
    p_ot_can.add_argument("request_id", type=int)
    p_ot_can.add_argument("--reason", default="Cancelled by user")
    p_ot_can.add_argument("--dry-run", action="store_true")
    p_ot_can.set_defaults(func=lambda a: (lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "request_id": a.request_id, "message": msg}, msg, msg))(*cancel_payroll_request(resolve_client(a), a.request_id, payroll_route_type_id=3, route_type_name="Overtime Request", comments=a.reason, dry_run=a.dry_run)))

    p_ot_rt = add_leaf(sub_ot, "route", "View approval route for an overtime request")
    p_ot_rt.add_argument("request_id", type=int)
    p_ot_rt.set_defaults(func=lambda a: print_approval_route(f"Overtime Request #{a.request_id}", get_payroll_approval_route(resolve_client(a), a.request_id, payroll_route_type_id=3), a.json))

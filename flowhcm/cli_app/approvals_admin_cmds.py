"""CLI handlers and registration for `approvals` and `admin` command groups."""

from __future__ import annotations

import argparse
from typing import Any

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
    dispatch_approval,
    get_pending_approvals,
    get_pending_attendance_approvals,
    get_pending_expense_approvals,
    get_pending_payroll_approvals,
    get_pending_performance_approvals,
    get_pending_recruitment_approvals,
)
from flowhcm.cli_app.common import confirm_action, print_action_result, print_dict_rows, resolve_client
from flowhcm.formatters import bold, format_json, format_table, green, red


def handle_approvals_list(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    approvals = get_pending_approvals(client)
    if getattr(args, "source", "dashboard") == "grid":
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
    for key, label in (("attendance", "Attendance"), ("leave", "Leave"), ("expense", "Expense"), ("ticket", "Ticket"), ("payroll", "Payroll"), ("performance", "Performance"), ("recruitment", "Recruitment")):
        items = approvals.get(key, [])
        if items:
            print(bold(f"\n{label} Requests ({len(items)}):"))
            print(format_table(["ID", "Employee", "Date", "Details"], [[i.request_id, i.employee_name, i.submission_date, i.details] for i in items]))
    return 0


def handle_approvals_decide(args: argparse.Namespace, action: str) -> int:
    client = resolve_client(args)
    req_type = getattr(args, "type", "leave") or "leave"
    comments = getattr(args, "comments", None) or f"{action} via FlowHCM CLI"
    dry = bool(getattr(args, "dry_run", False))
    ok, msg = dispatch_approval(client, req_type, args.request_id, action=action, comments=comments, dry_run=dry)
    return print_action_result(args.json, {"ok": ok, "dry_run": dry, "type": req_type, "request_id": args.request_id, "action": action, "message": msg}, msg, f"Failed to {action.lower()} request: {msg}")


def handle_approvals_approve_all(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    req_type = args.type.lower()
    dry = bool(getattr(args, "dry_run", False))
    approvals = get_pending_approvals(client)
    items = approvals.get(req_type, [])
    grid_fallback = {
        "attendance": get_pending_attendance_approvals,
        "expense": get_pending_expense_approvals,
        "payroll": get_pending_payroll_approvals,
        "performance": get_pending_performance_approvals,
        "recruitment": get_pending_recruitment_approvals,
    }
    if not items and req_type in grid_fallback:
        items = grid_fallback[req_type](client)
    if not items:
        if args.json:
            print(format_json({"ok": True, "type": req_type, "processed": 0, "results": []}))
            return 0
        print(green(f"✓ No pending {req_type} approvals found."))
        return 0

    rc = confirm_action(args, f"Approve all {len(items)} pending {req_type} request(s)?", "Non-interactive --json batch approve requires -y/--yes or --dry-run.")
    if rc is not None:
        return rc

    comments = args.comments or "Batch approved via FlowHCM CLI"
    results = []
    ok_cnt = fail_cnt = 0
    for item in items:
        ok, msg = dispatch_approval(client, req_type, item.request_id, action="Approved", comments=comments, dry_run=dry)
        results.append({"request_id": item.request_id, "employee": item.employee_name, "ok": ok, "message": msg})
        ok_cnt += int(ok)
        fail_cnt += int(not ok)
        if not args.json:
            print(f"[{item.request_id}] {green('✓') if ok else red('✗')} {item.employee_name}: {msg}")

    if args.json:
        print(format_json({"ok": fail_cnt == 0, "dry_run": dry, "type": req_type, "succeeded": ok_cnt, "failed": fail_cnt, "results": results}))
    return 0 if fail_cnt == 0 else 1


def handle_admin_employees(args: argparse.Namespace) -> int:
    rows = list_employees(
        resolve_client(args),
        page=args.page,
        page_size=args.page_size,
        name=args.name,
        code=args.code,
        department_id=args.department_id,
        station_id=args.station_id,
    )
    return print_dict_rows(rows, args.json, "No employees found.")


def register_approvals_and_admin(add_group: Any, add_leaf: Any) -> None:
    """Register `approvals` and `admin` command groups."""
    _, sub_app = add_group("approvals", "View and action pending managerial approvals across all modules")
    p_app_list = add_leaf(sub_app, "list", "List pending approvals awaiting action")
    p_app_list.add_argument("--source", choices=["dashboard", "grid"], default="dashboard")
    p_app_list.set_defaults(func=handle_approvals_list)

    all_types = ["leave", "attendance", "expense", "training", "employee", "payroll", "performance", "recruitment"]
    for act_name, act_val in (("approve", "Approved"), ("reject", "Rejected")):
        p_ap = add_leaf(sub_app, act_name, f"{act_name.capitalize()} a pending request")
        p_ap.add_argument("request_id", type=int)
        p_ap.add_argument("--type", choices=all_types, default="leave")
        p_ap.add_argument("--comments", default=f"{act_val} via FlowHCM CLI")
        p_ap.add_argument("--dry-run", action="store_true")
        p_ap.set_defaults(func=lambda a, _act=act_val: handle_approvals_decide(a, _act))

    p_app_all = add_leaf(sub_app, "approve-all", "Batch approve all pending requests of a given type")
    p_app_all.add_argument("--type", choices=["leave", "attendance", "expense", "payroll", "performance", "recruitment"], required=True)
    p_app_all.add_argument("--comments", default="Batch approved via FlowHCM CLI")
    p_app_all.add_argument("--dry-run", action="store_true")
    p_app_all.add_argument("--yes", "-y", action="store_true")
    p_app_all.set_defaults(func=handle_approvals_approve_all)

    # ADMIN GROUP
    _, sub_adm = add_group("admin", "Admin & HR directory, holidays, closing periods, system logs, and HR actions")
    p_emps = add_leaf(sub_adm, "employees", "List company employees via Employee/FillGrid")
    p_emps.add_argument("--page", type=int, default=1)
    p_emps.add_argument("--page-size", type=int, default=30)
    p_emps.add_argument("--name", default="")
    p_emps.add_argument("--code", default="")
    p_emps.add_argument("--department-id", type=int, default=0)
    p_emps.add_argument("--station-id", type=int, default=0)
    p_emps.set_defaults(func=handle_admin_employees)

    p_emp = add_leaf(sub_adm, "employee", "Inspect detailed record for a specific employee ID")
    p_emp.add_argument("emp_id", type=int)
    p_emp.set_defaults(func=lambda a: (print(format_json(get_employee_detail(resolve_client(a), a.emp_id))), 0)[1])

    p_unblk = add_leaf(sub_adm, "unblock-user", "Unblock a locked-out employee account")
    p_unblk.add_argument("emp_id", type=int)
    p_unblk.add_argument("--dry-run", action="store_true")
    p_unblk.set_defaults(func=lambda a: (lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "employee_id": a.emp_id, "message": msg}, msg, msg))(*unblock_user(resolve_client(a), a.emp_id, dry_run=a.dry_run)))

    p_dept = add_leaf(sub_adm, "departments", "List company departments")
    p_dept.add_argument("--name", default="")
    p_dept.add_argument("--page", type=int, default=1)
    p_dept.add_argument("--page-size", type=int, default=50)
    p_dept.set_defaults(func=lambda a: print_dict_rows(list_departments(resolve_client(a), name=a.name, page=a.page, page_size=a.page_size), a.json, "No departments found."))

    p_hol = add_leaf(sub_adm, "holidays", "List company off-day / holiday definitions")
    p_hol.add_argument("--year", type=int, default=0)
    p_hol.add_argument("--month", type=int, default=0)
    p_hol.add_argument("--name", default="")
    p_hol.set_defaults(func=lambda a: print_dict_rows(list_holidays(resolve_client(a), year=a.year, month=a.month, name=a.name), a.json, "No holidays found."))

    p_ghol = add_leaf(sub_adm, "gazetted-holidays", "List gazetted public holidays")
    p_ghol.add_argument("--year", type=int, default=0)
    p_ghol.add_argument("--month", type=int, default=0)
    p_ghol.add_argument("--name", default="")
    p_ghol.set_defaults(func=lambda a: print_dict_rows(list_gazetted_holidays(resolve_client(a), year=a.year, month=a.month, name=a.name), a.json, "No gazetted holidays found."))

    p_logs = add_leaf(sub_adm, "logs", "Query FlowHCM system logs (login, data, exception)")
    p_logs.add_argument("--type", choices=["login", "data", "exception"], default="login")
    p_logs.add_argument("--page", type=int, default=1)
    p_logs.add_argument("--page-size", type=int, default=30)
    p_logs.add_argument("--from", dest="from_date", default="")
    p_logs.add_argument("--to", dest="to_date", default="")
    p_logs.add_argument("--emp-id", type=int, default=0)
    p_logs.set_defaults(func=lambda a: print_dict_rows(list_system_logs(resolve_client(a), log_type=a.type, page=a.page, page_size=a.page_size, start_date=a.from_date, end_date=a.to_date, employee_id=a.emp_id), a.json, "No system logs found."))

    p_dc = add_leaf(sub_adm, "day-close", "List day-close records")
    p_dc.add_argument("--page", type=int, default=1)
    p_dc.add_argument("--page-size", type=int, default=30)
    p_dc.set_defaults(func=lambda a: print_dict_rows(list_day_close(resolve_client(a), page=a.page, page_size=a.page_size), a.json, "No day-close records found."))

    p_mc = add_leaf(sub_adm, "month-close", "List month-close records")
    p_mc.add_argument("--year", type=int, default=0)
    p_mc.add_argument("--month", type=int, default=0)
    p_mc.set_defaults(func=lambda a: print_dict_rows(list_month_close(resolve_client(a), year=a.year, month=a.month), a.json, "No month-close records found."))

    p_ac = add_leaf(sub_adm, "attendance-close", "List attendance-close records")
    p_ac.add_argument("--year", type=int, default=0)
    p_ac.add_argument("--month", type=int, default=0)
    p_ac.set_defaults(func=lambda a: print_dict_rows(list_attendance_close(resolve_client(a), year=a.year, month=a.month), a.json, "No attendance-close records found."))

    p_am = add_leaf(sub_adm, "amend-attendance", "List attendance register rows for amendment")
    p_am.add_argument("--from", dest="from_date", default=None)
    p_am.add_argument("--to", dest="to_date", default=None)
    p_am.add_argument("--emp-ids", default=None)
    p_am.set_defaults(func=lambda a: print_dict_rows(list_amend_attendance(resolve_client(a), from_date=a.from_date, to_date=a.to_date, employee_ids=a.emp_ids), a.json, "No attendance amendment rows found."))

    p_sme = add_leaf(sub_adm, "send-missing-email", "Send missing-attendance reminder email to an employee")
    p_sme.add_argument("--email", required=True)
    p_sme.add_argument("--name", required=True)
    p_sme.add_argument("--date", required=True)
    p_sme.add_argument("--attendance-id", type=int, default=0)
    p_sme.add_argument("--dry-run", action="store_true")
    p_sme.set_defaults(func=lambda a: (lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "message": msg}, msg, msg))(*send_missing_attendance_email(resolve_client(a), a.email, a.name, a.date, attendance_id=a.attendance_id, dry_run=a.dry_run)))

    p_sae = add_leaf(sub_adm, "send-absent-email", "Send absent-days reminder email to an employee")
    p_sae.add_argument("--email", required=True)
    p_sae.add_argument("--name", required=True)
    p_sae.add_argument("--date", required=True)
    p_sae.add_argument("--dry-run", action="store_true")
    p_sae.set_defaults(func=lambda a: (lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "message": msg}, msg, msg))(*send_absent_days_email(resolve_client(a), a.email, a.name, a.date, dry_run=a.dry_run)))

    p_lq = add_leaf(sub_adm, "leave-quota-update", "Trigger leave quota recalculation/update for a year")
    p_lq.add_argument("--year-id", type=int, required=True)
    p_lq.add_argument("--emp-ids", default="")
    p_lq.add_argument("--dry-run", action="store_true")
    p_lq.set_defaults(func=lambda a: (lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "message": msg}, msg, msg))(*update_leave_quota(resolve_client(a), a.year_id, employee_ids=a.emp_ids, dry_run=a.dry_run)))

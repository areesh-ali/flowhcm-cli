"""CLI handlers and registration for leave, expense, and helpdesk ticket commands."""

from __future__ import annotations

import argparse
import sys
from datetime import date
from typing import Any

from flowhcm.cli_app.common import confirm_action, print_action_result, print_approval_route, resolve_client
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
from flowhcm.formatters import badge_for_status, bold, cyan, dim, format_error_json, format_json, format_table, green, red, yellow
from flowhcm.ui import render_box_table, render_progress_bar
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
from flowhcm.models import parse_date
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


def handle_leave_balance(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    balances = get_leave_balances(client)
    if args.json:
        print(format_json([b.raw_data for b in balances]))
        return 0
    if not balances:
        print(dim("No leave balance data found."))
        return 0
    rows = [
        [
            b.leave_type_name,
            f"{b.entitled:.1f}",
            f"{b.taken:.1f}",
            f"{b.pending:.1f}",
            green(f"{b.balance:.1f}") if b.balance > 0 else dim(f"{b.balance:.1f}"),
            render_progress_bar(b.balance, max(1.0, float(b.entitled))),
            b.quota_id,
        ]
        for b in balances
    ]
    print(render_box_table(
        ["Leave Type", "Entitled", "Taken", "Pending", "Balance", "Remaining", "Quota ID"],
        rows,
        ["left", "right", "right", "right", "right", "left", "right"],
        title=f"Leave Balances ({client.auth.employee_name})",
    ))
    return 0


def handle_leave_check(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    quota = resolve_leave_quota(client, args.type)
    if not quota:
        print(red(f"Error: Unknown leave type '{args.type}'.", stream=sys.stderr), file=sys.stderr)
        return 1
    res = get_leave_day_count(client, from_date=args.from_date, to_date=args.to_date, leave_type_id=quota.leave_type_id, duration_id=args.duration_id)
    payload = {"leave_type": quota.leave_type_name, "balance": quota.balance, "from_date": args.from_date, "to_date": args.to_date or args.from_date, "club_count": res.club_count, "sandwich_count": res.sandwich_count, "message": res.message}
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


def handle_leave_submit(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    leave_type = args.type.strip()
    from_date_val, to_date_val = args.from_date, args.to_date or args.from_date
    quota = resolve_leave_quota(client, leave_type)
    if not quota:
        avail = ", ".join(q.leave_type_name for q in get_leave_balances(client))
        if args.json:
            print(format_error_json(f"Unknown leave type '{leave_type}'. Available: {avail}", "validation_error"), file=sys.stderr)
            return 1
        print(red(f"Error: Unknown leave type '{leave_type}'. Available types: {avail}", stream=sys.stderr), file=sys.stderr)
        return 1

    if not args.json:
        print(bold("\nSubmitting Leave Request:"))
        print(f"  Leave Category: {cyan(quota.leave_type_name)} (Current Balance: {quota.balance})")
        print(f"  Period:         {from_date_val} to {to_date_val}")
        print(f"  Reason:         {args.reason or quota.leave_type_name}")
    rc = confirm_action(args, f"Confirm submitting {quota.leave_type_name} request?", "Non-interactive --json submission requires -y/--yes or --dry-run.")
    if rc is not None:
        return rc

    ok, msg, lid = submit_leave_request(client, leave_type_query=leave_type, from_date=from_date_val, to_date=to_date_val, reason=args.reason, duration_id=getattr(args, "duration_id", 702) or 702, attachment_path=getattr(args, "attach", None), dry_run=args.dry_run)
    return print_action_result(args.json, {"ok": ok, "dry_run": args.dry_run, "leave_id": lid, "message": msg}, f"{msg}" + (f" (ID: {lid})" if lid else ""), f"Failed to create leave request: {msg}")


def handle_expense_list(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    records = list_expenses(client, page=args.page or 1, page_size=args.page_size or 20, approval_status=args.status or 0, year=args.year or 0, month=args.month or 0)
    if args.json:
        print(format_json([r.raw_data for r in records]))
        return 0
    if not records:
        print(dim("No expense claims found."))
        return 0
    print(bold(f"\n=== Expense Reimbursement Claims ({len(records)} records) ===\n"))
    rows = [[r.master_id, r.expense_date, r.category_name, f"{r.amount:,.2f}" + (f" {r.currency}" if r.currency else ""), badge_for_status(r.status), r.description or "--"] for r in records]
    print(format_table(["ID", "Date", "Category", "Amount", "Status", "Description"], rows, ["right", "left", "left", "right", "center", "left"]))
    return 0


def handle_ticket_list(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    records = list_tickets(client, page=args.page or 1, page_size=args.page_size or 20, status_id=args.status or 0, priority_id=args.priority or 0, category_id=args.category or 0)
    if args.json:
        print(format_json([r.raw_data for r in records]))
        return 0
    if not records:
        print(dim("No support tickets found."))
        return 0
    print(bold(f"\n=== HelpDesk Support Tickets ({len(records)} records) ===\n"))
    rows = [[r.ticket_id, r.ticket_code, r.title, r.category, r.priority, badge_for_status(r.status), r.created_on] for r in records]
    print(format_table(["Ticket ID", "Code", "Title", "Category", "Priority", "Status", "Created On"], rows, ["right", "left", "left", "left", "center", "center", "left"]))
    return 0


def handle_ticket_chat(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    if getattr(args, "message", None):
        dry = bool(getattr(args, "dry_run", False))
        ok, msg = send_ticket_chat(client, ticket_id=args.ticket_id, message=args.message, dry_run=dry)
        return print_action_result(args.json, {"ok": ok, "dry_run": dry, "ticket_id": args.ticket_id, "message": msg}, f"Message processed for ticket #{args.ticket_id}: {msg}", f"Failed to send message: {msg}")
    chats = get_ticket_chats(client, args.ticket_id)
    if args.json:
        print(format_json(chats))
        return 0
    if not chats:
        print(dim(f"No messages found for ticket #{args.ticket_id}."))
        return 0
    print(bold(f"\n=== Chat Thread for Ticket #{args.ticket_id} ===\n"))
    for c in chats:
        print(f"{bold(c.get('senderName', 'User'))} [{dim(c.get('createdOn', ''))}]:\n  {c.get('message', '')}\n")
    return 0


def register_requests_groups(add_group: Any, add_leaf: Any) -> None:
    """Register leave, expense, and ticket command groups."""
    # LEAVE
    _, sub_lv = add_group("leave", "Leave balances, sandwich checks, requests, and approval routes")
    add_leaf(sub_lv, "balance", "Show remaining leave balances").set_defaults(func=handle_leave_balance)

    p_lv_chk = add_leaf(sub_lv, "check", "Preview effective leave days and sandwich-rule count before submitting")
    p_lv_chk.add_argument("--type", required=True)
    p_lv_chk.add_argument("--from", dest="from_date", required=True)
    p_lv_chk.add_argument("--to", dest="to_date")
    p_lv_chk.add_argument("--duration-id", type=int, default=702)
    p_lv_chk.set_defaults(func=handle_leave_check)

    p_lv_dur = add_leaf(sub_lv, "durations", "List valid duration options (Full/Half/Short) for a leave type")
    p_lv_dur.add_argument("--type", required=True)
    p_lv_dur.set_defaults(func=lambda a: (lambda q: (print(format_json(get_leave_durations(resolve_client(a), q.leave_type_id))), 0)[1] if q else (print(red(f"Error: Unknown leave type '{a.type}'.", stream=sys.stderr), file=sys.stderr), 1)[1])(resolve_leave_quota(resolve_client(a), a.type)))

    p_lv_list = add_leaf(sub_lv, "list", "List submitted leave requests")
    p_lv_list.add_argument("--page-size", type=int, default=20)
    p_lv_list.set_defaults(func=lambda a: (lambda recs: (print(format_json([r.raw_data for r in recs])), 0)[1] if a.json else (print(format_table(["ID", "Leave Type", "From Date", "To Date", "Status", "Reason"], [[r.master_id, r.leave_type_name, r.from_date, r.to_date, badge_for_status(r.status), r.reason] for r in recs])) if recs else print(dim("No leave requests found.")), 0)[1])(get_leave_requests(resolve_client(a), page_size=a.page_size or 20)))

    p_lv_sub = add_leaf(sub_lv, "submit", "Submit a leave request (Sick, Annual, Unpaid, etc.)")
    p_lv_sub.add_argument("--type", required=True)
    p_lv_sub.add_argument("--from", dest="from_date", required=True)
    p_lv_sub.add_argument("--to", dest="to_date")
    p_lv_sub.add_argument("--reason")
    p_lv_sub.add_argument("--duration-id", type=int, default=702)
    p_lv_sub.add_argument("--attach")
    p_lv_sub.add_argument("--dry-run", action="store_true")
    p_lv_sub.add_argument("--yes", "-y", action="store_true")
    p_lv_sub.set_defaults(func=handle_leave_submit)

    p_lv_can = add_leaf(sub_lv, "cancel", "Cancel a leave request")
    p_lv_can.add_argument("request_id", type=int)
    p_lv_can.add_argument("--type-id", type=int, default=None)
    p_lv_can.add_argument("--reason", default="Cancelled by user")
    p_lv_can.add_argument("--dry-run", action="store_true")
    p_lv_can.set_defaults(func=lambda a: (lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "request_id": a.request_id, "message": msg}, f"Leave request {a.request_id}: {msg}", f"Failed to cancel leave request {a.request_id}: {msg}"))(*cancel_leave_request(resolve_client(a), a.request_id, leave_type_id=a.type_id, comments=a.reason or "Cancelled by user", dry_run=bool(getattr(a, "dry_run", False)))))

    p_lv_rt = add_leaf(sub_lv, "route", "View approval route hierarchy for a leave request")
    p_lv_rt.add_argument("request_id", type=int)
    p_lv_rt.set_defaults(func=lambda a: print_approval_route(f"Leave Request #{a.request_id}", get_leave_approval_route(resolve_client(a), a.request_id), a.json))

    p_lv_dl = add_leaf(sub_lv, "download-attachment", "Download attachment from a leave request")
    p_lv_dl.add_argument("request_id", type=int)
    p_lv_dl.add_argument("file_name")
    p_lv_dl.add_argument("--out")
    p_lv_dl.set_defaults(func=lambda a: (lambda data, w: print_action_result(a.json, {"ok": True, "path": str(w), "bytes": len(data)}, f"Downloaded attachment to {w} ({len(data)} bytes)", "Download failed"))(*download_leave_attachment(resolve_client(a), file_name=a.file_name, leave_request_id=a.request_id, out_path=a.out or a.file_name)))

    # EXPENSE
    _, sub_exp = add_group("expense", "Expense claims, reimbursement categories, details, and routes")
    p_exp_list = add_leaf(sub_exp, "list", "List submitted expense claims")
    p_exp_list.add_argument("--page", type=int, default=1)
    p_exp_list.add_argument("--page-size", type=int, default=20)
    p_exp_list.add_argument("--status", type=int, default=0)
    p_exp_list.add_argument("--year", type=int, default=0)
    p_exp_list.add_argument("--month", type=int, default=0)
    p_exp_list.set_defaults(func=handle_expense_list)

    add_leaf(sub_exp, "categories", "View expense categories and reimbursement types").set_defaults(func=lambda a: (print(format_json(get_expense_dropdowns(resolve_client(a)))), 0)[1])

    p_exp_typ = add_leaf(sub_exp, "types", "Fetch expense types and balances for a category")
    p_exp_typ.add_argument("category_id", type=int)
    p_exp_typ.add_argument("--year", type=int)
    p_exp_typ.set_defaults(func=lambda a: (print(format_json(get_expense_types_by_category(resolve_client(a), a.category_id, year=a.year))), 0)[1])

    p_exp_det = add_leaf(sub_exp, "detail", "View line items and custom fields for an expense claim")
    p_exp_det.add_argument("request_id", type=int)
    p_exp_det.set_defaults(func=lambda a: (print(format_json(get_expense_detail(resolve_client(a), a.request_id))), 0)[1])

    p_exp_sub = add_leaf(sub_exp, "submit", "Submit an expense claim")
    p_exp_sub.add_argument("--date")
    p_exp_sub.add_argument("--category-id", type=int, required=True)
    p_exp_sub.add_argument("--type-id", type=int, required=True)
    p_exp_sub.add_argument("--amount", type=float, required=True)
    p_exp_sub.add_argument("--description", required=True)
    p_exp_sub.add_argument("--advance", action="store_true")
    p_exp_sub.add_argument("--attach")
    p_exp_sub.add_argument("--dry-run", action="store_true")
    p_exp_sub.set_defaults(func=lambda a: (lambda ok, msg, rid: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "request_id": rid, "message": msg}, f"Expense claim processed. Request ID: {rid or '--'} ({msg})", f"Failed to submit expense: {msg}"))(*submit_expense(resolve_client(a), expense_date=parse_date(a.date) if a.date else date.today(), category_id=a.category_id, type_id=a.type_id, amount=a.amount, description=a.description, is_advance=1 if a.advance else 0, attachment_path=a.attach, dry_run=bool(a.dry_run))))

    p_exp_can = add_leaf(sub_exp, "cancel", "Cancel an expense claim")
    p_exp_can.add_argument("request_id", type=int)
    p_exp_can.add_argument("--reason", default="Cancelled by user")
    p_exp_can.add_argument("--dry-run", action="store_true")
    p_exp_can.set_defaults(func=lambda a: (lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "request_id": a.request_id, "message": msg}, f"Expense claim #{a.request_id}: {msg}", f"Failed to cancel expense: {msg}"))(*cancel_expense(resolve_client(a), [a.request_id], comments=a.reason, dry_run=bool(a.dry_run))))

    p_exp_rt = add_leaf(sub_exp, "route", "View approval route hierarchy for an expense claim")
    p_exp_rt.add_argument("request_id", type=int)
    p_exp_rt.set_defaults(func=lambda a: (lambda steps: (print(format_json([s.raw_data for s in steps])), 0)[1] if a.json else (print(format_table(["Approver Name", "Status", "Action", "Comments"], [[s.employee_name, badge_for_status(s.status_name), s.action, s.comments] for s in steps])) if steps else print(dim(f"No approval routing found for expense request #{a.request_id}.")), 0)[1])(get_expense_approval_route(resolve_client(a), a.request_id)))

    p_exp_dl = add_leaf(sub_exp, "download-attachment", "Download receipt or attachment from an expense claim")
    p_exp_dl.add_argument("request_id", type=int)
    p_exp_dl.add_argument("file_name")
    p_exp_dl.add_argument("--detail-file", action="store_true")
    p_exp_dl.add_argument("--out")
    p_exp_dl.set_defaults(func=lambda a: (lambda data, w: print_action_result(a.json, {"ok": True, "path": str(w), "bytes": len(data)}, f"Downloaded expense attachment to {w} ({len(data)} bytes)", "Download failed"))(*download_expense_attachment(resolve_client(a), file_name=a.file_name, expense_master_id=a.request_id, out_path=a.out or a.file_name, is_detail_file=bool(a.detail_file))))

    # TICKET
    _, sub_tk = add_group("ticket", "Support tickets, helpdesk categories, status, and message chats")
    p_tk_list = add_leaf(sub_tk, "list", "List submitted support tickets")
    p_tk_list.add_argument("--page", type=int, default=1)
    p_tk_list.add_argument("--page-size", type=int, default=20)
    p_tk_list.add_argument("--status", type=int, default=0)
    p_tk_list.add_argument("--priority", type=int, default=0)
    p_tk_list.add_argument("--category", type=int, default=0)
    p_tk_list.set_defaults(func=handle_ticket_list)

    add_leaf(sub_tk, "categories", "View ticket categories, priorities, and statuses").set_defaults(func=lambda a: (print(format_json(get_ticket_dropdowns(resolve_client(a)))), 0)[1])

    p_tk_sub = add_leaf(sub_tk, "submit", "Submit a new support ticket")
    p_tk_sub.add_argument("--title", required=True)
    p_tk_sub.add_argument("--description", required=True)
    p_tk_sub.add_argument("--category-id", type=int, default=0)
    p_tk_sub.add_argument("--activity-id", type=int, default=0)
    p_tk_sub.add_argument("--priority-id", type=int, default=1)
    p_tk_sub.add_argument("--attach")
    p_tk_sub.add_argument("--dry-run", action="store_true")
    p_tk_sub.set_defaults(func=lambda a: (lambda ok, msg, tid: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "ticket_id": tid, "message": msg}, f"Support ticket processed. Ticket ID: {tid or '--'} ({msg})", f"Failed to create support ticket: {msg}"))(*submit_ticket(resolve_client(a), title=a.title, description=a.description, category_id=a.category_id, activity_id=a.activity_id, priority_id=a.priority_id, attachment_path=a.attach, dry_run=bool(a.dry_run))))

    p_tk_can = add_leaf(sub_tk, "cancel", "Cancel a support ticket")
    p_tk_can.add_argument("ticket_id", type=int)
    p_tk_can.add_argument("--reason", default="Cancelled by user")
    p_tk_can.add_argument("--dry-run", action="store_true")
    p_tk_can.set_defaults(func=lambda a: (lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "ticket_id": a.ticket_id, "message": msg}, f"Ticket #{a.ticket_id}: {msg}", f"Failed to cancel ticket: {msg}"))(*cancel_ticket(resolve_client(a), ticket_id=a.ticket_id, remarks=a.reason, dry_run=bool(a.dry_run))))

    p_tk_st = add_leaf(sub_tk, "status", "Update a ticket status")
    p_tk_st.add_argument("ticket_id", type=int)
    p_tk_st.add_argument("status_id", type=int)
    p_tk_st.add_argument("--remarks", default="")
    p_tk_st.add_argument("--dry-run", action="store_true")
    p_tk_st.set_defaults(func=lambda a: (lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "ticket_id": a.ticket_id, "status_id": a.status_id, "message": msg}, f"Ticket #{a.ticket_id}: {msg}", f"Failed to update ticket status: {msg}"))(*update_ticket_status(resolve_client(a), a.ticket_id, a.status_id, remarks=a.remarks, dry_run=bool(a.dry_run))))

    p_tk_chat = add_leaf(sub_tk, "chat", "View or send chat replies for a ticket")
    p_tk_chat.add_argument("ticket_id", type=int)
    p_tk_chat.add_argument("--message")
    p_tk_chat.add_argument("--dry-run", action="store_true")
    p_tk_chat.set_defaults(func=handle_ticket_chat)

    p_tk_dl = add_leaf(sub_tk, "download-attachment", "Download ticket attachment")
    p_tk_dl.add_argument("ticket_id", type=int)
    p_tk_dl.add_argument("file_name")
    p_tk_dl.add_argument("--out")
    p_tk_dl.set_defaults(func=lambda a: (lambda data, w: print_action_result(a.json, {"ok": True, "path": str(w), "bytes": len(data)}, f"Downloaded ticket attachment to {w} ({len(data)} bytes)", "Download failed"))(*download_ticket_attachment(resolve_client(a), file_name=a.file_name, ticket_id=a.ticket_id, out_path=a.out or a.file_name)))

"""CLI handlers and registration for performance, training, workplace, profile, team, company, dashboard, reports, mcp, and completion."""

from __future__ import annotations

import argparse
import getpass
import sys
from typing import Any, Dict

from flowhcm.cli_app.common import print_action_result, print_approval_route, resolve_client
from flowhcm.completions import generate_completion
from flowhcm.dashboard import (
    DASHBOARD_PANELS,
    fetch_dashboard_panel,
    get_celebrations,
    get_full_dashboard,
    get_helpdesk_dashboard,
    get_payroll_stats_dashboard,
    get_recruitment_dashboard,
    get_user_profile,
    list_dashboard_panels,
)
from flowhcm.formatters import badge_for_status, bold, cyan, dim, format_error_json, format_json, format_table, green, red
from flowhcm.mcp_server import FlowHCMMCPServer
from flowhcm.ui import render_kv_card, render_panel, run_interactive_ui, spinner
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
from flowhcm.team import download_dashboard_attachment, get_company_news, get_hr_policies, get_managers, get_team_members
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


def handle_dashboard_overview(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    with spinner("Loading ESS dashboard...", enabled=None if not args.json else False):
        dash = get_full_dashboard(client)
    if args.json:
        print(format_json(dash))
        return 0
    profile = get_user_profile(client)
    print(render_kv_card(
        "FlowHCM ESS Portal Dashboard",
        [
            ("Employee", f"{green(profile.get('employee_name', '--'))} ({cyan(str(profile.get('employee_id', '')))})"),
            ("Designation", profile.get("designation", "--")),
            ("Department", f"{profile.get('department', '--')} | Station: {profile.get('station', '--')}"),
            ("Manager", bold(profile.get("manager_name", "--"))),
            ("Joining Date", profile.get("joining_date", "--")),
            ("Contact", f"{profile.get('email', '--')} | {profile.get('mobile', '--')}"),
        ],
    ))
    favs = dash.get("favouriteDashboard", [])
    if favs:
        fav_lines = [f"• {f.get('description', '')} ({cyan(f.get('name', ''))})" for f in favs]
        print(render_panel("Quick Reports & Links", fav_lines, border_color="34"))
    print(dim("Tip: Run `flowhcm dashboard catalog` for all 57 panels, or `flowhcm ui` for interactive mode."))
    return 0


def handle_user_me(args: argparse.Namespace) -> int:
    profile = get_user_profile(resolve_client(args))
    if args.json:
        print(format_json(profile))
        return 0
    print(bold("\n=== Current FlowHCM User Profile ==="))
    for label, key in (
        ("Employee Name:", "employee_name"),
        ("Employee ID:", "employee_id"),
        ("Employee Code:", "employee_code"),
        ("Designation:", "designation"),
        ("Department:", "department"),
        ("Station:", "station"),
        ("Employee Status:", "employee_status"),
        ("Reporting To:", "manager_name"),
        ("Joining Date:", "joining_date"),
        ("Email:", "email"),
        ("Mobile:", "mobile"),
        ("CNIC:", "cnic"),
        ("Current User:", "current_user"),
        ("Client ID:", "client_id"),
    ):
        print(f"{label:17s} {profile.get(key, '--') or '--'}")
    return 0


def _dash_filters(args: argparse.Namespace) -> Dict[str, Any]:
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
    parser.add_argument("--date", default=None)
    parser.add_argument("--from", dest="from_date", default=None)
    parser.add_argument("--to", dest="to_date", default=None)
    parser.add_argument("--month", type=int, default=0)
    parser.add_argument("--year", type=int, default=0)
    parser.add_argument("--department-id", type=int, default=0)
    parser.add_argument("--sub-department-id", type=int, default=0)
    parser.add_argument("--station-id", type=int, default=0)
    parser.add_argument("--emp-id", type=int, default=0)
    parser.add_argument("--page", type=int, default=1)


def _handle_profile_password(args: argparse.Namespace) -> int:
    client = resolve_client(args)
    dry = bool(getattr(args, "dry_run", False))
    email = args.email or get_user_profile(client).get("email", "")
    if not email:
        print(red("Error: Provide --email to update password.", stream=sys.stderr), file=sys.stderr)
        return 1
    cur_pw = args.current_password or ("" if dry else getpass.getpass(bold("Current password: ")))
    new_pw = args.new_password or ("" if dry else getpass.getpass(bold("New password: ")))
    ok, msg = change_password(client, cur_pw, new_pw, email=email, dry_run=dry)
    return print_action_result(args.json, {"ok": ok, "dry_run": dry, "message": msg}, msg, msg)


def _handle_completion(args: argparse.Namespace) -> int:
    import flowhcm.cli as cli_mod

    print(generate_completion(cli_mod.build_cli_parser(), args.shell), end="")
    return 0


def register_ess_and_dashboards(sub: Any, global_parent: argparse.ArgumentParser, add_group: Any, add_leaf: Any) -> None:
    """Register performance, training, workplace, profile, team, company, dashboard, user, report, mcp, completion."""
    # PERFORMANCE
    _, sub_perf = add_group("performance", "Performance appraisals, KPIs, and deadlines")
    p_pf_list = add_leaf(sub_perf, "list", "List performance evaluations")
    p_pf_list.add_argument("--page-size", type=int, default=20)
    p_pf_list.set_defaults(func=lambda a: (lambda items: (print(format_json([i.raw_data for i in items])), 0)[1] if a.json else (print(format_table(["Review ID", "Title", "Employee", "Score", "Deadline", "Status"], [[i.review_id, i.title, i.employee_name, i.final_score, i.deadline, badge_for_status(i.status)] for i in items])) if items else print(dim("No performance evaluations found.")), 0)[1])(list_performance_evaluations(resolve_client(a), page_size=a.page_size or 20)))
    add_leaf(sub_perf, "kpis", "View assigned employee KPIs").set_defaults(func=lambda a: (print(format_json(get_employee_kpis(resolve_client(a)))), 0)[1])
    add_leaf(sub_perf, "pending", "View pending evaluations").set_defaults(func=lambda a: (print(format_json(get_pending_evaluations(resolve_client(a)))), 0)[1])
    p_pf_rt = add_leaf(sub_perf, "route", "View evaluation approval route")
    p_pf_rt.add_argument("request_id", type=int)
    p_pf_rt.set_defaults(func=lambda a: print_approval_route(f"Performance Evaluation #{a.request_id}", get_performance_approval_route(resolve_client(a), a.request_id), a.json))
    p_pf_dl = add_leaf(sub_perf, "deadline", "Check performance submission deadline")
    p_pf_dl.add_argument("approval_route_id", type=int)
    p_pf_dl.add_argument("review_id", type=int)
    p_pf_dl.set_defaults(func=lambda a: (print(format_json(validate_performance_deadline(resolve_client(a), a.approval_route_id, a.review_id))), 0)[1])

    # TRAINING
    _, sub_trn = add_group("training", "Training requests, schedules, and learning docs")
    p_tr_list = add_leaf(sub_trn, "list", "List submitted training requests")
    p_tr_list.add_argument("--page-size", type=int, default=20)
    p_tr_list.set_defaults(func=lambda a: (lambda items: (print(format_json([i.raw_data for i in items])), 0)[1] if a.json else (print(format_table(["ID", "Title", "Category", "Preferred Date", "Status"], [[i.request_id, i.title, i.category, i.preferred_date, badge_for_status(i.status)] for i in items])) if items else print(dim("No training requests found.")), 0)[1])(list_training_requests(resolve_client(a), page_size=a.page_size or 20)))
    add_leaf(sub_trn, "upcoming", "View today's and upcoming scheduled trainings").set_defaults(func=lambda a: (print(format_json(get_training_dashboard(resolve_client(a)))), 0)[1])
    add_leaf(sub_trn, "categories", "View training categories, templates, and statuses").set_defaults(func=lambda a: (print(format_json(get_training_dropdowns(resolve_client(a)))), 0)[1])
    p_tr_sub = add_leaf(sub_trn, "submit", "Submit a training request")
    p_tr_sub.add_argument("--template-id", type=int, required=True)
    p_tr_sub.add_argument("--description", required=True)
    p_tr_sub.add_argument("--date", required=True)
    p_tr_sub.add_argument("--time", default="10:00 AM")
    p_tr_sub.add_argument("--dry-run", action="store_true")
    p_tr_sub.set_defaults(func=lambda a: (lambda ok, msg, rid: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "request_id": rid, "message": msg}, f"Training request processed (ID: {rid or '--'}): {msg}", f"Failed to submit training request: {msg}"))(*submit_training_request(resolve_client(a), template_id=a.template_id, description=a.description, preferred_date=a.date, preferred_time=a.time or "10:00 AM", dry_run=bool(a.dry_run))))
    p_tr_can = add_leaf(sub_trn, "cancel", "Cancel a training request")
    p_tr_can.add_argument("request_id", type=int)
    p_tr_can.add_argument("--reason", default="Cancelled by user")
    p_tr_can.add_argument("--dry-run", action="store_true")
    p_tr_can.set_defaults(func=lambda a: (lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "request_id": a.request_id, "message": msg}, msg, msg))(*cancel_training_request(resolve_client(a), a.request_id, comments=a.reason, dry_run=bool(a.dry_run))))
    p_tr_rt = add_leaf(sub_trn, "route", "View training approval route")
    p_tr_rt.add_argument("request_id", type=int)
    p_tr_rt.set_defaults(func=lambda a: print_approval_route(f"Training Request #{a.request_id}", get_training_approval_route(resolve_client(a), a.request_id), a.json))
    p_tr_dl = add_leaf(sub_trn, "download", "Download training template document")
    p_tr_dl.add_argument("template_id", type=int)
    p_tr_dl.add_argument("file_name")
    p_tr_dl.add_argument("--out")
    p_tr_dl.set_defaults(func=lambda a: (lambda data, w: print_action_result(a.json, {"ok": True, "path": str(w), "bytes": len(data)}, f"Downloaded training document to {w} ({len(data)} bytes)", "Download failed"))(*download_training_document(resolve_client(a), a.file_name, a.template_id, out_path=a.out)))

    # WORKPLACE
    _, sub_wp = add_group("workplace", "Polls, desk booking, and organization chart")
    p_wp_polls = add_leaf(sub_wp, "polls", "List open (or all) company polls")
    p_wp_polls.add_argument("--all", action="store_true")
    p_wp_polls.set_defaults(func=lambda a: (lambda polls: (print(format_json([p.raw_data for p in polls])), 0)[1] if a.json else (print(format_table(["Poll ID", "Title", "Status", "Total Votes"], [[p.poll_id, p.title, badge_for_status(p.status), p.total_votes] for p in polls])) if polls else print(dim("No polls available.")), 0)[1])(get_polls(resolve_client(a), include_closed=bool(a.all))))
    p_wp_pshow = add_leaf(sub_wp, "poll-show", "Show poll question and options")
    p_wp_pshow.add_argument("poll_id", type=int)
    p_wp_pshow.set_defaults(func=lambda a: (print(format_json(get_poll_options(resolve_client(a), a.poll_id))), 0)[1])
    p_wp_vote = add_leaf(sub_wp, "vote", "Vote for a poll option")
    p_wp_vote.add_argument("option_id", type=int)
    p_wp_vote.add_argument("--dry-run", action="store_true")
    p_wp_vote.set_defaults(func=lambda a: (lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "option_id": a.option_id, "message": msg}, msg, msg))(*vote_poll(resolve_client(a), a.option_id, dry_run=bool(a.dry_run))))
    p_wp_uvote = add_leaf(sub_wp, "undo-vote", "Undo vote on a poll")
    p_wp_uvote.add_argument("poll_id", type=int)
    p_wp_uvote.add_argument("--dry-run", action="store_true")
    p_wp_uvote.set_defaults(func=lambda a: (lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "poll_id": a.poll_id, "message": msg}, msg, msg))(*undo_vote(resolve_client(a), a.poll_id, dry_run=bool(a.dry_run))))
    p_wp_dl = add_leaf(sub_wp, "desk-list", "List desk booking requests")
    p_wp_dl.add_argument("--page-size", type=int, default=20)
    p_wp_dl.set_defaults(func=lambda a: (lambda items: (print(format_json([i.raw_data for i in items])), 0)[1] if a.json else (print(format_table(["ID", "Office", "Floor", "Seat", "From", "To", "Status"], [[i.request_id, i.office_name, i.floor_name, i.seat_name, i.from_date, i.to_date, badge_for_status(i.status)] for i in items])) if items else print(dim("No desk bookings found.")), 0)[1])(list_desk_requests(resolve_client(a), page_size=a.page_size or 20)))
    add_leaf(sub_wp, "desk-options", "Fetch offices, floors, and rooms dropdowns").set_defaults(func=lambda a: (print(format_json(get_desk_dropdowns(resolve_client(a)))), 0)[1])
    p_wp_ds = add_leaf(sub_wp, "desk-seats", "Inspect room seat availability")
    for flg in ("--office-id", "--floor-id", "--room-id"):
        p_wp_ds.add_argument(flg, type=int, required=True)
    p_wp_ds.add_argument("--from", dest="from_date", required=True)
    p_wp_ds.add_argument("--to", dest="to_date")
    p_wp_ds.set_defaults(func=lambda a: (print(format_json(get_room_seats(resolve_client(a), a.office_id, a.floor_id, a.room_id, a.from_date, a.to_date))), 0)[1])
    p_wp_db = add_leaf(sub_wp, "desk-book", "Book a desk seat")
    for flg in ("--office-id", "--floor-id", "--room-id", "--seat-id"):
        p_wp_db.add_argument(flg, type=int, required=True)
    p_wp_db.add_argument("--from", dest="from_date", required=True)
    p_wp_db.add_argument("--to", dest="to_date")
    p_wp_db.add_argument("--remarks", default="Booked via FlowHCM CLI")
    p_wp_db.add_argument("--dry-run", action="store_true")
    p_wp_db.set_defaults(func=lambda a: (lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "seat_id": a.seat_id, "message": msg}, msg, msg))(*submit_desk_request(resolve_client(a), office_id=a.office_id, floor_id=a.floor_id, room_id=a.room_id, seat_id=a.seat_id, from_date=a.from_date, to_date=a.to_date, remarks=a.remarks, dry_run=bool(a.dry_run))))
    p_wp_dc = add_leaf(sub_wp, "desk-cancel", "Cancel a desk booking request")
    p_wp_dc.add_argument("request_id", type=int)
    p_wp_dc.add_argument("--reason", default="Cancelled by user")
    p_wp_dc.add_argument("--dry-run", action="store_true")
    p_wp_dc.set_defaults(func=lambda a: (lambda ok, msg: print_action_result(a.json, {"ok": ok, "dry_run": a.dry_run, "request_id": a.request_id, "message": msg}, msg, msg))(*cancel_desk_request(resolve_client(a), a.request_id, comments=a.reason, dry_run=bool(a.dry_run))))
    p_wp_org = add_leaf(sub_wp, "orgchart", "Fetch organization chart data")
    p_wp_org.add_argument("--department-id", type=int, default=0)
    p_wp_org.add_argument("--station-id", type=int, default=0)
    p_wp_org.set_defaults(func=lambda a: (print(format_json(get_org_chart(resolve_client(a), department_id=a.department_id, station_id=a.station_id))), 0)[1])

    # PROFILE, TEAM, COMPANY, USER
    _, sub_prof = add_group("profile", "Personal ESS profile, assets, dependents, documents, roster, and password")
    add_leaf(sub_prof, "me", "Display current employee profile").set_defaults(func=handle_user_me)
    add_leaf(sub_prof, "assets", "List assigned company assets").set_defaults(func=lambda a: (lambda items: (print(format_json([i.raw_data for i in items])), 0)[1] if a.json else (print(format_table(["ID", "Asset Name", "Category", "Serial / Code", "Assigned Date", "Status"], [[i.asset_id, i.asset_name, i.category, i.serial_no, i.assigned_date, badge_for_status(i.status)] for i in items])) if items else print(dim("No assigned company assets found.")), 0)[1])(get_employee_assets(resolve_client(a))))
    add_leaf(sub_prof, "dependents", "List registered dependents").set_defaults(func=lambda a: (lambda items: (print(format_json([i.raw_data for i in items])), 0)[1] if a.json else (print(format_table(["ID", "Name", "Relationship", "Birth Date", "CNIC"], [[i.dependent_id, i.name, i.relationship, i.birth_date, i.cnic] for i in items])) if items else print(dim("No dependents found.")), 0)[1])(get_employee_dependents(resolve_client(a))))
    add_leaf(sub_prof, "docs", "List employee documents and HR letters").set_defaults(func=lambda a: (lambda items: (print(format_json([i.raw_data for i in items])), 0)[1] if a.json else (print(format_table(["ID", "Title", "File Name", "Type", "Created On"], [[i.document_id, i.title, i.file_name, i.document_type, i.created_on] for i in items])) if items else print(dim("No employee documents found.")), 0)[1])(get_employee_documents(resolve_client(a))))
    p_pr_dl = add_leaf(sub_prof, "doc-download", "Download an employee document")
    p_pr_dl.add_argument("file_name")
    p_pr_dl.add_argument("--out")
    p_pr_dl.set_defaults(func=lambda a: (lambda data, w: print_action_result(a.json, {"ok": True, "path": str(w), "bytes": len(data)}, f"Downloaded document to {w} ({len(data)} bytes)", "Download failed"))(*download_employee_document(resolve_client(a), a.file_name, out_path=a.out)))
    p_pr_sch = add_leaf(sub_prof, "schedule", "View monthly shift roster schedule")
    p_pr_sch.add_argument("--month", type=int)
    p_pr_sch.add_argument("--year", type=int)
    p_pr_sch.set_defaults(func=lambda a: (print(format_json(get_employee_schedule(resolve_client(a), month=a.month, year=a.year))), 0)[1])
    p_pr_pw = add_leaf(sub_prof, "password", "Change FlowHCM account password")
    p_pr_pw.add_argument("--email")
    p_pr_pw.add_argument("--current-password")
    p_pr_pw.add_argument("--new-password")
    p_pr_pw.add_argument("--dry-run", action="store_true")
    p_pr_pw.set_defaults(func=_handle_profile_password)

    _, sub_tm = add_group("team", "View team members and reporting managers")
    add_leaf(sub_tm, "list", "List team members").set_defaults(func=lambda a: (lambda ms: (print(format_json([m.raw_data for m in ms])), 0)[1] if a.json else (print(format_table(["Team Member", "Employee ID"], [[bold(m.name), str(m.employee_id) if m.employee_id else "--"] for m in ms], ["left", "center"])) if ms else print(dim("No teammates found.")), 0)[1])(get_team_members(resolve_client(a))))
    add_leaf(sub_tm, "managers", "List reporting managers").set_defaults(func=lambda a: (lambda ms: (print(format_json([m.raw_data for m in ms])), 0)[1] if a.json else ([print(f"  {green('👤')} {bold(m.name)}") for m in ms] if ms else print(dim("No managers found.")), 0)[1])(get_managers(resolve_client(a))))

    _, sub_co = add_group("company", "Company news, announcements, HR policies, and celebrations")
    add_leaf(sub_co, "news", "View company news and announcements").set_defaults(func=lambda a: (print(format_json(get_company_news(resolve_client(a)))), 0)[1])
    add_leaf(sub_co, "policies", "View company HR policy documents").set_defaults(func=lambda a: (print(format_json(get_hr_policies(resolve_client(a)))), 0)[1])
    add_leaf(sub_co, "celebrations", "View upcoming birthdays and work anniversaries").set_defaults(func=lambda a: (lambda items: (print(format_json([i.raw_data for i in items])), 0)[1] if a.json else (print(format_table(["Employee Name", "Event", "Date", "Department / Details"], [[i.employee_name, i.event_type, i.event_date, i.details] for i in items])) if items else print(dim("No upcoming birthdays or work anniversaries found.")), 0)[1])(get_celebrations(resolve_client(a))))
    p_co_dl = add_leaf(sub_co, "download-attachment", "Download HR policy or announcement attachment")
    p_co_dl.add_argument("file_name")
    p_co_dl.add_argument("--announcement-id", type=int, default=0)
    p_co_dl.add_argument("--title", default="")
    p_co_dl.add_argument("--created-on", default="")
    p_co_dl.add_argument("--out")
    p_co_dl.set_defaults(func=lambda a: (lambda data, w: print_action_result(a.json, {"ok": True, "path": str(w), "bytes": len(data)}, f"Downloaded attachment to {w} ({len(data)} bytes)", "Download failed"))(*download_dashboard_attachment(resolve_client(a), file_name=a.file_name, announcement_id=a.announcement_id, title=a.title or "", created_on=a.created_on or "", out_path=a.out)))

    _, sub_usr = add_group("user", "User and employee information")
    add_leaf(sub_usr, "me", "Display current user profile").set_defaults(func=handle_user_me)

    # DASHBOARD (root overview + all 57 panels)
    p_dash = sub.add_parser("dashboard", parents=[global_parent], help="Display ESS dashboard overview or query any of 57 ESS/company dashboard panels")
    p_dash.set_defaults(func=handle_dashboard_overview)
    sub_dash = p_dash.add_subparsers(dest="dashboard_action")

    def _dash_catalog(args: argparse.Namespace) -> int:
        cat = list_dashboard_panels()
        if args.json:
            print(format_json(cat))
            return 0
        print(bold(f"\n=== FlowHCM Dashboard Panels ({len(cat)}) ===\n"))
        print(format_table(["Panel", "Category", "Method", "Description"], [[cyan(k), v["category"], v["method"], v["description"]] for k, v in sorted(cat.items())]))
        return 0

    add_leaf(sub_dash, "catalog", "List all supported ESS & company dashboard panels").set_defaults(func=_dash_catalog)
    add_leaf(sub_dash, "overview", "Default ESS portal dashboard overview").set_defaults(func=handle_dashboard_overview)
    p_dp = add_leaf(sub_dash, "panel", "Query any dashboard panel by slug (see `flowhcm dashboard catalog`)")
    p_dp.add_argument("name")
    _add_dash_filter_args(p_dp)
    p_dp.set_defaults(func=lambda a: (print(format_json(fetch_dashboard_panel(resolve_client(a), a.name, **_dash_filters(a)))), 0)[1])

    for panel_slug in (
        "requests", "approvals", "missing-entries", "absent", "leave-summary", "attendance-summary",
        "attendance-trend", "leave-trend", "reminders", "last-sync", "company-attendance", "quick-view",
        "company-missing", "company-absent", "company-activity", "station-dept-attendance",
        "employee-matrices", "employee-trends", "training", "birthdays",
    ):
        pl = add_leaf(sub_dash, panel_slug, DASHBOARD_PANELS[panel_slug]["description"])
        _add_dash_filter_args(pl)
        pl.set_defaults(func=lambda a, _s=panel_slug: (print(format_json(fetch_dashboard_panel(resolve_client(a), _s, **_dash_filters(a)))), 0)[1])

    p_dh = add_leaf(sub_dash, "helpdesk", "HelpDesk dashboard analytics and breakdowns")
    p_dh.add_argument("--breakdown", choices=["overview", "station", "department", "subdept", "group", "category", "type", "agent"], default="overview")
    _add_dash_filter_args(p_dh)
    p_dh.set_defaults(func=lambda a: (print(format_json(get_helpdesk_dashboard(resolve_client(a), breakdown=a.breakdown, **_dash_filters(a)))), 0)[1])

    p_dr = add_leaf(sub_dash, "recruitment", "Aggregated recruitment dashboard")
    _add_dash_filter_args(p_dr)
    p_dr.set_defaults(func=lambda a: (print(format_json(get_recruitment_dashboard(resolve_client(a), **_dash_filters(a)))), 0)[1])

    p_dps = add_leaf(sub_dash, "payroll-stats", "Aggregated payroll analytics")
    _add_dash_filter_args(p_dps)
    p_dps.set_defaults(func=lambda a: (print(format_json(get_payroll_stats_dashboard(resolve_client(a), **_dash_filters(a)))), 0)[1])

    # REPORT
    _, sub_rep = add_group("report", "Query and export Attendance, Leave, Expense, HelpDesk, and Payroll reports")
    add_leaf(sub_rep, "catalog", "List all supported report names").set_defaults(func=lambda a: (print(format_json(REPORT_CATALOG)), 0)[1] if a.json else (print(format_table(["Name", "Tabular Query", "PDF / XLSX", "Description"], [[cyan(n), "Yes" if s.get("endpoint") else "No", "/".join(x for x in ("pdf" if s.get("download_pdf") else "", "xlsx" if s.get("download_xlsx") else "") if x) or "--", s["description"]] for n, s in sorted(REPORT_CATALOG.items())])), 0)[1])
    p_rep_run = add_leaf(sub_rep, "run", "Run a tabular report and display rows or JSON")
    p_rep_run.add_argument("name")
    p_rep_run.add_argument("--from", dest="from_date")
    p_rep_run.add_argument("--to", dest="to_date")
    p_rep_run.set_defaults(func=lambda a: (lambda rows, raw: (print(format_json(raw)), 0)[1] if (a.json or not rows) else (print(format_table(list(rows[0].keys())[:8], [[r.get(k, "--") for k in list(rows[0].keys())[:8]] for r in rows])), 0)[1])(*run_report(resolve_client(a), a.name, from_date=a.from_date, to_date=a.to_date)))
    p_rep_dl = add_leaf(sub_rep, "download", "Export a report to PDF or XLSX")
    p_rep_dl.add_argument("name")
    p_rep_dl.add_argument("--format", choices=["pdf", "xlsx"], default="pdf")
    p_rep_dl.add_argument("--from", dest="from_date")
    p_rep_dl.add_argument("--to", dest="to_date")
    p_rep_dl.add_argument("--out")
    p_rep_dl.set_defaults(func=lambda a: (lambda w, sz: print_action_result(a.json, {"ok": True, "report": a.name, "format": a.format, "path": str(w), "bytes": sz}, f"Downloaded {a.name} ({a.format}) to {w} ({sz} bytes)", "Download failed"))(*download_report(resolve_client(a), a.name, fmt=a.format, from_date=a.from_date, to_date=a.to_date, out_path=a.out)))

    # UI / TUI, MCP & COMPLETION
    def _handle_ui(args: argparse.Namespace) -> int:
        if getattr(args, "json", False):
            print(format_error_json("Interactive UI cannot run with --json. Use subcommands with --json instead.", "interactive_only"), file=sys.stderr)
            return 1
        return run_interactive_ui(resolve_client(args))

    sub.add_parser("ui", parents=[global_parent], help="Launch interactive terminal UI dashboard (human-friendly menu mode)").set_defaults(func=_handle_ui)
    sub.add_parser("tui", parents=[global_parent], help="Alias for `flowhcm ui`").set_defaults(func=_handle_ui)

    sub.add_parser("mcp", parents=[global_parent], help="Start zero-dependency stdio MCP server for AI assistants").set_defaults(
        func=lambda a: FlowHCMMCPServer(explicit_env=getattr(a, "env_file", None), profile=getattr(a, "profile", None)).serve_stdio()
    )
    p_comp = sub.add_parser("completion", parents=[global_parent], help="Print shell completion script (bash, zsh, fish)")
    p_comp.add_argument("shell", choices=["bash", "zsh", "fish"])
    p_comp.set_defaults(func=_handle_completion)

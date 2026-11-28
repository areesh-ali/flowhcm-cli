"""Command-line entrypoint for FlowHCM."""

from __future__ import annotations

import argparse
import sys
from typing import Any, List, Optional

from flowhcm import __version__
from flowhcm.cli_app.approvals_admin_cmds import register_approvals_and_admin
from flowhcm.cli_app.attendance_cmds import register_attendance
from flowhcm.cli_app.auth_cockpit import register_auth_and_cockpit
from flowhcm.cli_app.common import add_global_options
from flowhcm.cli_app.ess_dashboard_cmds import register_ess_and_dashboards
from flowhcm.cli_app.payroll_overtime_cmds import register_payroll_and_overtime
from flowhcm.cli_app.requests_cmds import register_requests_groups
from flowhcm.client import FlowHCMAPIError, FlowHCMClient, TokenExpiredError
from flowhcm.cockpit import get_today_snapshot  # Re-exported for test patching compatibility
from flowhcm.config import resolve_auth_config
from flowhcm.formatters import format_error_json, red

KNOWN_TOP_COMMANDS = {
    "init", "auth", "today", "inbox", "notify", "attendance", "leave", "expense",
    "ticket", "approvals", "payroll", "overtime", "performance", "training",
    "workplace", "profile", "team", "company", "dashboard", "admin", "user",
    "report", "ui", "tui", "mcp", "completion",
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


def get_client(args: argparse.Namespace) -> FlowHCMClient:
    """Resolve configuration and instantiate a FlowHCMClient for CLI commands."""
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


def build_cli_parser() -> argparse.ArgumentParser:
    """Build the unified FlowHCM CLI argument parser from modular domain groups."""
    global_parent = argparse.ArgumentParser(add_help=False)
    add_global_options(global_parent, suppress_defaults=True)

    p = argparse.ArgumentParser(
        prog="flowhcm",
        description="FlowHCM CLI: Terminal-First, Agent-Ready Employee, Admin & Manager Cockpit.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("-V", "--version", action="version", version=f"flowhcm {__version__}")
    add_global_options(p, suppress_defaults=False)

    sub = p.add_subparsers(dest="command")

    def add_group(name: str, help_text: str) -> tuple[argparse.ArgumentParser, Any]:
        grp = sub.add_parser(name, parents=[global_parent], help=help_text)
        return grp, grp.add_subparsers(dest=f"{name}_action")

    def add_leaf(subparsers_obj: Any, name: str, help_text: str) -> argparse.ArgumentParser:
        return subparsers_obj.add_parser(name, parents=[global_parent], help=help_text)

    register_auth_and_cockpit(sub, global_parent, add_group, add_leaf)
    register_attendance(add_group, add_leaf)
    register_requests_groups(add_group, add_leaf)
    register_approvals_and_admin(add_group, add_leaf)
    register_payroll_and_overtime(add_group, add_leaf)
    register_ess_and_dashboards(sub, global_parent, add_group, add_leaf)
    return p


def _should_rewrite_legacy_attendance(args_list: List[str]) -> bool:
    """Detect pure legacy attendance-submit invocations without hijacking global flags or help."""
    if not args_list:
        return False
    if any(tok in ("-h", "--help", "-V", "--version") for tok in args_list):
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
    """Run the FlowHCM CLI entrypoint."""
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

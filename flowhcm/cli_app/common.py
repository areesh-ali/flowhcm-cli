"""Shared CLI helpers, presenters, confirmation prompts, and parser utilities."""

from __future__ import annotations

import argparse
import sys
from typing import Any, Dict, List, Optional

from flowhcm.formatters import (
    badge_for_status,
    bold,
    dim,
    format_error_json,
    format_json,
    format_table,
    green,
    red,
)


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


def add_global_options(parser: argparse.ArgumentParser, suppress_defaults: bool = False) -> None:
    """Attach global connection/auth/output flags to a parser."""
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


def resolve_client(args: argparse.Namespace) -> Any:
    """Resolve FlowHCMClient via flowhcm.cli.get_client so tests patching flowhcm.cli.get_client apply globally."""
    import flowhcm.cli as cli_mod

    return cli_mod.get_client(args)


def print_approval_route(title: str, steps: List[dict[str, Any]], as_json: bool) -> int:
    """Print an approval routing hierarchy as JSON or formatted table."""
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


def print_action_result(as_json: bool, payload: dict[str, Any], success_msg: str, err_msg: str) -> int:
    """Print mutation outcome as JSON or green/red CLI status line."""
    ok = bool(payload.get("ok"))
    if as_json:
        print(format_json(payload))
        return 0 if ok else 1
    if ok:
        print(green(f"✓ {success_msg}"))
        return 0
    print(red(f"✗ {err_msg}", stream=sys.stderr), file=sys.stderr)
    return 1


def print_dict_rows(
    rows: List[Dict[str, Any]],
    as_json: bool,
    empty_msg: str,
    preferred_cols: Optional[List[str]] = None,
) -> int:
    """Print a list of raw dict records as JSON or an auto-aligned table."""
    if as_json:
        print(format_json(rows))
        return 0
    if not rows:
        print(dim(empty_msg))
        return 0
    if preferred_cols:
        cols = [c for c in preferred_cols if any(c in r for r in rows)] or list(rows[0].keys())[:8]
    else:
        cols = list(rows[0].keys())[:8]
    table_rows = []
    for r in rows:
        vals = []
        for c in cols:
            v = r.get(c, "--")
            if "status" in c.lower() and isinstance(v, str):
                vals.append(badge_for_status(v))
            else:
                vals.append(v if v is not None else "--")
        table_rows.append(vals)
    print(format_table(cols, table_rows))
    return 0


def confirm_action(args: argparse.Namespace, prompt_text: str, json_err_msg: str) -> Optional[int]:
    """Enforce -y/--yes or --dry-run in --json mode, or prompt interactively. Returns exit code on abort/error else None."""
    yes = bool(getattr(args, "yes", False))
    dry = bool(getattr(args, "dry_run", False))
    if yes or dry:
        return None
    if getattr(args, "json", False):
        print(format_error_json(json_err_msg, "confirmation_required"), file=sys.stderr)
        return 1
    ans = input(bold(f"\n{prompt_text} [y/N] ")).strip().lower()
    if ans not in {"y", "yes"}:
        print(dim("Aborted by user."))
        return 0
    return None

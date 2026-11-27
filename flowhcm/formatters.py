"""Terminal output formatters, color styling, JSON envelopes, and tabular displays."""

from __future__ import annotations

import json
import os
import re
import sys
from typing import Any, List, Optional, TextIO

USE_COLOR = sys.stdout.isatty() and "NO_COLOR" not in os.environ


def should_use_color(stream: Optional[TextIO] = None) -> bool:
    """Dynamically determine whether ANSI color should be emitted on a stream."""
    if "NO_COLOR" in os.environ:
        return False
    target = stream or sys.stdout
    try:
        return bool(target.isatty())
    except Exception:
        return False


def colorize(text: str, color_code: str, stream: Optional[TextIO] = None) -> str:
    if not should_use_color(stream):
        return text
    return f"\033[{color_code}m{text}\033[0m"


def green(text: str, stream: Optional[TextIO] = None) -> str:
    return colorize(text, "32", stream)


def red(text: str, stream: Optional[TextIO] = None) -> str:
    return colorize(text, "31", stream)


def yellow(text: str, stream: Optional[TextIO] = None) -> str:
    return colorize(text, "33", stream)


def blue(text: str, stream: Optional[TextIO] = None) -> str:
    return colorize(text, "34", stream)


def cyan(text: str, stream: Optional[TextIO] = None) -> str:
    return colorize(text, "36", stream)


def bold(text: str, stream: Optional[TextIO] = None) -> str:
    return colorize(text, "1", stream)


def dim(text: str, stream: Optional[TextIO] = None) -> str:
    return colorize(text, "2", stream)


def badge_for_flag(flag: str) -> str:
    lower = flag.lower()
    if "present" in lower:
        return green(f"✓ {flag}")
    elif "absent" in lower:
        return red(f"✗ {flag}")
    elif "leave" in lower:
        return blue(f"🌴 {flag}")
    elif "holiday" in lower:
        return yellow(f"★ {flag}")
    elif "upcoming" in lower:
        return cyan(f"⏳ {flag}")
    elif "off" in lower:
        return dim(f"— {flag}")
    return flag


def badge_for_status(status: str) -> str:
    lower = (status or "").lower()
    if lower in ("approved", "valid request", "forcefully approved", "resolved", "closed", "read"):
        return green(f"✓ {status}")
    elif lower in ("rejected", "cancelled", "failed"):
        return red(f"✗ {status}")
    elif lower in ("pending", "none", "open", "unread", ""):
        return yellow(f"⏳ {status or 'Pending'}")
    return status


def format_table(
    headers: List[str],
    rows: List[List[Any]],
    aligns: Optional[List[str]] = None,
    color_cells: bool = True,
) -> str:
    """Format tabular rows into an aligned text table."""
    if not rows:
        return dim("(no records)")

    cols = len(headers)
    str_rows: List[List[str]] = []
    plain_rows: List[List[str]] = []

    ansi_re = r"\033\[[0-9;]*m"

    for row in rows:
        s_row = [str(cell) for cell in row]
        p_row = [re.sub(ansi_re, "", s) for s in s_row]
        str_rows.append(s_row)
        plain_rows.append(p_row)

    widths = [len(re.sub(ansi_re, "", h)) for h in headers]
    for p_row in plain_rows:
        for i in range(cols):
            if i < len(p_row):
                widths[i] = max(widths[i], len(p_row[i]))

    if aligns is None:
        aligns = ["left"] * cols

    def pad(display_val: str, plain_len: int, width: int, align: str) -> str:
        diff = max(0, width - plain_len)
        if align == "right":
            return (" " * diff) + display_val
        elif align == "center":
            left = diff // 2
            right = diff - left
            return (" " * left) + display_val + (" " * right)
        return display_val + (" " * diff)

    hdr_line = "  ".join(
        pad(bold(headers[i]), len(headers[i]), widths[i], aligns[i])
        for i in range(cols)
    )
    sep_line = dim("  ".join("-" * w for w in widths))

    body_lines: List[str] = []
    for row_idx, s_row in enumerate(str_rows):
        p_row = plain_rows[row_idx]
        cells = []
        for i in range(cols):
            d_val = s_row[i] if i < len(s_row) else ""
            p_val = p_row[i] if i < len(p_row) else ""
            cells.append(pad(d_val, len(p_val), widths[i], aligns[i]))
        body_lines.append("  ".join(cells))

    return f"{hdr_line}\n{sep_line}\n" + "\n".join(body_lines)


def format_json(data: Any) -> str:
    return json.dumps(data, indent=2, default=str)


def format_error_json(message: str, error_type: str = "error", status_code: int = 0) -> str:
    """Format a structured JSON error payload for machine consumers."""
    payload: dict[str, Any] = {"ok": False, "error": {"type": error_type, "message": message}}
    if status_code:
        payload["error"]["status_code"] = status_code
    return json.dumps(payload, indent=2, default=str)

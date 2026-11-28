"""Reusable Unicode box-drawing cards, stat grids, progress bars, and spinners."""

from __future__ import annotations

import itertools
import re
import shutil
import sys
import threading
import time
from contextlib import contextmanager
from typing import Any, Iterator, List, Optional, Sequence, Tuple

from flowhcm.formatters import bold, colorize, cyan, dim, should_use_color

_ANSI_RE = re.compile(r"\033\[[0-9;]*m")


def visible_len(text: str) -> int:
    """Return printable length of text excluding ANSI escape sequences."""
    return len(_ANSI_RE.sub("", text))


def term_width(default: int = 88, min_width: int = 60, max_width: int = 116) -> int:
    """Detect terminal width bounded to a readable range."""
    try:
        cols = shutil.get_terminal_size((default, 24)).columns
    except Exception:
        cols = default
    return max(min_width, min(max_width, cols))


def truncate_ansi(text: str, max_len: int) -> str:
    """Truncate plain or ANSI-wrapped text cleanly when longer than max_len."""
    if max_len <= 1 or visible_len(text) <= max_len:
        return text
    plain = _ANSI_RE.sub("", text)
    if len(plain) <= max_len:
        return text
    return plain[: max_len - 1] + "…"


def pad_ansi(text: str, width: int, align: str = "left") -> str:
    """Pad text containing ANSI codes to target visible width."""
    diff = max(0, width - visible_len(text))
    if align == "right":
        return (" " * diff) + text
    if align == "center":
        left = diff // 2
        return (" " * left) + text + (" " * (diff - left))
    return text + (" " * diff)


def render_panel(
    title: str,
    lines: Sequence[str],
    *,
    width: Optional[int] = None,
    border_color: str = "36",
) -> str:
    """Render a rounded Unicode panel card around one or more lines."""
    content_lines = list(lines) or [dim("(empty)")]
    w = width or term_width()
    inner = max(20, w - 4)
    title_plain = _ANSI_RE.sub("", title)
    header_label = f" {bold(title)} " if title_plain else ""
    top_fill = max(2, (w - 2) - visible_len(header_label) - 1)
    top = colorize("╭─", border_color) + header_label + colorize("─" * top_fill + "╮", border_color)
    bottom = colorize("╰" + "─" * (w - 2) + "╯", border_color)
    body = []
    for raw in content_lines:
        clipped = truncate_ansi(str(raw), inner)
        padded = pad_ansi(clipped, inner)
        body.append(f"{colorize('│', border_color)} {padded} {colorize('│', border_color)}")
    return "\n".join([top, *body, bottom])


def render_kv_card(
    title: str,
    pairs: Sequence[Tuple[str, Any]],
    *,
    width: Optional[int] = None,
    border_color: str = "36",
) -> str:
    """Render aligned key-value pairs inside a rounded panel."""
    if not pairs:
        return render_panel(title, [dim("(no data)")], width=width, border_color=border_color)
    key_w = max(len(str(k)) for k, _ in pairs)
    lines = [f"{dim(str(k).ljust(key_w))}  {v if v not in (None, '') else dim('--')}" for k, v in pairs]
    return render_panel(title, lines, width=width, border_color=border_color)


def render_progress_bar(
    value: float,
    total: float,
    *,
    width: int = 16,
    fill_color: str = "32",
    show_pct: bool = True,
) -> str:
    """Render a compact Unicode progress bar like `████████░░░░ 67%`."""
    ratio = 0.0 if total <= 0 else max(0.0, min(1.0, float(value) / float(total)))
    filled = int(round(ratio * width))
    bar = colorize("█" * filled, fill_color) + dim("░" * (width - filled))
    if not show_pct:
        return bar
    return f"{bar} {int(round(ratio * 100)):3d}%"


def render_stat_grid(
    tiles: Sequence[Tuple[str, str, str]],
    *,
    width: Optional[int] = None,
) -> str:
    """Render side-by-side KPI stat cards from (label, value, color_code) tuples."""
    if not tiles:
        return ""
    total_w = width or term_width()
    n = len(tiles)
    gap = 1
    tile_w = max(16, (total_w - gap * (n - 1)) // n)
    if tile_w < 16 or n > 4:
        # Stack vertically on narrow terminals
        return "\n".join(render_panel(lbl, [colorize(bold(val), col)], width=total_w, border_color=col) for lbl, val, col in tiles)

    rendered_tiles: List[List[str]] = []
    for lbl, val, col in tiles:
        inner = tile_w - 4
        top_fill = max(1, tile_w - 2)
        top = colorize("╭" + "─" * top_fill + "╮", col)
        row1 = f"{colorize('│', col)} {pad_ansi(dim(truncate_ansi(lbl, inner)), inner)} {colorize('│', col)}"
        row2 = f"{colorize('│', col)} {pad_ansi(colorize(bold(truncate_ansi(val, inner)), col), inner)} {colorize('│', col)}"
        bot = colorize("╰" + "─" * top_fill + "╯", col)
        rendered_tiles.append([top, row1, row2, bot])

    return "\n".join((" " * gap).join(t[line_idx] for t in rendered_tiles) for line_idx in range(4))


def render_box_table(
    headers: List[str],
    rows: List[List[Any]],
    aligns: Optional[List[str]] = None,
    *,
    title: Optional[str] = None,
    border_color: str = "34",
) -> str:
    """Render tabular rows with rounded Unicode box borders."""
    if not rows:
        return render_panel(title or "Records", [dim("(no records)")], border_color=border_color)

    cols = len(headers)
    str_rows = [[str(cell) for cell in r] for r in rows]
    widths = [visible_len(h) for h in headers]
    for s_row in str_rows:
        for i in range(cols):
            if i < len(s_row):
                widths[i] = max(widths[i], visible_len(s_row[i]))

    aligns = aligns or ["left"] * cols

    def _rule(left: str, mid: str, right: str) -> str:
        segs = ["─" * (w + 2) for w in widths]
        return colorize(left + mid.join(segs) + right, border_color)

    hdr_cells = [f" {pad_ansi(bold(headers[i]), widths[i], aligns[i])} " for i in range(cols)]
    vbar = colorize("│", border_color)
    lines = []
    if title:
        lines.append(cyan(bold(title)))
    lines.append(_rule("╭", "┬", "╮"))
    lines.append(vbar + vbar.join(hdr_cells) + vbar)
    lines.append(_rule("├", "┼", "┤"))
    for s_row in str_rows:
        cells = [
            f" {pad_ansi(s_row[i] if i < len(s_row) else '', widths[i], aligns[i])} "
            for i in range(cols)
        ]
        lines.append(vbar + vbar.join(cells) + vbar)
    lines.append(_rule("╰", "┴", "╯"))
    return "\n".join(lines)


@contextmanager
def spinner(message: str, enabled: Optional[bool] = None) -> Iterator[None]:
    """Display a non-intrusive terminal spinner on stderr only when interactive TTY."""
    active = should_use_color(sys.stderr) if enabled is None else enabled
    if not active:
        yield
        return

    stop = threading.Event()
    frames = itertools.cycle("⠋⠙⠹⠸⠼⠴⠦⠧⠇⠏")

    def _spin() -> None:
        while not stop.is_set():
            sys.stderr.write(f"\r{cyan(next(frames))} {dim(message)}")
            sys.stderr.flush()
            stop.wait(0.08)
        sys.stderr.write("\r" + " " * (len(message) + 6) + "\r")
        sys.stderr.flush()

    t = threading.Thread(target=_spin, daemon=True)
    t.start()
    try:
        yield
    finally:
        stop.set()
        t.join(timeout=0.5)

"""Regenerated CSV view of the event log (spec v0.1.4 §2 principle 2, §5.2).

The JSONL log is truth; every view is a regenerated projection of it,
never a second source of truth. ``render_csv`` rebuilds the CSV from
the log on demand: one row per completed event line, in log order.
Only newline-terminated lines project: a trailing line with no
terminating newline is the signature of a holder killed mid-write
(PLAN v0.3.1 §2.1), not a completed append, so it is excluded — as
are terminated lines that do not parse as a JSON object (recovery
notes written by the append path), which are not events.

``write_view`` materializes the projection next to the log. An
existing view whose lines are a prefix of the fresh render's lines
was a faithful projection of an earlier state of the log: it is
stale, not edited, and is regenerated in place. That covers the
identical view and ordinary log growth — and a hand-deleted tail
row, which also satisfies the prefix property and is regenerated
back; the projection carries no information beyond the log, so
restoring it loses nothing. Any other difference is a manual edit:
the write raises ViewDivergenceError naming the first differing
line, and the existing file is left byte-for-byte untouched. The
edit is surfaced, never silently overwritten and never imported
as truth.
"""

from __future__ import annotations

import csv
import io
import json
from pathlib import Path

# The projection's columns, in order (spec v0.1.4 §5.2). ``detail``
# is rendered as compact JSON; every other column is a scalar cell.
COLUMNS = (
    "event_id",
    "type",
    "at",
    "actor",
    "process_id",
    "find_id",
    "queue_id",
    "run_id",
    "application_id",
    "evidence_source",
    "evidence_ref",
    "instruction_id",
    "corrects_event_id",
    "stage",
    "stage_status",
    "incomplete",
    "detail",
)


class ViewDivergenceError(Exception):
    """Raised when an existing CSV view differs from the regenerated one."""


def render_csv(log_path: str | Path) -> str:
    """Regenerate the CSV projection of the log at ``log_path``.

    Pure: reads the log, writes nothing. The header row is always
    present, even for an empty log. Null or absent scalars render as
    empty cells; ``detail`` renders as compact JSON with sorted keys,
    or as an empty cell when absent or null.

    Only newline-terminated lines are projected. The segment after
    the log's final newline is empty when the log ends cleanly, or
    an unterminated partial line — an unfinished write, per PLAN
    §2.1 — when it does not; either way it is not a completed line
    and never projects a row.
    """
    text = Path(log_path).read_text(encoding="utf-8")
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(COLUMNS)
    # split("\n") leaves one segment after the last newline: "" for
    # a cleanly terminated log, the partial tail for an unterminated
    # one. Dropping it projects exactly the terminated lines.
    for line in text.split("\n")[:-1]:
        try:
            record = json.loads(line)
        except ValueError:
            continue
        if not isinstance(record, dict):
            continue
        writer.writerow([_cell(record, column) for column in COLUMNS])
    return buffer.getvalue()


def write_view(log_path: str | Path, view_path: str | Path) -> None:
    """Write the regenerated CSV projection to ``view_path``.

    A missing view is created. An existing view identical to the
    fresh render is left unchanged. An existing view whose lines
    are a prefix of the fresh render's lines is stale — a faithful
    projection of an earlier state of the log — and is regenerated
    with the fresh render; this is how ordinary log growth updates
    the view. Any other existing view was manually edited: the
    write raises ViewDivergenceError naming the first differing
    line (1-based, the header is line 1) and the file is left
    byte-for-byte untouched.
    """
    fresh = render_csv(log_path)
    path = Path(view_path)
    if not path.exists():
        path.write_bytes(fresh.encode("utf-8"))
        return
    existing = path.read_bytes()
    if existing == fresh.encode("utf-8"):
        return
    existing_lines = _lines(existing.decode("utf-8", errors="replace"))
    fresh_lines = _lines(fresh)
    if _is_prefix(existing_lines, fresh_lines):
        # Stale, not edited: regenerate. A hand-deleted tail row
        # also lands here and is restored — the projection carries
        # no information beyond the log, so nothing is lost.
        path.write_bytes(fresh.encode("utf-8"))
        return
    line_no = _first_differing_line(existing_lines, fresh_lines)
    raise ViewDivergenceError(
        f"CSV view diverges from the log at line {line_no}; "
        "the view is a regenerated projection, so the discrepancy "
        "is surfaced rather than overwritten"
    )


def _cell(record: dict, column: str) -> str:
    value = record.get(column)
    if value is None:
        return ""
    if column == "detail":
        return json.dumps(value, sort_keys=True, separators=(",", ":"))
    if isinstance(value, str):
        return value
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


def _lines(text: str) -> list[str]:
    """Split ``text`` into its lines, without line terminators.

    A single trailing newline terminates the last line rather than
    starting a new one, so it does not yield a phantom empty line.
    """
    if text.endswith("\n"):
        text = text[:-1]
    if text == "":
        return []
    return text.split("\n")


def _is_prefix(lines: list[str], full: list[str]) -> bool:
    """True when ``lines`` matches the first ``len(lines)`` of ``full``."""
    return len(lines) <= len(full) and full[: len(lines)] == lines


def _first_differing_line(existing_lines: list[str], fresh_lines: list[str]) -> int:
    for index, (old, new) in enumerate(zip(existing_lines, fresh_lines)):
        if old != new:
            return index + 1
    # Every shared line matches: the first line beyond the shorter
    # list is where they diverge.
    return min(len(existing_lines), len(fresh_lines)) + 1

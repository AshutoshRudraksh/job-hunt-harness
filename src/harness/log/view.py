"""Regenerated CSV view of the event log (spec v0.1.4 §2 principle 2, §5.2).

The JSONL log is truth; every view is a regenerated projection of it,
never a second source of truth. ``render_csv`` rebuilds the CSV from
the log on demand: one row per event line, in log order. Lines that do
not parse as a JSON object (recovery notes written by the append path,
partial tails) are not events and are excluded.

``write_view`` materializes the projection next to the log. A view
that already matches the fresh render is left alone. A view that
differs — a manual edit, a stale copy — is a named discrepancy: the
write raises ViewDivergenceError naming the first differing line, and
the existing file is left byte-for-byte untouched. The edit is
surfaced, never silently overwritten and never imported as truth.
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
    """
    text = Path(log_path).read_text(encoding="utf-8")
    buffer = io.StringIO()
    writer = csv.writer(buffer, lineterminator="\n")
    writer.writerow(COLUMNS)
    for line in text.split("\n"):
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
    fresh render is left unchanged. An existing view that differs
    raises ViewDivergenceError naming the first differing line
    (1-based, the header is line 1) and is left byte-for-byte
    untouched.
    """
    fresh = render_csv(log_path)
    path = Path(view_path)
    if not path.exists():
        path.write_bytes(fresh.encode("utf-8"))
        return
    existing = path.read_bytes()
    if existing == fresh.encode("utf-8"):
        return
    line_no = _first_differing_line(existing.decode("utf-8", errors="replace"), fresh)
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


def _first_differing_line(existing: str, fresh: str) -> int:
    existing_lines = existing.split("\n")
    fresh_lines = fresh.split("\n")
    for index, (old, new) in enumerate(zip(existing_lines, fresh_lines)):
        if old != new:
            return index + 1
    # One text is a line-prefix of the other: the first line beyond
    # the shorter one is where they diverge.
    return min(len(existing_lines), len(fresh_lines)) + 1

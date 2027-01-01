"""Regenerated CSV view of the event log (spec v0.1.4 §2 principle 2, §5.2).

The JSONL log is truth; every view is a regenerated projection of it,
never a second source of truth. ``render_csv`` rebuilds the CSV from
the log on demand: one row per completed event line, in log order.
Only newline-terminated lines project: a trailing line with no
terminating newline is the signature of a holder killed mid-write
(PLAN v0.3.1 §2.1), not a completed append, so it is excluded — as
are terminated lines that do not parse as a JSON object (recovery
notes written by the append path), which are not events.

``write_view`` materializes the projection next to the log and
keeps a provenance sidecar beside it recording the hash of the
view bytes as last written. A differing view whose bytes still
match that record is exactly as ``write_view`` left it, so the
difference is ordinary log growth and the view is regenerated.
Any other difference — a hand edit, a deleted row, an emptied
file, or a missing or stale sidecar — cannot be proven innocent:
the write raises ViewDivergenceError naming the first differing
line, and both files are left byte-for-byte untouched. The edit
is surfaced, never silently overwritten and never imported
as truth.

Provenance is proven at read time, so regeneration re-verifies
the view immediately before the atomic swap that replaces it:
a concurrent human edit landing in between is detected and
surfaced the same way, never overwritten. An edit landing after
the swap is caught by the provenance check on the next call.
"""

from __future__ import annotations

import csv
import hashlib
import io
import json
import os
import tempfile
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

    Next to the view, ``write_view`` maintains a provenance sidecar
    (``str(view_path) + ".provenance"``, JSON) recording the
    SHA-256 of the view bytes as last written here.

    A missing view is created, with its sidecar. An existing view
    identical to the fresh render is left unchanged, and its
    sidecar is written or refreshed so it records those bytes. An
    existing view that differs from the fresh render is
    regenerated only when the sidecar's recorded hash matches the
    view's current bytes: the view is then exactly as
    ``write_view`` last left it, so the difference is ordinary log
    growth, not an edit.

    Every other difference fails closed. Judging by shape alone
    cannot distinguish staleness from damage — a view emptied by
    hand or missing its final row has the same shape as a stale
    one — so a view whose provenance does not check out (no
    sidecar, an unreadable or malformed sidecar, or a hash
    mismatch) is treated as manually edited: the write raises
    ViewDivergenceError naming the first differing line (1-based,
    the header is line 1) and leaves both the view and the sidecar
    byte-for-byte untouched. Provenance that cannot prove the view
    untouched never regenerates over it.

    The provenance proof is taken when the view is read, but the
    regeneration happens later, and no lock can close that gap:
    a human editor is unaware of any lock ``write_view`` might
    hold and does not take it. So on the regenerate path the view
    is re-read and compared with the bytes the decision was based
    on, immediately before the write. If the bytes moved, the
    write raises ViewDivergenceError naming the first differing
    line between the view now on disk and the fresh render, and
    leaves both files untouched — the concurrent edit is surfaced,
    never overwritten. Detection at the last moment before the
    swap is the contract; the swap itself is atomic (a temp file
    in the same directory, fsynced, then ``os.replace``), as is
    the sidecar write that follows it, and an edit landing after
    the swap changes the view's hash, so the provenance check
    catches it on the next call.
    """
    fresh = render_csv(log_path).encode("utf-8")
    path = Path(view_path)
    sidecar = Path(str(path) + ".provenance")
    if not path.exists():
        _write_atomically(path, fresh)
        _write_sidecar(sidecar, fresh)
        return
    existing = path.read_bytes()
    if existing == fresh:
        # Nothing to regenerate; make sure provenance records the
        # bytes now on disk.
        if _recorded_view_hash(sidecar) != hashlib.sha256(existing).hexdigest():
            _write_sidecar(sidecar, existing)
        return
    if _recorded_view_hash(sidecar) == hashlib.sha256(existing).hexdigest():
        # Untouched since write_view last wrote it, as of the read
        # above: the difference is pure log growth. Re-verify the
        # view has not moved since that read — a concurrent edit
        # landing in between must surface, not be overwritten —
        # then regenerate atomically and record the new bytes.
        current = path.read_bytes()
        if current != existing:
            raise _divergence_error(current, fresh)
        _write_atomically(path, fresh)
        _write_sidecar(sidecar, fresh)
        return
    raise _divergence_error(existing, fresh)


def _divergence_error(existing: bytes, fresh: bytes) -> ViewDivergenceError:
    """The named-discrepancy error for a view that may not be overwritten."""
    existing_lines = _lines(existing.decode("utf-8", errors="replace"))
    fresh_lines = _lines(fresh.decode("utf-8"))
    line_no = _first_differing_line(existing_lines, fresh_lines)
    return ViewDivergenceError(
        f"CSV view diverges from the log at line {line_no}; "
        "the view is a regenerated projection, so the discrepancy "
        "is surfaced rather than overwritten"
    )


def _write_atomically(path: Path, data: bytes) -> None:
    """Write ``data`` to ``path`` atomically.

    The bytes go to a temp file in the same directory, are
    fsynced, and are then moved over ``path`` with ``os.replace``,
    so a concurrent reader sees the old file or the new one, never
    a torn write. The temp file is removed on any failure, so no
    strays are left behind.
    """
    fd, tmp_name = tempfile.mkstemp(
        dir=str(path.parent), prefix=path.name + ".", suffix=".tmp"
    )
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(tmp_name, path)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def _write_sidecar(sidecar: Path, view_bytes: bytes) -> None:
    """Record ``view_bytes``' hash as the view's provenance."""
    payload = {"view_sha256": hashlib.sha256(view_bytes).hexdigest()}
    _write_atomically(sidecar, (json.dumps(payload) + "\n").encode("utf-8"))


def _recorded_view_hash(sidecar: Path) -> str | None:
    """The view hash recorded in ``sidecar``, or None.

    None when the sidecar is missing, unreadable, malformed, or
    records no string hash — provenance that cannot be read cannot
    prove anything, so callers treat it as absent and fail closed.
    """
    try:
        data = json.loads(sidecar.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(data, dict):
        return None
    digest = data.get("view_sha256")
    return digest if isinstance(digest, str) else None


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


def _first_differing_line(existing_lines: list[str], fresh_lines: list[str]) -> int:
    for index, (old, new) in enumerate(zip(existing_lines, fresh_lines)):
        if old != new:
            return index + 1
    # Every shared line matches: the first line beyond the shorter
    # list is where they diverge.
    return min(len(existing_lines), len(fresh_lines)) + 1

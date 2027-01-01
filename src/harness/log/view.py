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

Regeneration also preserves what it replaces. Just before the
swap, the current view is hardlinked to a ``.pre-swap`` backup
and the sidecar records the hash of the bytes observed at that
moment. An in-place edit landing inside the swap window rewrites
the shared inode, so it survives under the backup name even
though the view path moves on to the fresh render; the next
``write_view`` call checks the backup against the recorded hash
before anything else and, on a mismatch, raises
ViewDivergenceError naming the backup as where the overwritten
edit is preserved. A backup whose bytes still match the record
proves no edit was clobbered and is simply removed. The
guarantee has one stated bound: a rename-style editor save that
both begins and completes between the final re-read and the
rename cannot be detected by any POSIX implementation; every
edit at every other observation point is detected, and in-place
edits are preserved outright.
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
    SHA-256 of the view bytes as last written here, and — once a
    regeneration swap has occurred — the SHA-256 of the view bytes
    observed just before that swap.

    Before anything else, a leftover pre-swap backup
    (``str(view_path) + ".pre-swap"``) is reconciled: if its bytes
    no longer match the sidecar's recorded pre-swap hash, an
    in-place edit landed inside the previous swap window and was
    overwritten in the view, but its bytes survive in the backup —
    the call raises ViewDivergenceError naming the backup as
    where the overwritten edit is preserved, and changes nothing.
    A backup that still matches proves no edit was clobbered and
    is removed. A backup whose recorded hash is missing or
    unreadable fails closed the same way: raise, change nothing.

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

    Even the last-moment re-read leaves the swap itself unguarded:
    an in-place edit landing after it, before ``os.replace``
    completes, would be overwritten — and silently, because the
    post-swap view matches its new sidecar. So the regenerate
    path first hardlinks the current view to the ``.pre-swap``
    backup: the backup is a second name for the view's inode, so
    an in-place edit in the swap window rewrites the bytes the
    backup name reads too, and survives the swap there. The
    sidecar records the observed bytes' hash as
    ``pre_swap_sha256`` alongside the new ``view_sha256``, and the
    start-of-call reconciliation above detects the clobbered edit
    on the next call and preserves it. If the filesystem cannot
    create the hardlink, the write fails closed with
    ViewDivergenceError rather than swapping unprotected. The one
    residue no POSIX implementation can close is a rename-style
    editor save that both begins and completes between the final
    re-read and the rename; that bound is stated, not hidden.
    """
    path = Path(view_path)
    sidecar = Path(str(path) + ".provenance")
    backup = Path(str(path) + ".pre-swap")
    _check_pre_swap_backup(backup, sidecar)
    fresh = render_csv(log_path).encode("utf-8")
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
        # then preserve the observed bytes under the backup name,
        # regenerate atomically, and record both hashes.
        current = path.read_bytes()
        if current != existing:
            raise _divergence_error(current, fresh)
        pre_swap_sha256 = hashlib.sha256(current).hexdigest()
        _create_pre_swap_backup(path, backup)
        _write_atomically(path, fresh)
        _write_sidecar(sidecar, fresh, pre_swap_sha256)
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


def _write_sidecar(
    sidecar: Path, view_bytes: bytes, pre_swap_sha256: str | None = None
) -> None:
    """Record the view's provenance in ``sidecar``.

    ``view_sha256`` is the hash of the view bytes as last written;
    ``pre_swap_sha256`` is the hash of the view bytes observed
    just before the most recent regeneration swap — the bytes the
    ``.pre-swap`` backup linked at creation — or null when no
    swap has occurred.
    """
    payload = {
        "view_sha256": hashlib.sha256(view_bytes).hexdigest(),
        "pre_swap_sha256": pre_swap_sha256,
    }
    _write_atomically(sidecar, (json.dumps(payload) + "\n").encode("utf-8"))


def _check_pre_swap_backup(backup: Path, sidecar: Path) -> None:
    """Reconcile a leftover pre-swap backup, if one exists.

    A backup whose current bytes still hash to the sidecar's
    recorded ``pre_swap_sha256`` proves no edit was clobbered by
    the swap that left it: it is removed and the call proceeds.
    Any other backup — its bytes moved (an in-place edit landed
    in the swap window and was overwritten in the view), or its
    provenance record is missing or unreadable — raises
    ViewDivergenceError naming the backup as where the
    overwritten edit is preserved, and changes nothing.
    """
    if not backup.exists():
        return
    recorded = _recorded_pre_swap_hash(sidecar)
    if recorded is None:
        raise ViewDivergenceError(
            f"a pre-swap backup of the CSV view exists at {backup}, "
            "but its provenance record is missing or unreadable; "
            "the backup is surfaced rather than discarded"
        )
    if hashlib.sha256(backup.read_bytes()).hexdigest() != recorded:
        raise ViewDivergenceError(
            "an edit to the CSV view landed during the previous "
            "regeneration's swap window and was overwritten in the "
            f"view; the overwritten edit is preserved in {backup} "
            "and is surfaced rather than discarded"
        )
    backup.unlink()


def _create_pre_swap_backup(view: Path, backup: Path) -> None:
    """Hardlink ``view`` to ``backup``, replacing any previous backup.

    The backup is a second name for the view's inode, so an
    in-place edit landing in the swap window stays readable
    through it after the swap replaces the view path. Fails
    closed: if the hardlink cannot be created, ViewDivergenceError
    is raised rather than swapping without preservation.
    """
    try:
        backup.unlink(missing_ok=True)
        os.link(view, backup)
    except OSError as exc:
        raise ViewDivergenceError(
            f"cannot preserve the CSV view's pre-swap bytes at "
            f"{backup} ({exc}); the view is not regenerated "
            "without preservation"
        ) from exc


def _sidecar_record(sidecar: Path) -> dict | None:
    """The sidecar's parsed JSON object, or None if unusable.

    None when the sidecar is missing, unreadable, or malformed —
    provenance that cannot be read cannot prove anything, so
    callers treat it as absent and fail closed.
    """
    try:
        data = json.loads(sidecar.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _recorded_view_hash(sidecar: Path) -> str | None:
    """The ``view_sha256`` recorded in ``sidecar``, or None."""
    record = _sidecar_record(sidecar)
    if record is None:
        return None
    digest = record.get("view_sha256")
    return digest if isinstance(digest, str) else None


def _recorded_pre_swap_hash(sidecar: Path) -> str | None:
    """The ``pre_swap_sha256`` recorded in ``sidecar``, or None."""
    record = _sidecar_record(sidecar)
    if record is None:
        return None
    digest = record.get("pre_swap_sha256")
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

"""S1 regression tests, piece 11 (Wabi's re-audit of PRs #8-#10,
filed Dec 31, 2026, reproduced with script + raw output; spec
v0.1.4 §5.2; PLAN v0.3.1 §3 S1): piece 9's prefix rule cannot tell
a stale view from a manually damaged one.

Piece 9 taught write_view to regenerate a view whose lines are a
prefix of the fresh render, so ordinary log growth updates the view
instead of raising forever. But a view emptied to zero bytes by
hand, or with its final row deleted by hand, is also a prefix of
the fresh render — so write_view silently regenerates over the
human's edit. §5.2 requires a manual edit to surface as a named
discrepancy; it is never silently discarded. The piece 9 header
recorded the opposite reasoning for tail deletion ("the projection
carries no information beyond the log, so restoring it loses
nothing"); this piece SUPERSEDES that reasoning. Losing nothing is
not the test — surfacing the edit is.

DESIGN RESOLUTION — the S1 piece 11 implementation patch is
written against these tests. The contract:

    write_view keeps a provenance sidecar at str(view_path) +
    ".provenance" (JSON: {"view_sha256": "<hex digest of the view
    bytes as last written by write_view>"}). On each write_view
    call:
    - View file missing → write the fresh render and the sidecar.
    - View present and equal to the fresh render → nothing to
      write; ensure the sidecar records the current bytes
      (write/refresh it) and return.
    - View present, differs from the fresh render, and a sidecar
      exists whose recorded hash matches the view's current bytes
      → the view is exactly as write_view last left it, so the
      difference is pure log growth: write the fresh render and
      update the sidecar.
    - Otherwise (no sidecar, or the sidecar's hash does not match
      the view's current bytes — a human touched it, or provenance
      is lost) → raise ViewDivergenceError naming the first
      differing 1-based line between the existing view and the
      fresh render, and leave BOTH files untouched. Fail closed:
      provenance that cannot prove the view untouched never
      regenerates over it.

Note on pre-fix behavior (verified by running the current code,
not assumed): tests 1, 2, 4, and 5 fail pre-fix — an emptied view
and a tail-deleted view are silently regenerated, no sidecar is
ever written, and growth after provenance loss regenerates like
any growth. Tests 3 and 6 already pass pre-fix and are kept as
guards: test 3 pins that piece 9's growth regeneration survives
under provenance, and test 6 pins that a hand edit to a retained
line still raises with its line named.

Every event line here is appended through the real append_line and
carries exactly one valid subject (find_id "find-1") and actor
"claude", with human_role="ashutosh", so the gates from pieces 2
to 5 never fire; only the view and its sidecar are under test. The
hand edits are made directly to the view file, because write_view
by construction never produces them.

No mocks: every test runs against the real filesystem (pytest
tmp_path), the real append_line, and the real view module.
"""

import hashlib
import json
from pathlib import Path

import pytest

from harness.log.append import append_line
from harness.log.view import ViewDivergenceError, render_csv, write_view


def _append(log, **fields):
    event = {"type": "note", "actor": "claude", "find_id": "find-1"}
    event.update(fields)
    append_line(log, json.dumps(event), human_role="ashutosh")
    return event


def _make_log(tmp_path, count):
    log = tmp_path / "events.jsonl"
    for index in range(1, count + 1):
        _append(
            log,
            event_id=f"evt-{index}",
            at=f"2026-12-31T10:0{index}:00-08:00",
        )
    return log


def _sidecar(view):
    return Path(str(view) + ".provenance")


def _snapshot(path):
    return path.read_bytes() if path.exists() else None


def test_emptied_view_raises(tmp_path):
    log = _make_log(tmp_path, 2)
    view = tmp_path / "events.csv"
    write_view(log, view)
    sidecar_before = _snapshot(_sidecar(view))

    # A human empties the view by hand: zero bytes. An empty view
    # is a prefix of every render, so the piece 9 rule regenerates
    # over the edit without a word.
    view.write_bytes(b"")

    with pytest.raises(ViewDivergenceError) as excinfo:
        write_view(log, view)
    # The first line of the render is the first line the emptied
    # view diverges at (the header is line 1).
    assert "line 1" in str(excinfo.value)
    # The edit is surfaced, not discarded: both files untouched.
    assert view.read_bytes() == b""
    assert _snapshot(_sidecar(view)) == sidecar_before


def test_deleted_tail_row_raises(tmp_path):
    log = _make_log(tmp_path, 3)
    view = tmp_path / "events.csv"
    write_view(log, view)
    assert len(view.read_text().splitlines()) == 4  # header + 3 rows

    # A human deletes the view's final row by hand. What remains is
    # still a prefix of the fresh render, so the piece 9 rule
    # regenerates the row back silently.
    lines = view.read_text().splitlines()
    view.write_text("\n".join(lines[:-1]) + "\n")
    edited_bytes = view.read_bytes()
    sidecar_before = _snapshot(_sidecar(view))

    with pytest.raises(ViewDivergenceError) as excinfo:
        write_view(log, view)
    # The deleted row is the first line beyond the edited view.
    assert "line 4" in str(excinfo.value)
    assert view.read_bytes() == edited_bytes
    assert _snapshot(_sidecar(view)) == sidecar_before


def test_growth_still_regenerates(tmp_path):
    log = _make_log(tmp_path, 2)
    view = tmp_path / "events.csv"
    write_view(log, view)
    assert len(view.read_text().splitlines()) == 3  # header + 2 rows

    _append(log, event_id="evt-3", at="2026-12-31T10:10:00-08:00")

    # Guard: piece 9's behavior is preserved under provenance. The
    # view on disk is exactly as write_view last left it, so the
    # difference is pure log growth and the rebuild regenerates.
    write_view(log, view)
    assert view.read_text() == render_csv(log)
    assert len(view.read_text().splitlines()) == 4  # header + 3 rows


def test_sidecar_written_and_second_write_clean(tmp_path):
    log = _make_log(tmp_path, 2)
    view = tmp_path / "events.csv"
    write_view(log, view)

    # The first write records provenance: the sidecar exists and
    # its hash is the digest of the view bytes as written.
    sidecar = _sidecar(view)
    assert sidecar.exists()
    recorded = json.loads(sidecar.read_text(encoding="utf-8"))
    assert recorded["view_sha256"] == hashlib.sha256(
        view.read_bytes()
    ).hexdigest()

    # A second write with no log change succeeds and changes
    # nothing in the view.
    view_bytes = view.read_bytes()
    write_view(log, view)
    assert view.read_bytes() == view_bytes


def test_missing_sidecar_fails_closed(tmp_path):
    log = _make_log(tmp_path, 2)
    view = tmp_path / "events.csv"
    write_view(log, view)
    view_bytes = view.read_bytes()

    # Provenance is lost by hand, then the log grows normally.
    # Without the sidecar, growth cannot be proven innocent — the
    # difference might be an edit — so the rebuild fails closed.
    _sidecar(view).unlink(missing_ok=True)
    _append(log, event_id="evt-3", at="2026-12-31T10:10:00-08:00")

    with pytest.raises(ViewDivergenceError):
        write_view(log, view)
    assert view.read_bytes() == view_bytes


def test_hand_edit_still_raises(tmp_path):
    log = _make_log(tmp_path, 2)
    view = tmp_path / "events.csv"
    write_view(log, view)

    # Guard: a hand edit to a cell in the first data row (line 2:
    # the header is line 1) still surfaces as a named discrepancy
    # under provenance, exactly as it did under the prefix rule.
    lines = view.read_text().split("\n")
    assert lines[1].startswith("evt-1,")
    lines[1] = lines[1].replace("evt-1", "evt-9", 1)
    view.write_text("\n".join(lines))
    edited_bytes = view.read_bytes()

    with pytest.raises(ViewDivergenceError) as excinfo:
        write_view(log, view)
    assert "line 2" in str(excinfo.value)
    assert view.read_bytes() == edited_bytes

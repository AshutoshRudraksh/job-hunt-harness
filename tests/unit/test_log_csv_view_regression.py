"""S1 regression tests, piece 9 (Wabi's shift-left filing on PR #6,
head c4afa5d, reproduced with script + raw output; PLAN v0.3.1 §2.1;
spec v0.1.4 §5.2): two defects in the CSV view built in piece 6.

Defect 1 — the view projects an unfinished write. render_csv projects
a trailing unterminated JSON line as if it were a completed event.
But per PLAN §2.1, a line without a terminating newline is the
signature of a holder killed mid-write — not a completed append — and
append_line's recovery later quarantines those bytes into a recovery
note, so the projected row silently vanishes. The view must only
project completed (newline-terminated) lines.

Defect 2 — the view can never be updated after growth. write_view
raises ViewDivergenceError after NORMAL log growth: once a view is
written, any later append makes the on-disk view differ from a fresh
render, so the view can never be updated again and stays stale
forever. The §5.2 divergence rule exists to catch manual edits, not
growth.

DESIGN RESOLUTION — the S1 piece 9 implementation patch is written
against these tests. The contract:

    - render_csv ignores a trailing line that is not terminated by
      "\n" (the file's final segment when the content does not end
      with a newline); all terminated lines project exactly as
      before.
    - write_view compares the existing view against the fresh render
      line by line: if the existing view's lines are a prefix of the
      fresh render's lines (the view was a faithful projection of an
      earlier state of the log — including identical, and including
      header-only), the view is stale, not edited: write the fresh
      render and return. Otherwise raise ViewDivergenceError naming
      the first differing 1-based line number and leave the file
      byte-for-byte untouched. (A hand-deleted tail row also
      satisfies the prefix property and is regenerated back — the
      projection carries no information beyond the log, so restoring
      it loses nothing; an edit to any retained line breaks the
      prefix and still raises. Record this reasoning in the header.)

Note on pre-fix behavior (verified by running the current code, not
assumed): tests 1 and 3 fail pre-fix — render_csv returns the
unterminated tail as a row, and write_view raises after ordinary log
growth. Tests 2, 4, and 5 already pass pre-fix and are kept as
guards: test 2 pins that a tail quarantined by recovery stays out of
the projection, test 4 pins that a hand-added row still raises, and
test 5 pins that an edit to a retained line still raises even when
the log has also grown — the growth rule must not launder any of
them once it lands.

Every event line here is appended through the real append_line and
carries exactly one valid subject (find_id "find-1") and actor
"claude", with human_role="ashutosh", so the gates from pieces 2 to 5
never fire; only the view is under test. Raw tails are written
directly to the log file, because append_line by construction never
leaves an unterminated line behind.

No mocks: every test runs against the real filesystem (pytest
tmp_path), the real append_line, and the real view module.
"""

import csv
import io
import json

import pytest

from harness.log.append import append_line
from harness.log.view import ViewDivergenceError, render_csv, write_view

COLUMNS = [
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
]


def _append(log, **fields):
    event = {"type": "note", "actor": "claude", "find_id": "find-1"}
    event.update(fields)
    append_line(log, json.dumps(event), human_role="ashutosh")
    return event


def _write_raw_tail(log, **fields):
    """Write one valid event line directly, with NO trailing newline:
    the on-disk signature of a holder killed mid-write (PLAN §2.1)."""
    event = {"type": "note", "actor": "claude", "find_id": "find-1"}
    event.update(fields)
    with open(log, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(event))
    return event


def _rendered_event_ids(log):
    rows = list(csv.reader(io.StringIO(render_csv(log))))
    assert rows[0] == COLUMNS
    return [row[0] for row in rows[1:]]


def _two_event_log(tmp_path):
    log = tmp_path / "events.jsonl"
    _append(log, event_id="evt-1", at="2026-12-31T10:00:00-08:00")
    _append(log, event_id="evt-2", at="2026-12-31T10:05:00-08:00")
    return log


def test_unterminated_tail_not_projected(tmp_path):
    log = _two_event_log(tmp_path)
    _write_raw_tail(log, event_id="evt-3", at="2026-12-31T10:10:00-08:00")
    assert not log.read_bytes().endswith(b"\n")

    rows = list(csv.reader(io.StringIO(render_csv(log))))

    # Header + exactly the 2 completed events; the unterminated tail
    # is not a completed append and projects no row.
    assert rows[0] == COLUMNS
    assert len(rows) == 3
    assert [row[0] for row in rows[1:]] == ["evt-1", "evt-2"]


def test_unterminated_tail_after_recovery_still_not_a_row(tmp_path):
    log = _two_event_log(tmp_path)
    _write_raw_tail(log, event_id="evt-3", at="2026-12-31T10:10:00-08:00")

    # The next real append runs recovery: the tail bytes are
    # quarantined verbatim into a recovery note, never completed.
    _append(log, event_id="evt-4", at="2026-12-31T10:15:00-08:00")
    assert b"recovery: partial tail preserved: " in log.read_bytes()
    assert b"evt-3" in log.read_bytes()  # preserved in the note only

    # The projection shows the 2 original events + the new event, and
    # no row for the quarantined tail event.
    assert _rendered_event_ids(log) == ["evt-1", "evt-2", "evt-4"]


def test_write_view_regenerates_after_log_growth(tmp_path):
    log = _two_event_log(tmp_path)
    view = tmp_path / "events.csv"
    write_view(log, view)
    assert len(view.read_text().splitlines()) == 3  # header + 2 rows

    _append(log, event_id="evt-3", at="2026-12-31T10:10:00-08:00")

    # The on-disk view is a faithful projection of an earlier state
    # of the log — stale, not edited — so the rebuild regenerates it
    # instead of raising.
    write_view(log, view)
    assert view.read_text() == render_csv(log)
    assert _rendered_event_ids(log) == ["evt-1", "evt-2", "evt-3"]
    assert len(view.read_text().splitlines()) == 4  # header + 3 rows


def test_write_view_added_row_still_raises(tmp_path):
    log = _two_event_log(tmp_path)
    view = tmp_path / "events.csv"
    write_view(log, view)

    # Hand-append a fabricated row to the VIEW file (line 4: the
    # header is line 1, the two data rows are lines 2 and 3). The
    # existing view is no longer a prefix of the fresh render.
    lines = view.read_text().splitlines()
    assert lines[2].startswith("evt-2,")
    fabricated = lines[2].replace("evt-2", "evt-fake", 1)
    view.write_text(view.read_text() + fabricated + "\n")
    edited_bytes = view.read_bytes()

    with pytest.raises(ViewDivergenceError) as excinfo:
        write_view(log, view)
    # The first line beyond the fresh render is the named discrepancy.
    assert "line 4" in str(excinfo.value)
    assert view.read_bytes() == edited_bytes


def test_manual_edit_still_raises_after_growth_rule(tmp_path):
    log = _two_event_log(tmp_path)
    view = tmp_path / "events.csv"
    write_view(log, view)

    # Hand-edit one cell in the first data row (line 2: the header is
    # line 1).
    lines = view.read_text().split("\n")
    assert lines[1].startswith("evt-1,")
    lines[1] = lines[1].replace("evt-1", "evt-9", 1)
    view.write_text("\n".join(lines))
    edited_bytes = view.read_bytes()

    # The log then grows normally. Growth must not launder the edit:
    # the edited line breaks the prefix property, so the rebuild
    # still raises and names the edited line.
    _append(log, event_id="evt-3", at="2026-12-31T10:10:00-08:00")

    with pytest.raises(ViewDivergenceError) as excinfo:
        write_view(log, view)
    assert "line 2" in str(excinfo.value)
    assert view.read_bytes() == edited_bytes

"""S1 gating cases, piece 6 (spec v0.1.4 §2 principle 2 "The log is
truth; every view is regenerated", §5.2; PLAN v0.3.1 §3 S1 gating
case "manual edit to the CSV view surfaces as a named discrepancy"):
§5.2 makes CSV views regenerated projections of the JSONL log, never
a second source of truth. A manual edit to a view is detected at the
next rebuild and surfaced as a named discrepancy; the edit is never
silently discarded and never imported as truth. This piece builds
the projection and the divergence check.

TARGET API — the S1 piece 6 implementation patch is written against
these tests. The spec names no module for the view, so this extends
the log core's conventions. The contract:

    New module src/harness/log/view.py exposing:

    - render_csv(log_path) -> str: pure regeneration. Reads the
      JSONL log; one row per event line (a JSON object), in log
      order. Non-JSON lines (e.g. recovery notes) are excluded from
      the projection. Columns, in this order: event_id, type, at,
      actor, process_id, find_id, queue_id, run_id, application_id,
      evidence_source, evidence_ref, instruction_id,
      corrects_event_id, stage, stage_status, incomplete, detail.
      Null or absent scalar -> empty cell. detail (an object) ->
      compact JSON with sorted keys; absent/null detail -> empty
      cell. Header row always present, even for an empty log. Line
      terminator "\\n".

    - write_view(log_path, view_path) -> None: regenerates and
      writes the CSV. If view_path does not exist, write it. If it
      exists and is byte-identical to the fresh render, succeed
      without changing it. If it exists and differs, raise
      ViewDivergenceError and leave the existing file byte-for-byte
      untouched — the discrepancy is surfaced, never silently
      overwritten.

    - ViewDivergenceError: defined in harness.log.view, re-exported
      from harness.log; its message names the first differing line
      number (1-based, counting the header as line 1) so the
      discrepancy is named, not just detected.

Note on pre-implementation behavior: harness.log.view does not exist
yet, so this file fails at collection pre-implementation
(ModuleNotFoundError).

Every event line here is appended through the real append_line and
carries exactly one valid subject (find_id "find-1") and actor
"claude", with human_role="ashutosh", so the gates from pieces 2 to
5 never fire; only the view is under test.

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

HEADER_LINE = ",".join(COLUMNS)


def _append(log, **fields):
    event = {"type": "note", "actor": "claude", "find_id": "find-1"}
    event.update(fields)
    append_line(log, json.dumps(event), human_role="ashutosh")
    return event


def _three_event_log(tmp_path):
    log = tmp_path / "events.jsonl"
    _append(
        log,
        event_id="evt-1",
        at="2026-12-31T10:00:00-08:00",
        detail={"b": 2, "a": 1},
    )
    _append(
        log,
        event_id="evt-2",
        type="stage_reached",
        at="2026-12-31T10:05:00-08:00",
        stage="applied",
        stage_status="held",
        evidence_source="tracker",
        evidence_ref="ref-2",
    )
    _append(
        log,
        event_id="evt-3",
        type="correction",
        at="2026-12-31T10:10:00-08:00",
        corrects_event_id="evt-1",
        detail={"note": "fixed"},
    )
    return log


def test_render_csv_projects_events_in_order(tmp_path):
    log = _three_event_log(tmp_path)
    rendered = render_csv(log)
    assert rendered.endswith("\n")
    rows = list(csv.reader(io.StringIO(rendered)))
    assert rows[0] == COLUMNS
    assert len(rows) == 4
    by_column = [dict(zip(COLUMNS, row)) for row in rows[1:]]

    first, second, third = by_column
    assert [row["event_id"] for row in by_column] == ["evt-1", "evt-2", "evt-3"]

    assert first["type"] == "note"
    assert first["at"] == "2026-12-31T10:00:00-08:00"
    assert first["actor"] == "claude"
    assert first["find_id"] == "find-1"
    assert first["detail"] == '{"a":1,"b":2}'
    # Absent scalars render as empty cells.
    assert first["process_id"] == ""
    assert first["stage"] == ""
    assert first["corrects_event_id"] == ""
    assert first["incomplete"] == ""

    assert second["type"] == "stage_reached"
    assert second["stage"] == "applied"
    assert second["stage_status"] == "held"
    assert second["evidence_source"] == "tracker"
    assert second["evidence_ref"] == "ref-2"
    # Absent detail renders as an empty cell.
    assert second["detail"] == ""

    assert third["type"] == "correction"
    assert third["corrects_event_id"] == "evt-1"
    assert third["detail"] == '{"note":"fixed"}'


def test_write_view_creates_file_matching_render(tmp_path):
    log = _three_event_log(tmp_path)
    view = tmp_path / "events.csv"
    write_view(log, view)
    assert view.read_text() == render_csv(log)


def test_manual_edit_surfaces_as_named_discrepancy(tmp_path):
    log = tmp_path / "events.jsonl"
    _append(log, event_id="evt-1", at="2026-12-31T10:00:00-08:00")
    _append(log, event_id="evt-2", at="2026-12-31T10:05:00-08:00")
    view = tmp_path / "events.csv"
    write_view(log, view)

    # Hand-edit one cell in the second data row (line 3: the header
    # is line 1, the first data row is line 2).
    lines = view.read_text().split("\n")
    assert lines[2].startswith("evt-2,")
    lines[2] = lines[2].replace("evt-2", "evt-9", 1)
    view.write_text("\n".join(lines))
    edited_bytes = view.read_bytes()

    with pytest.raises(ViewDivergenceError) as excinfo:
        write_view(log, view)
    assert "3" in str(excinfo.value)
    # The edited file is left byte-for-byte untouched: the edit is
    # surfaced, never silently overwritten.
    assert view.read_bytes() == edited_bytes


def test_write_view_idempotent_when_view_matches(tmp_path):
    log = _three_event_log(tmp_path)
    view = tmp_path / "events.csv"
    write_view(log, view)
    before = view.read_bytes()
    write_view(log, view)
    assert view.read_bytes() == before


def test_empty_log_renders_header_only(tmp_path):
    log = tmp_path / "events.jsonl"
    log.write_bytes(b"")
    assert render_csv(log) == HEADER_LINE + "\n"

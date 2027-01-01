"""S1 regression tests, piece 12 (Wabi's re-audit of PR #11, filed
Dec 31, 2026, reproduced; spec v0.1.4 §5.2; PLAN v0.3.1 §3 S1):
piece 11's provenance check leaves a window in which a concurrent
human edit is still silently overwritten.

Piece 11 taught write_view to prove, via the provenance sidecar,
that the view on disk is exactly as it last left it before
regenerating over it. But the proof is taken at read time: the
view is read, verified against the sidecar, and only then written.
A human edit that lands DURING that window — after the read,
before the write — is overwritten by the rebuild without ever
being seen, let alone surfaced. §5.2 requires a manual edit to
surface as a named discrepancy; it is never silently discarded.
A writer lock cannot close this window, because the human editor
is unaware of the lock and does not take it. The fix is
re-verification: check the view again immediately before writing,
and refuse if it moved.

DESIGN RESOLUTION — the S1 piece 12 implementation patch is
written against these tests. The contract:

    - write_view reads the view file's bytes through
      pathlib.Path.read_bytes. Immediately before writing a
      regenerated view, it re-reads the view file's bytes the
      same way and compares them with the bytes its provenance
      decision was based on. If they differ, it raises
      ViewDivergenceError and leaves the view and sidecar
      untouched — the concurrent edit is surfaced, never
      overwritten.
    - The regenerated view is written atomically (temp file in
      the same directory + os.replace), and the sidecar is
      written after the view, also atomically. An edit landing
      after the successful write is caught by the provenance
      check on the next write_view call, as before.
    - All piece 6/9/11 behaviors are unchanged when no
      concurrent edit occurs.

Note on pre-fix behavior (verified by running the current code,
not assumed): test 1 fails pre-fix — the current write_view reads
the view exactly once, so there is no second read for the
interleaving to land in; the rebuild proceeds on the strength of
the single read's provenance check and returns normally, having
overwritten the view with the fresh render, and the test fails
with DID NOT RAISE. That is the defect in miniature: any edit
arriving after the one read is invisible to the rebuild. Test 2
already passes pre-fix and is kept as a guard: without a
concurrent edit, growth still regenerates.

Every event line here is appended through the real append_line
and carries exactly one valid subject (find_id "find-1") and
actor "claude", with human_role="ashutosh", so the gates from
pieces 2 to 5 never fire; only the view and its sidecar are
under test.

No mocks of the code under test: every test runs against the
real filesystem (pytest tmp_path), the real append_line, and the
real view module. The single patch is pathlib.Path.read_bytes —
a stdlib seam used only as the interleaving injector, in the
spirit of piece 1's os.ftruncate wrap: it lets a "human edit"
land at one exact, deterministic point inside the real
write_view call (on the second read of the view file), instead
of racing a clock.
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


def _arm_concurrent_edit(monkeypatch, view):
    """Patch Path.read_bytes so a human edit lands mid-write_view.

    Reads of the view file are counted. The first read returns the
    real bytes untouched — write_view's provenance decision is
    based on them. On the SECOND read of the view file, a human
    edit (a changed cell in the first data row) is first written
    into the view file, and the real — now edited — bytes are
    returned: the edit has landed after the decision read and
    before any write, exactly the window Wabi reproduced. Every
    other read delegates to the real read_bytes. Returns the
    shared state dict; set state["armed"] = False to stop the
    interleaving before asserting on the files.
    """
    real_read_bytes = Path.read_bytes
    state = {"armed": True, "view_reads": 0}

    def interleaved_read_bytes(self):
        if state["armed"] and str(self) == str(view):
            state["view_reads"] += 1
            if state["view_reads"] == 2:
                current = real_read_bytes(self)
                lines = current.split(b"\n")
                assert lines[1].startswith(b"evt-1,")
                lines[1] = lines[1].replace(b"evt-1", b"evt-9", 1)
                self.write_bytes(b"\n".join(lines))
        return real_read_bytes(self)

    monkeypatch.setattr(Path, "read_bytes", interleaved_read_bytes)
    return state


def test_concurrent_edit_during_rebuild_raises_and_survives(
    tmp_path, monkeypatch
):
    log = _make_log(tmp_path, 2)
    view = tmp_path / "events.csv"
    write_view(log, view)
    pre_edit_view = view.read_bytes()
    sidecar_before = _snapshot(_sidecar(view))

    # The log grows, so the next write_view wants to regenerate.
    _append(log, event_id="evt-3", at="2026-12-31T10:10:00-08:00")

    # A human edits the view while the rebuild is in flight: the
    # edit lands after write_view's decision read, before its
    # write. The rebuild must notice the ground move under it and
    # surface the edit as a divergence (the edited first data row
    # is line 2 — the header is line 1), never overwrite it.
    state = _arm_concurrent_edit(monkeypatch, view)
    with pytest.raises(ViewDivergenceError) as excinfo:
        write_view(log, view)
    state["armed"] = False
    assert "line 2" in str(excinfo.value)

    # The edit survives: the view still holds the human's changed
    # cell, byte-for-byte the edited content, not the fresh render.
    edited = view.read_bytes()
    assert b"evt-9" in edited
    assert edited != render_csv(log).encode("utf-8")
    assert edited != pre_edit_view
    # And provenance still records the pre-edit view write_view
    # last wrote — the failed rebuild recorded nothing new.
    assert _snapshot(_sidecar(view)) == sidecar_before
    recorded = json.loads(_sidecar(view).read_text(encoding="utf-8"))
    assert recorded["view_sha256"] == hashlib.sha256(
        pre_edit_view
    ).hexdigest()


def test_no_concurrent_edit_still_regenerates(tmp_path):
    log = _make_log(tmp_path, 2)
    view = tmp_path / "events.csv"
    write_view(log, view)
    assert len(view.read_text().splitlines()) == 3  # header + 2 rows

    _append(log, event_id="evt-3", at="2026-12-31T10:10:00-08:00")

    # Guard: with no concurrent edit, the piece 12 re-verification
    # changes nothing — ordinary log growth still regenerates the
    # view, exactly as pieces 9 and 11 established.
    write_view(log, view)
    assert view.read_text() == render_csv(log)
    assert len(view.read_text().splitlines()) == 4  # header + 3 rows

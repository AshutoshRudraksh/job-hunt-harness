"""S1 regression tests, piece 14 (Wabi's PR #13 audit,
independently confirmed with fault injection; also a Codex
concern on PR #13; spec v0.1.4 §5.2; PLAN v0.3.1 §3 S1):
piece 13's start-of-call backup check deadlocks after an
interrupted swap.

Piece 13 reconciles a leftover .pre-swap backup before anything
else: bytes matching the sidecar's pre_swap_sha256 are consumed,
anything else raises ViewDivergenceError and changes nothing.
But a write_view call that dies mid-swap leaves a corpse the
check cannot read. If the call dies (a) after creating the
.pre-swap backup but before the view swap, or (b) after the view
swap but before the sidecar write, then the backup remains while
the sidecar still holds the OLD record (pre_swap_sha256 null or
stale). Every subsequent write_view raises ViewDivergenceError
and leaves the backup — the view can never be rebuilt again
without manual surgery. Fail-closed, but unrecoverable: an
availability bug, not data loss.

RECOVERY CONTRACT — the S1 piece 14 implementation patch is
written against these tests. At the start-of-call backup check,
when the backup exists:

    - If the backup's bytes hash to the sidecar's recorded
      view_sha256 (the backup is byte-identical to the last
      view write_view recorded — provably the untouched
      pre-swap view, whatever pre_swap_sha256 says): the backup
      is an interrupted-swap artifact, not an edit. Two
      sub-cases, both recover: (a) the view's current bytes also
      equal the backup (the swap never happened) → remove the
      backup and proceed with the call normally; (b) the view's
      current bytes differ from the backup (the swap completed
      but the sidecar was never updated) → the view on disk is
      the completed swap's output: adopt it by proceeding with
      the call as if the view were freshly observed — i.e., the
      call continues its normal logic from the current on-disk
      state (it will regenerate or verify against the current
      log and rewrite the sidecar consistently), and the backup
      is removed once consumed.
    - If the backup's bytes do NOT hash to the recorded
      view_sha256 → unchanged piece 13 behavior: if they match
      pre_swap_sha256 the backup is consumed cleanly (already
      covered); if they match neither, raise
      ViewDivergenceError naming the backup, change nothing.
      Ambiguous backups are never discarded.

Precedence: the piece 13 pre_swap_sha256 comparison stays the
first test when that field is a real hash; the view_sha256
recovery applies when pre_swap_sha256 is null/stale AND the
backup byte-matches view_sha256. The tests below pin exactly
that: a backup matching view_sha256 recovers even when
pre_swap_sha256 is null, and a backup matching NEITHER hash
raises.

The interrupted states are constructed directly, as Wabi's
injection did — no mocks. Setup for both recovery tests:
write_view at 2 events (the sidecar records view_sha256 = H2,
the hash of the 2-event view, and pre_swap_sha256 = null, since
no swap has occurred), then a 3rd event is appended. State (a)
hardlinks the current view to <view>.pre-swap, sidecar
untouched — exactly the post-backup-creation, pre-swap corpse.
State (b) hardlinks the 2-event view, then replaces the view
with the fresh 3-event render (unlink + write, so the view is a
new inode and the backup keeps the 2-event bytes), sidecar
untouched — exactly the post-swap, pre-sidecar corpse.

Note on pre-fix behavior (verified by running the current
code, not assumed): tests 1 and 2 fail pre-fix — the leftover
backup's provenance record is null, so _check_pre_swap_backup
raises ViewDivergenceError and the view is wedged. Test 3
already passes pre-fix and is kept as a guard: an ambiguous
backup must keep raising, with nothing discarded, under the
recovery contract too.

Every event line here is appended through the real append_line
and carries exactly one valid subject (find_id "find-1") and
actor "claude", with human_role="ashutosh", so the gates from
pieces 2 to 5 never fire; only the view, its sidecar, and its
backup are under test.

No mocks: every test runs against the real filesystem (pytest
tmp_path), the real append_line, and the real view module. The
interrupted states are built with direct file surgery (os.link,
unlink, write) on files the public API produced.
"""

import hashlib
import json
import os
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


def _backup(view):
    return Path(str(view) + ".pre-swap")


def _snapshot(path):
    return path.read_bytes() if path.exists() else None


def _sidecar_record(view):
    return json.loads(_sidecar(view).read_text(encoding="utf-8"))


def _setup_two_event_view(tmp_path):
    """A 2-event log and its materialized view, then a 3rd event.

    Returns (log, view) with the log at 3 events and the view
    still at 2. The sidecar records view_sha256 = the hash of
    the 2-event view and pre_swap_sha256 = null — the state both
    interrupted-swap corpses start from.
    """
    log = _make_log(tmp_path, 2)
    view = tmp_path / "events.csv"
    write_view(log, view)
    record = _sidecar_record(view)
    assert record["view_sha256"] == hashlib.sha256(
        view.read_bytes()
    ).hexdigest()
    assert record["pre_swap_sha256"] is None
    _append(log, event_id="evt-3", at="2026-12-31T10:10:00-08:00")
    return log, view


def test_interrupted_before_swap_recovers(tmp_path):
    log, view = _setup_two_event_view(tmp_path)
    backup = _backup(view)

    # State (a): the dying call created the .pre-swap backup and
    # died before the swap. The backup is a hardlink to the
    # untouched 2-event view; the sidecar still holds the old
    # record (pre_swap_sha256 null).
    os.link(view, backup)

    # The backup byte-matches the recorded view_sha256, so it is
    # provably the untouched pre-swap view — an interrupted-swap
    # artifact, not an edit. The call removes it and proceeds
    # normally: the view regenerates from the grown log.
    write_view(log, view)
    assert not backup.exists()
    assert view.read_text() == render_csv(log)

    # And the view is unwedged: a further call also succeeds.
    write_view(log, view)
    assert view.read_text() == render_csv(log)


def test_interrupted_after_swap_recovers(tmp_path):
    log, view = _setup_two_event_view(tmp_path)
    backup = _backup(view)

    # State (b): the dying call created the backup, completed
    # the swap, and died before the sidecar write. The backup
    # keeps the 2-event bytes; the view on disk is already the
    # completed swap's output (the fresh 3-event render); the
    # sidecar still records the 2-event view's hash.
    os.link(view, backup)
    view.unlink()
    view.write_text(render_csv(log), encoding="utf-8")
    assert backup.read_bytes() != view.read_bytes()

    # The backup byte-matches the recorded view_sha256, so it is
    # the untouched pre-swap view, and the differing view is the
    # completed swap's output: the call adopts the on-disk view,
    # removes the backup once consumed, and rewrites the sidecar
    # consistently with the view it adopted.
    write_view(log, view)
    assert not backup.exists()
    assert view.read_text() == render_csv(log)
    record = _sidecar_record(view)
    assert record["view_sha256"] == hashlib.sha256(
        view.read_bytes()
    ).hexdigest()


def test_ambiguous_backup_still_raises(tmp_path):
    log, view = _setup_two_event_view(tmp_path)
    backup = _backup(view)

    # Guard: a backup whose bytes were hand-edited matches
    # neither the recorded view_sha256 nor any pre_swap record
    # (pre_swap_sha256 is null). It is ambiguous — possibly a
    # real edit — so it is never discarded: the call raises and
    # view, sidecar, and backup are all left exactly as found.
    edited = view.read_bytes().replace(b"evt-1", b"evt-9", 1)
    assert edited != view.read_bytes()
    backup.write_bytes(edited)

    view_before = view.read_bytes()
    sidecar_before = _snapshot(_sidecar(view))
    backup_before = backup.read_bytes()
    with pytest.raises(ViewDivergenceError) as excinfo:
        write_view(log, view)
    assert backup.name in str(excinfo.value)
    assert view.read_bytes() == view_before
    assert _snapshot(_sidecar(view)) == sidecar_before
    assert backup.read_bytes() == backup_before

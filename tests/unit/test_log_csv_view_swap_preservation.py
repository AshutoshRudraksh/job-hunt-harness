"""S1 regression tests, piece 13 (Wabi's independent re-audit of
PR #12, filed Dec 31, 2026, reproduced with a deterministic
interleaving; spec v0.1.4 §5.2; PLAN v0.3.1 §3 S1): piece 12's
re-verification still leaves the swap itself unguarded.

Piece 12 taught write_view to re-read the view immediately
before the atomic swap and refuse if the bytes moved. But an
in-place human edit that lands after that final check and
before os.replace completes is still silently overwritten —
and, worse, the loss leaves no trace: the post-swap view
matches the new sidecar, so the next write_view sees a clean
provenance record and says nothing. §5.2 requires a manual
edit to never be silently discarded, and an edit destroyed
inside the swap window is discarded as silently as any other.
Moving the check closer to the swap narrows the window; it
cannot close it. What closes it for in-place edits is
preservation: keep the pre-swap bytes alive past the swap, so
an edit that landed in the window survives somewhere and can
be detected — and recovered — on the next call.

DESIGN RESOLUTION — the S1 piece 13 implementation patch is
written against these tests. The contract:

    - On the regenerate path, after re-verification and before
      the atomic swap, write_view creates a hardlink backup of
      the current view at str(view_path) + ".pre-swap"
      (replacing any previous backup), and records in the
      sidecar, alongside view_sha256, a second field
      pre_swap_sha256: the SHA-256 of the view bytes observed
      just before the swap (the bytes the backup linked at
      creation).
    - At the start of every write_view call, if a .pre-swap
      backup exists: hash its current bytes. If they differ
      from the sidecar's pre_swap_sha256, an in-place edit
      landed inside the previous swap window and was
      overwritten in the view — but its bytes survive in the
      backup. write_view raises ViewDivergenceError (message
      names the backup file as where the overwritten edit is
      preserved) and changes nothing. If the backup's bytes
      match pre_swap_sha256, no edit was clobbered: the backup
      is removed and the call proceeds. (A backup whose sidecar
      record is missing or unreadable is treated as a
      divergence: raise, change nothing — fail closed.)
    - Stated guarantee boundary: edits are detected at every
      observation point; in-place edits are additionally
      preserved by the backup even inside the swap window; the
      sole residual is a rename-style editor save that both
      begins and completes between the final re-read and the
      rename, which no POSIX implementation can detect — the
      contract states this bound instead of claiming an
      absolute.
    - All piece 6/9/11/12 behaviors unchanged otherwise; the
      sidecar JSON gains the pre_swap_sha256 field only on
      swaps (absent or null when no swap has occurred — the
      piece 11 tests read only view_sha256, keep them passing).

The preservation mechanism is the hardlink itself: the backup
is a second name for the view's inode, so an in-place edit
(bytes rewritten through the existing file, the r+ pattern)
after the link is created is visible through the backup name
too. The swap replaces the view path with a new inode; the
backup keeps the old one — edited bytes and all — alive.

Note on pre-fix behavior (verified by running the current
code, not assumed): test 1 fails pre-fix — no backup is ever
created, the armed write_view returns normally having
overwritten the edit with the fresh render, and the next
write_view also returns normally; the loss is never surfaced.
Test 3 fails pre-fix on its backup assertions only: the clean
swap works, but no backup exists afterwards to be consumed.
Test 2 already passes pre-fix and is kept as a guard: the
clean path must keep succeeding and must not leave backup
litter behind.

Every event line here is appended through the real append_line
and carries exactly one valid subject (find_id "find-1") and
actor "claude", with human_role="ashutosh", so the gates from
pieces 2 to 5 never fire; only the view, its sidecar, and its
backup are under test.

No mocks of the code under test: every test runs against the
real filesystem (pytest tmp_path), the real append_line, and
the real view module. The single patch is os.replace — a
stdlib seam used only as the interleaving injector, in the
spirit of piece 1's os.ftruncate wrap and piece 12's
Path.read_bytes patch: it lets a "human edit" land at one
exact, deterministic point inside the real write_view call
(the moment the swap is attempted), instead of racing a clock.
"""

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


def _arm_swap_window_edit(monkeypatch, view):
    """Patch os.replace so a human edit lands inside the swap.

    The wrapper delegates every replace to the real os.replace,
    except the first one whose target is the view file: before
    delegating, it performs an in-place edit of the current view
    (open r+b, change a cell in the first data row, same byte
    length) — an edit that has landed after write_view's final
    re-verification and before the swap, exactly the window Wabi
    reproduced. Because the edit is in-place, it rewrites the
    view's existing inode, so if write_view has hardlinked that
    inode as its .pre-swap backup, the edited bytes are what
    the backup name reads afterwards. Returns the shared state
    dict; set state["armed"] = False to stop the interleaving
    before asserting on the files.
    """
    real_replace = os.replace
    state = {"armed": True, "fired": False}

    def interleaved_replace(src, dst):
        if state["armed"] and not state["fired"] and str(dst) == str(view):
            state["fired"] = True
            with open(view, "r+b") as handle:
                content = handle.read()
                assert content.split(b"\n")[1].startswith(b"evt-1,")
                edited = content.replace(b"evt-1", b"evt-9", 1)
                assert len(edited) == len(content)
                handle.seek(0)
                handle.write(edited)
                handle.flush()
        return real_replace(src, dst)

    monkeypatch.setattr(os, "replace", interleaved_replace)
    return state


def test_swap_window_edit_detected_on_next_call(tmp_path, monkeypatch):
    log = _make_log(tmp_path, 2)
    view = tmp_path / "events.csv"
    backup = _backup(view)
    write_view(log, view)

    # The log grows, so the next write_view regenerates — a swap.
    _append(log, event_id="evt-3", at="2026-12-31T10:10:00-08:00")

    # A human edit lands inside the swap window: after the final
    # re-verification, before os.replace. This write_view call
    # itself returns normally — at swap time the edit is not yet
    # distinguishable from the verified bytes — but the loss
    # must not stay silent.
    state = _arm_swap_window_edit(monkeypatch, view)
    write_view(log, view)
    state["armed"] = False
    assert state["fired"]  # the interleaving really landed

    # The swap did happen: the view is the fresh 3-event render.
    assert view.read_text() == render_csv(log)
    # And the overwritten edit survives in the backup, preserved
    # by the hardlink to the pre-swap inode.
    assert backup.exists()
    assert b"evt-9" in backup.read_bytes()

    # The next call detects the clobbered edit at its start,
    # names the backup as where the edit is preserved, and
    # changes nothing.
    view_before = view.read_bytes()
    sidecar_before = _snapshot(_sidecar(view))
    backup_before = backup.read_bytes()
    with pytest.raises(ViewDivergenceError) as excinfo:
        write_view(log, view)
    assert backup.name in str(excinfo.value)
    assert view.read_bytes() == view_before
    assert _snapshot(_sidecar(view)) == sidecar_before
    assert backup.read_bytes() == backup_before


def test_clean_swap_leaves_no_stale_backup(tmp_path):
    log = _make_log(tmp_path, 2)
    view = tmp_path / "events.csv"
    write_view(log, view)

    _append(log, event_id="evt-3", at="2026-12-31T10:10:00-08:00")

    # Guard: with no concurrent edit, the swap and the call that
    # consumes its backup both succeed, the view is the fresh
    # render, and no stale backup is left behind.
    write_view(log, view)
    write_view(log, view)
    assert view.read_text() == render_csv(log)
    assert not _backup(view).exists()


def test_backup_present_and_clean_is_consumed(tmp_path):
    log = _make_log(tmp_path, 2)
    view = tmp_path / "events.csv"
    backup = _backup(view)
    write_view(log, view)
    pre_swap_view = view.read_bytes()

    _append(log, event_id="evt-3", at="2026-12-31T10:10:00-08:00")
    write_view(log, view)

    # The swap leaves a backup holding exactly the bytes that
    # were observed just before it — the pre-swap view, intact.
    assert backup.exists()
    assert backup.read_bytes() == pre_swap_view

    # The next call finds the backup's bytes matching the
    # recorded pre_swap_sha256 — no edit was clobbered — so it
    # removes the backup and proceeds normally.
    write_view(log, view)
    assert not backup.exists()
    assert view.read_text() == render_csv(log)

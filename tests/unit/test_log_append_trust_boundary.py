"""S1 piece 10 regression tests: two append-path trust-boundary
defects, both first raised as leads in Wabi's preliminary audit of the
S1 stack (filed without proof) and then REPRODUCED by Muse against
the current src/harness/log/append.py before these tests were written.

DEFECT 1 — symlinked log path destroyed by partial-tail recovery
(PLAN v0.3.1 §2.1). append_line operates on the path it is given, and
the crash-safe recovery path swaps the log with os.replace (an atomic
rename). When the caller passes a SYMLINK to the log, os.replace
replaces the symlink itself: the link is destroyed and the recovered
content lands in a new regular file at the link path, while the real
target keeps its stale partial tail forever — any reader following
the real path sees a permanently corrupt log. Muse's reproduction
against the current code (append through the link, log holding one
complete line plus an unterminated partial tail):

    LEAD1 link is_symlink after append: False
    LEAD1 real file content: b'{"type":"note","actor":"claude","find_id":"find-1"}\n{"type":"note","actor":"claude","find_id":"partial'
    LEAD1 link file content: b'{"type":"note","actor":"claude","find_id":"find-1"}\nrecovery: partial tail preserved: {"type":"note","actor":"claude","find_id":"partial\n{"type":"note","actor":"claude","find_id":"find-2"}\n'

DEFECT 2 — unknown channel fails open (spec v0.1.4 §7.1). The §7.1
gate fires only when channel == "agent"; any other string is treated
as the human channel and skips the reserved-type check entirely, so a
typo silently grants human privileges. Muse's reproduction against
the current code:

    LEAD2a reserved event on channel='agnt': ACCEPTED -> b'{"type":"approval_granted","actor":"claude","find_id":"find-1"}\n'

(The companion audit lead about human_role omitted did NOT reproduce
as a defect — an actorless ordinary note with human_role=None appends
fine, and a reserved type on the default channel with human_role=None
is rejected by the type check; the role check being inert while
unconfigured is the documented posture. These tests do not test
against it.)

FIX CONTRACT — the piece 10 implementation is written against these
tests:

- append_line resolves the log path to its real path (os.path.realpath) before doing anything else; the lock sidecar, reads, truncation/recovery, and the atomic replace all operate on the resolved path, so a symlink to the log stays a symlink and the data lands in the target.
- channel must be exactly "agent" or "human"; any other value raises AppendRejectedError before anything is written, for any content (fail closed — a misspelled channel is a caller bug, never a silent privilege grant).

Pre-fix expectation: the symlink-recovery test and both
unknown-channel tests fail; the plain-append symlink test and the
known-channels test pass as guards.

No mocks: every test runs against the real filesystem (pytest
tmp_path, real symlinks) and the real append_line.
"""

import pytest

from harness.log.append import AppendRejectedError, append_line

COMPLETE_LINE = b'{"type":"note","actor":"claude","find_id":"find-1"}'
PARTIAL_TAIL = b'{"type":"note","actor":"claude","find_id":"partial'
NEW_LINE = '{"type":"note","actor":"claude","find_id":"find-2"}'
RECOVERY_NOTE_PREFIX = b"recovery: partial tail preserved: "


def test_symlink_survives_partial_tail_recovery(tmp_path):
    real = tmp_path / "real.jsonl"
    real.write_bytes(COMPLETE_LINE + b"\n" + PARTIAL_TAIL)
    link = tmp_path / "link.jsonl"
    link.symlink_to(real)

    append_line(link, NEW_LINE, human_role="ashutosh")

    assert link.is_symlink()
    assert real.read_bytes() == (
        COMPLETE_LINE
        + b"\n"
        + RECOVERY_NOTE_PREFIX
        + PARTIAL_TAIL
        + b"\n"
        + NEW_LINE.encode()
        + b"\n"
    )


def test_symlink_plain_append_keeps_link(tmp_path):
    real = tmp_path / "real.jsonl"
    real.write_bytes(COMPLETE_LINE + b"\n")
    link = tmp_path / "link.jsonl"
    link.symlink_to(real)

    append_line(link, NEW_LINE, human_role="ashutosh")

    assert link.is_symlink()
    assert real.read_bytes() == (
        COMPLETE_LINE + b"\n" + NEW_LINE.encode() + b"\n"
    )


def test_unknown_channel_rejects_reserved_event(tmp_path):
    log = tmp_path / "events.jsonl"
    append_line(log, NEW_LINE, human_role="ashutosh")
    before = log.read_bytes()
    with pytest.raises(AppendRejectedError):
        append_line(
            log,
            '{"type":"approval_granted","actor":"claude","find_id":"find-1"}',
            channel="agnt",
            human_role="ashutosh",
        )
    assert log.read_bytes() == before


def test_unknown_channel_rejects_ordinary_note(tmp_path):
    log = tmp_path / "events.jsonl"
    append_line(log, NEW_LINE, human_role="ashutosh")
    before = log.read_bytes()
    with pytest.raises(AppendRejectedError):
        append_line(
            log,
            '{"type":"note","actor":"claude","find_id":"find-1"}',
            channel="agnt",
            human_role="ashutosh",
        )
    assert log.read_bytes() == before


def test_known_channels_still_work(tmp_path):
    log = tmp_path / "events.jsonl"
    reserved = '{"type":"approval_granted","actor":"ashutosh","find_id":"find-1"}'
    append_line(log, reserved, channel="human", human_role="ashutosh")
    note = '{"type":"note","actor":"claude","find_id":"find-1"}'
    append_line(log, note, channel="agent", human_role="ashutosh")
    assert log.read_bytes() == (reserved + "\n" + note + "\n").encode()

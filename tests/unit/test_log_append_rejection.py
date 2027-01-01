"""S1 gating cases, piece 2 (PLAN v0.3.1 §3, S1 row; §2.1 append-time
rejection piece; spec v0.1.4 §7.1 reserved types, §9.4 subject rule):
an agent-channel append of a reserved human-only type is rejected and
writes nothing; an agent-channel append whose actor equals the
configured human_role is rejected and writes nothing; a rejected append
leaves the log byte-for-byte unchanged and does not leave the lock held;
the human channel is not gated.

TARGET API — the S1 piece 2 implementation patch is written against
these tests. §2.1 names no function signature for the check, so this
extends the piece 1 convention (harness.log.append.append_line,
LockUnavailableError re-exported from harness.log) and is the contract:

    Module:  src/harness/log/append.py  (package harness.log)
    append_line(log_path, line, *, channel="agent", human_role=None)
        log_path, line: as in piece 1 — one JSON event record WITHOUT a
            trailing newline, appended under the sidecar flock(2).
        channel: "agent" (default) applies the rejection gate below;
            "human" applies neither check (the human entry point itself
            is out of scope; only the gate's channel behavior is the
            contract here).
        human_role: the configured human role name, or None. The actor
            check applies only when human_role is provided.
        The gate reads the record's "type" and "actor" fields. On
        channel="agent":
          - a "type" in RESERVED_TYPES (spec §7.1) raises
            AppendRejectedError;
          - an "actor" equal to human_role (when provided) raises
            AppendRejectedError, whatever the type.
        A rejection happens inside the append primitive under the same
        lock, writes nothing, leaves the log byte-for-byte unchanged,
        and does not leave the lock held.
    AppendRejectedError(Exception) — defined in harness.log.append and
        re-exported from harness.log, mirroring LockUnavailableError.

RESERVED_TYPES (spec v0.1.4 §7.1, human-only):
    approval_granted, approval_denied, approval_text_only,
    human_override, stage_outcome_confirmed, duplicate_confirmed.

No mocks: every test runs against the real filesystem (pytest tmp_path)
and the real append_line.
"""

import time

import pytest

from harness.log.append import AppendRejectedError, append_line

RESERVED_TYPES = [
    "approval_granted",
    "approval_denied",
    "approval_text_only",
    "human_override",
    "stage_outcome_confirmed",
    "duplicate_confirmed",
]

SEED_LINE = '{"type":"note","actor":"claude","find_id":"find-1"}'
# A following append that starts the bounded lock retry (50 x 100 ms)
# would take seconds; a free lock answers in well under this bound.
LOCK_FREE_CEILING_S = 3.0


def _seeded_log(tmp_path):
    log = tmp_path / "events.jsonl"
    append_line(log, SEED_LINE)
    return log


@pytest.mark.parametrize("reserved_type", RESERVED_TYPES)
def test_agent_append_reserved_type_rejected_writes_nothing(
    tmp_path, reserved_type
):
    # Covers every §7.1 reserved type, duplicate_confirmed included, so
    # no separate duplicate_confirmed test is needed.
    log = _seeded_log(tmp_path)
    before = log.read_bytes()
    line = '{"type":"%s","actor":"claude","find_id":"find-1"}' % reserved_type
    with pytest.raises(AppendRejectedError):
        append_line(log, line)
    assert log.read_bytes() == before


def test_agent_append_note_with_human_role_actor_rejected(tmp_path):
    log = _seeded_log(tmp_path)
    before = log.read_bytes()
    with pytest.raises(AppendRejectedError):
        append_line(
            log,
            '{"type":"note","actor":"ashutosh","find_id":"find-1"}',
            human_role="ashutosh",
        )
    assert log.read_bytes() == before


def test_agent_append_note_with_other_actor_appends(tmp_path):
    log = tmp_path / "events.jsonl"
    line = '{"type":"note","actor":"claude","find_id":"find-1"}'
    append_line(log, line, human_role="ashutosh")
    assert log.read_bytes() == (line + "\n").encode()


def test_rejection_does_not_hold_lock(tmp_path):
    log = _seeded_log(tmp_path)
    with pytest.raises(AppendRejectedError):
        append_line(log, '{"type":"approval_granted","actor":"claude","find_id":"find-1"}')
    started = time.monotonic()
    append_line(log, '{"type":"note","actor":"claude","find_id":"find-1"}')
    assert time.monotonic() - started < LOCK_FREE_CEILING_S
    assert log.read_bytes() == (
        SEED_LINE + "\n" + '{"type":"note","actor":"claude","find_id":"find-1"}' + "\n"
    ).encode()


def test_human_channel_bypasses_gate(tmp_path):
    log = tmp_path / "events.jsonl"
    line = '{"type":"approval_granted","actor":"ashutosh","find_id":"find-1"}'
    append_line(log, line, channel="human", human_role="ashutosh")
    assert log.read_bytes() == (line + "\n").encode()

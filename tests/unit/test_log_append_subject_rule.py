"""S1 gating cases, piece 3 (spec v0.1.4 §9.4 event subject rule; event
schema src/harness/schemas/event.schema.json): every event names
exactly one subject. The four subject keys are process_id, find_id,
queue_id, run_id; exactly one must be present and non-null, the other
three null or absent. application_id is NOT a subject and never counts.
Both failure directions are rejected at append time:

  - zero non-null subjects (all four null or absent) -> rejected;
  - two or more non-null subjects -> rejected.

§9.4 is a validity rule, not a permission rule, so it applies on BOTH
channels (agent and human); piece 2's reserved-type/role gate stays
agent-only.

TARGET API — the S1 piece 3 implementation patch is written against
these tests. The contract, extending the piece 1 / piece 2 convention
(harness.log.append.append_line with the piece 2 gate):

    The check runs inside append_line's existing gate, after JSON
    parsing; a subject-rule violation raises AppendRejectedError
    (already defined in harness.log.append by piece 2, re-exported
    from harness.log) and leaves the log byte-for-byte unchanged;
    non-object JSON and malformed lines keep piece 2's pass-through
    behavior (no new validation beyond this rule — a line that is not
    a JSON object has no subject keys and is out of this piece's
    scope).

Every test here uses type "note" with actor "claude" and passes
human_role="ashutosh", so piece 2's reserved-type/role gate never
fires; only the §9.4 subject rule can reject.

No mocks: every test runs against the real filesystem (pytest tmp_path)
and the real append_line.
"""

import json

import pytest

from harness.log.append import AppendRejectedError, append_line

SUBJECT_KEYS = ["process_id", "find_id", "queue_id", "run_id"]

SEED_LINE = '{"type":"note","actor":"claude","process_id":"proc-seed"}'


def _line(**fields):
    event = {"type": "note", "actor": "claude"}
    event.update(fields)
    return json.dumps(event)


def _seeded_log(tmp_path):
    log = tmp_path / "events.jsonl"
    append_line(log, SEED_LINE)
    return log


@pytest.mark.parametrize(
    "line",
    [
        _line(),
        _line(process_id=None, find_id=None, queue_id=None, run_id=None),
    ],
    ids=["all_absent", "all_null"],
)
def test_no_subject_rejected(tmp_path, line):
    log = _seeded_log(tmp_path)
    before = log.read_bytes()
    with pytest.raises(AppendRejectedError):
        append_line(log, line, human_role="ashutosh")
    assert log.read_bytes() == before


@pytest.mark.parametrize(
    "line",
    [
        _line(process_id="proc-1", find_id="find-1"),
        _line(process_id="proc-1", find_id="find-1", queue_id="queue-1"),
    ],
    ids=["two_subjects", "three_subjects"],
)
def test_two_subjects_rejected(tmp_path, line):
    log = _seeded_log(tmp_path)
    before = log.read_bytes()
    with pytest.raises(AppendRejectedError):
        append_line(log, line, human_role="ashutosh")
    assert log.read_bytes() == before


@pytest.mark.parametrize("subject_key", SUBJECT_KEYS)
def test_exactly_one_subject_appends(tmp_path, subject_key):
    log = tmp_path / "events.jsonl"
    line = _line(**{subject_key: "subj-1"})
    append_line(log, line, human_role="ashutosh")
    assert log.read_bytes() == (line + "\n").encode()


def test_exactly_one_subject_with_others_null_appends(tmp_path):
    log = tmp_path / "events.jsonl"
    line = _line(
        process_id="proc-1", find_id=None, queue_id=None, run_id=None
    )
    append_line(log, line, human_role="ashutosh")
    assert log.read_bytes() == (line + "\n").encode()


def test_single_subject_with_application_id_appends(tmp_path):
    log = tmp_path / "events.jsonl"
    line = _line(process_id="proc-1", application_id="app-1")
    append_line(log, line, human_role="ashutosh")
    assert log.read_bytes() == (line + "\n").encode()


def test_application_id_alone_is_not_a_subject(tmp_path):
    log = _seeded_log(tmp_path)
    before = log.read_bytes()
    line = _line(application_id="app-1")
    with pytest.raises(AppendRejectedError):
        append_line(log, line, human_role="ashutosh")
    assert log.read_bytes() == before


def test_subject_rule_applies_on_human_channel(tmp_path):
    log = _seeded_log(tmp_path)
    before = log.read_bytes()
    with pytest.raises(AppendRejectedError):
        append_line(log, _line(), channel="human", human_role="ashutosh")
    assert log.read_bytes() == before

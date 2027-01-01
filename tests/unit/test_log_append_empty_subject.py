"""S1 gating cases, piece 4 (spec v0.1.4 §9.4 event subject rule;
PLAN v0.3.1 §3 S1 gating case "empty-string subject rejected"): this
piece completes the §9.4 subject rule built in piece 3. Piece 3 counts
non-null values among process_id, find_id, queue_id, and run_id on
event-shaped records and requires exactly one; an empty string is
currently non-null, so it counts as a subject. Piece 4 closes that gap.

TARGET API — the S1 piece 4 implementation patch is written against
these tests. The contract:

    A subject key carrying an empty string is not a valid subject.

      (a) If the only subject value is an empty string, the append is
          rejected with AppendRejectedError and nothing is written.
      (b) If one subject carries a real ID and another subject key
          carries an empty string, the append is likewise rejected:
          an empty-string subject is a malformed event, not an absent
          one.
      (c) Explicit nulls and absent keys remain fine, and exactly one
          real ID still appends.

    Like the rest of the §9.4 rule, this is a validity rule, not a
    permission rule, so it applies on BOTH channels (agent and human).
    The check runs inside append_line's existing gate; a rejection
    leaves the log byte-for-byte unchanged.

Note on pre-implementation behavior: case (b) is already rejected
before this piece lands, because piece 3 counts the empty string as a
second non-null subject; the test is kept as a guard that the
rejection survives piece 4 for the right reason. The case (c) guard
may likewise already pass. Only case (a) distinguishes the new rule.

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


@pytest.mark.parametrize("subject_key", SUBJECT_KEYS)
def test_empty_string_subject_rejected(tmp_path, subject_key):
    log = _seeded_log(tmp_path)
    before = log.read_bytes()
    line = _line(**{subject_key: ""})
    with pytest.raises(AppendRejectedError):
        append_line(log, line, human_role="ashutosh")
    assert log.read_bytes() == before


def test_empty_string_alongside_valid_subject_rejected(tmp_path):
    log = _seeded_log(tmp_path)
    before = log.read_bytes()
    line = _line(find_id="find-1", process_id="")
    with pytest.raises(AppendRejectedError):
        append_line(log, line, human_role="ashutosh")
    assert log.read_bytes() == before


def test_valid_subject_with_nulls_still_appends(tmp_path):
    log = tmp_path / "events.jsonl"
    line = _line(
        process_id="proc-1", find_id=None, queue_id=None, run_id=None
    )
    append_line(log, line, human_role="ashutosh")
    assert log.read_bytes() == (line + "\n").encode()


def test_empty_string_subject_rejected_on_human_channel(tmp_path):
    log = _seeded_log(tmp_path)
    before = log.read_bytes()
    with pytest.raises(AppendRejectedError):
        append_line(
            log,
            _line(process_id=""),
            channel="human",
            human_role="ashutosh",
        )
    assert log.read_bytes() == before

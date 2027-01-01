"""S1 regression tests, piece 8 (spec v0.1.4 §9.4 event subject rule;
event schema src/harness/schemas/event.schema.json; PLAN v0.3.1 §3
S1): Wabi's shift-left filing on the PR #3/#4 heads reproduced a gap
in the §9.4 subject rule built in pieces 3 and 4. append_line accepts
event-shaped records whose subject values are not strings — find_id
123, true, ["x"], or {"a": 1} — and writes them to the log, because
the rule only checks for null and empty string. But the event schema
types every subject as string-or-null, so the log ends up holding
events the schema rejects.

TARGET API — the S1 piece 8 implementation patch is written against
these tests. The contract:

    In append_line's §9.4 subject check, a subject key (process_id,
    find_id, queue_id, run_id) present with a value that is not a
    string is malformed — exactly like the empty-string case in
    piece 4 — and raises AppendRejectedError regardless of the other
    subjects; a string value must additionally be non-empty (piece 4,
    unchanged). Null and absent stay fine. Both channels. Non-event
    payloads and malformed lines keep the existing pass-through.

Note on pre-implementation behavior: the single-subject cases below
fail before this piece lands, because a non-string value is non-null
and so counts as the one subject piece 3 requires. The alongside case
is already rejected pre-fix for a different reason — piece 3 counts
two non-null subjects — and is kept as a guard that the rejection
survives piece 8 for the right reason. The valid-string guard may
likewise already pass.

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
    "value", [123, True, ["x"], {"a": 1}], ids=["int", "bool", "list", "dict"]
)
def test_non_string_subject_rejected(tmp_path, value):
    log = _seeded_log(tmp_path)
    before = log.read_bytes()
    line = _line(find_id=value)
    with pytest.raises(AppendRejectedError):
        append_line(log, line, human_role="ashutosh")
    assert log.read_bytes() == before


@pytest.mark.parametrize("subject_key", SUBJECT_KEYS)
def test_non_string_subject_rejected_for_each_key(tmp_path, subject_key):
    log = _seeded_log(tmp_path)
    before = log.read_bytes()
    line = _line(**{subject_key: 123})
    with pytest.raises(AppendRejectedError):
        append_line(log, line, human_role="ashutosh")
    assert log.read_bytes() == before


def test_non_string_subject_alongside_valid_subject_rejected(tmp_path):
    log = _seeded_log(tmp_path)
    before = log.read_bytes()
    line = _line(find_id="find-1", process_id=123)
    with pytest.raises(AppendRejectedError):
        append_line(log, line, human_role="ashutosh")
    assert log.read_bytes() == before


def test_valid_string_subject_still_appends(tmp_path):
    log = tmp_path / "events.jsonl"
    line = _line(find_id="find-1")
    append_line(log, line, human_role="ashutosh")
    assert log.read_bytes() == (line + "\n").encode()

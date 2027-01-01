"""S1 gating cases, piece 5 (spec v0.1.4 §2 principle 3 "Corrections
append, never rewrite", §5.2; event schema corrects_event_id; PLAN
v0.3.1 §3 S1 gating case "correction leaves the original visible"):
§5.2 fixes an error by appending a `correction` event that references
the original event_id; the original is never edited or deleted, and
readers apply corrections in order. The event schema makes
corrects_event_id "Required when type = correction". This piece
enforces that requirement at append time.

TARGET API — the S1 piece 5 implementation patch is written against
these tests. The contract:

    Inside append_line's existing gate, on an event-shaped record (a
    JSON object with a "type" key) of type "correction":

      - corrects_event_id must be present and a non-empty string;
      - absent, null, or "" raises AppendRejectedError and writes
        nothing.

    A valid correction appends as one new line and the original
    event's line stays byte-for-byte identical: the append path never
    rewrites existing content for a correction.

    The rule applies on both channels (agent and human): "correction"
    is not a reserved type, so §7.1 is untouched; like §9.4, this is a
    validity rule, not a permission rule.

    Out of scope: whether the referenced event exists in the log
    (readers apply corrections in order; there is no existence check
    at append), and non-correction events carrying corrects_event_id
    (the schema does not forbid it).

Note on pre-implementation behavior: the gate has no correction check
yet, so the rejection cases fail pre-implementation (DID NOT RAISE).
The appends-and-original-stays-visible case already passes: it pins
the append-only behavior of pieces 1 to 4 that this piece must not
break.

Every event line here carries exactly one valid subject (find_id
"find-1") and actor "claude", and passes human_role="ashutosh", so
pieces 2 to 4 never fire; only the correction rule can reject.

No mocks: every test runs against the real filesystem (pytest tmp_path)
and the real append_line.
"""

import json

import pytest

from harness.log.append import AppendRejectedError, append_line

ABSENT = "absent"

SEED_LINE = '{"type":"note","actor":"claude","find_id":"find-1","event_id":"evt-0"}'


def _line(**fields):
    event = {"type": "note", "actor": "claude", "find_id": "find-1"}
    event.update(fields)
    return json.dumps(event)


def _seeded_log(tmp_path):
    log = tmp_path / "events.jsonl"
    append_line(log, SEED_LINE)
    return log


@pytest.mark.parametrize("corrects_event_id", [ABSENT, None, ""])
def test_correction_without_corrects_event_id_rejected(
    tmp_path, corrects_event_id
):
    log = _seeded_log(tmp_path)
    before = log.read_bytes()
    fields = {"type": "correction", "event_id": "evt-2"}
    if corrects_event_id is not ABSENT:
        fields["corrects_event_id"] = corrects_event_id
    with pytest.raises(AppendRejectedError):
        append_line(log, _line(**fields), human_role="ashutosh")
    assert log.read_bytes() == before


def test_correction_appends_and_original_stays_visible(tmp_path):
    log = tmp_path / "events.jsonl"
    original = _line(event_id="evt-1", detail="stage recorded as applied")
    correction = _line(
        type="correction",
        event_id="evt-2",
        corrects_event_id="evt-1",
        detail="corrected value: stage was screen",
    )
    append_line(log, original, human_role="ashutosh")
    append_line(log, correction, human_role="ashutosh")
    data = log.read_bytes()
    lines = data.decode().splitlines()
    assert len(lines) == 2
    assert lines[0] == original
    assert lines[1] == correction
    assert data == (original + "\n" + correction + "\n").encode()


def test_correction_on_human_channel_also_requires_reference(tmp_path):
    log = _seeded_log(tmp_path)
    before = log.read_bytes()
    line = _line(type="correction", event_id="evt-2")
    with pytest.raises(AppendRejectedError):
        append_line(
            log, line, channel="human", human_role="ashutosh"
        )
    assert log.read_bytes() == before

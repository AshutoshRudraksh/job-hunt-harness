"""S1 gating cases, piece 7 (PLAN v0.3.1 §3, S1 row; spec v0.1.4 §5.3,
event schema §9.6): ID minting, the last S1 piece. find_id is minted at
append time by the appending lane as lane-prefix + UUID, never reused,
unique across lanes by construction; process_id is minted once at
Process creation by the tracker_writer; application_id is minted once
at submission; queue_id is minted once at entry creation. Never derived
from free text, never reused.

TARGET API — the S1 piece 7 implementation patch is written against
these tests. The spec pins only find_id's format, so the rest extends
house conventions (one small module under harness.log, its public
names re-exported from harness.log, mirroring piece 1's
LockUnavailableError and piece 2's AppendRejectedError) and is the
contract:

    Module:  src/harness/log/ids.py  (package harness.log)
    mint_find_id(lane: str) -> str
        Returns f"{lane}-{uuid4}" — the lane prefix, a hyphen, and a
        canonical UUID string. A lane that is empty, blank, or
        contains whitespace raises ValueError.
    mint_process_id() -> str
    mint_queue_id() -> str
    mint_run_id() -> str
    mint_application_id() -> str
        Each returns a canonical UUID string (parseable by uuid.UUID),
        fresh on every call.
    All five mint functions are also re-exported from harness.log.

Out of scope (not tested here): idempotency keys and staging merge
(S4), wiring minting into append_line, any persistence of minted IDs.

No mocks: minting is pure, so every test calls the real functions.
"""

import uuid

import pytest

from harness.log import (
    mint_application_id,
    mint_find_id,
    mint_process_id,
    mint_queue_id,
    mint_run_id,
)


def test_find_id_carries_lane_prefix_and_uuid():
    find_id = mint_find_id("claude")

    assert find_id.startswith("claude-")
    remainder = find_id[len("claude-"):]
    # Must parse as a UUID and be its canonical string form.
    assert str(uuid.UUID(remainder)) == remainder


def test_find_ids_unique_across_lanes_and_calls():
    claude_ids = [mint_find_id("claude") for _ in range(500)]
    grok_ids = [mint_find_id("grok") for _ in range(500)]

    assert all(fid.startswith("claude-") for fid in claude_ids)
    assert all(fid.startswith("grok-") for fid in grok_ids)
    assert len(set(claude_ids + grok_ids)) == 1000


@pytest.mark.parametrize("lane", ["", "  ", "two words"])
def test_find_id_rejects_bad_lane(lane):
    with pytest.raises(ValueError):
        mint_find_id(lane)


@pytest.mark.parametrize(
    "mint",
    [mint_process_id, mint_queue_id, mint_run_id, mint_application_id],
    ids=["process", "queue", "run", "application"],
)
def test_other_ids_are_fresh_uuids(mint):
    minted = [mint() for _ in range(200)]

    assert all(isinstance(value, str) and value for value in minted)
    assert len(set(minted)) == 200
    for value in minted:
        # Must parse as a UUID and be its canonical string form.
        assert str(uuid.UUID(value)) == value

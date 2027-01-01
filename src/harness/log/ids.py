"""ID minting (spec v0.1.4 §5.3, S1 piece 7).

Every ID is a fresh UUID, minted once and never reused, never derived
from free text. ``find_id`` carries the minting lane as a prefix —
lane, hyphen, UUID — so finds are unique across lanes by construction;
it is minted at append time by the appending lane. ``process_id`` is
minted once at Process creation by the tracker_writer,
``application_id`` once at submission, ``queue_id`` once at entry
creation (event schema §9.6), and ``run_id`` once per run.

Minting is pure: nothing is persisted here, and nothing is wired into
the append path. The caller owns the minted ID from the moment it is
returned.
"""

from __future__ import annotations

import uuid


def mint_find_id(lane: str) -> str:
    """Mint a find_id for ``lane``: the lane prefix plus a fresh UUID.

    Raises ValueError if the lane is empty, blank, or contains any
    whitespace — a lane is a single token, so a find_id always splits
    cleanly on its first hyphen.
    """
    if not lane or any(char.isspace() for char in lane):
        raise ValueError(f"lane must be a single non-blank token, got {lane!r}")
    return f"{lane}-{uuid.uuid4()}"


def mint_process_id() -> str:
    """Mint a process_id: a fresh UUID (spec v0.1.4 §5.3)."""
    return str(uuid.uuid4())


def mint_queue_id() -> str:
    """Mint a queue_id: a fresh UUID (spec v0.1.4 §5.3, §9.6)."""
    return str(uuid.uuid4())


def mint_run_id() -> str:
    """Mint a run_id: a fresh UUID (spec v0.1.4 §5.3)."""
    return str(uuid.uuid4())


def mint_application_id() -> str:
    """Mint an application_id: a fresh UUID (spec v0.1.4 §5.3)."""
    return str(uuid.uuid4())

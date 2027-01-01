"""Append path and writer lock (PLAN v0.3.1 §2.1, S1 pieces 1 to 5).

One append primitive. The lock is POSIX flock(2) on the sidecar
``<log_path>.lock``, never on the log file itself.

An append-time gate runs under the lock before anything is written. On
the agent channel, reserved human-only types are rejected, and so is
any record whose actor is the configured human role (spec v0.1.4
§7.1). On both channels, an event-shaped record — a JSON object
carrying a ``type`` key — must name exactly one non-null subject among
process_id, find_id, queue_id, and run_id (spec v0.1.4 §9.4);
application_id never counts as a subject. A subject value must be a
non-empty string: a key carrying a non-string value or an empty
string is malformed, not absent — its presence alone rejects the
append, and it never counts toward the one subject. On both channels,
a ``correction`` event must carry a non-empty ``corrects_event_id``
naming the event it fixes (spec v0.1.4 §5.2); the correction is a new
line and the original is never rewritten. A rejected append writes
nothing and leaves the log byte-for-byte unchanged.
"""

from __future__ import annotations

import fcntl
import json
import os
import stat
import tempfile
import time
from pathlib import Path

_LOCK_ATTEMPTS = 50
_LOCK_RETRY_S = 0.1
_RECOVERY_PREFIX = b"recovery: partial tail preserved: "

# The four event subject keys (spec v0.1.4 §9.4): an event names
# exactly one of them, non-null. application_id is not a subject.
SUBJECT_KEYS = ("process_id", "find_id", "queue_id", "run_id")

# Reserved human-only event types (spec v0.1.4 §7.1): an agent channel
# can never append these; they enter the log only through the human.
RESERVED_TYPES = frozenset(
    {
        "approval_granted",
        "approval_denied",
        "approval_text_only",
        "human_override",
        "stage_outcome_confirmed",
        "duplicate_confirmed",
    }
)


class LockUnavailableError(Exception):
    """Raised when the sidecar lock is not acquired within the bounded retry."""


class AppendRejectedError(Exception):
    """Raised when the append-time gate rejects an append (spec §5.2, §7.1, §9.4)."""


def append_line(
    log_path: str | Path,
    line: str,
    *,
    channel: str = "agent",
    human_role: str | None = None,
) -> None:
    """Append exactly one newline-terminated line under the writer lock.

    The log path is resolved to its real path (``os.path.realpath``)
    before anything else happens: the lock sidecar, the partial-tail
    read, and the crash-safe atomic replace all operate on the
    resolved path. A symlink to the log therefore stays a symlink and
    the recovered content lands in the real target, never in a new
    regular file swapped over the link.

    ``channel`` must be exactly ``"agent"`` or ``"human"``; any other
    value raises AppendRejectedError before the lock is taken and
    before anything is written. Channel is an argument, not log state,
    so it is validated up front and fails closed: a misspelled channel
    is a caller bug, never a silent grant of human privileges (§7.1).

    The gate runs first, under the lock and before any write or
    partial-tail recovery; a violation raises AppendRejectedError and
    leaves the log unchanged. On ``channel="agent"`` the §7.1 checks
    apply: a reserved type, or an actor equal to ``human_role`` (when
    one is configured), is rejected. On both channels the §9.4 subject
    rule applies to event-shaped records (JSON objects carrying a
    ``type`` key): exactly one of the four subject keys must be
    non-null, and every non-null subject value must be a non-empty
    string. On both
    channels a ``correction`` event must also carry a non-empty
    ``corrects_event_id`` (§5.2); there is no check that the referenced
    event exists.
    """
    if channel not in ("agent", "human"):
        raise AppendRejectedError(
            f"unknown channel {channel!r}; must be 'agent' or 'human'"
        )
    path = Path(os.path.realpath(log_path))
    lock_path = Path(str(path) + ".lock")
    lock_fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o644)
    try:
        _acquire(lock_fd)
        try:
            _check_gate(line, channel=channel, human_role=human_role)
            _append_under_lock(path, line)
        finally:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
    finally:
        os.close(lock_fd)


def _check_gate(line: str, *, channel: str, human_role: str | None) -> None:
    """Enforce the append-time rejection gate for one event record.

    Two rule sets live here. The §9.4 subject rule and the §5.2
    correction rule are validity rules and apply on both channels; the
    §7.1 reserved-type and human-role checks are permission rules and
    apply on the agent channel only. A line that is not a JSON object
    passes both: it carries no reserved type, no actor, and no subject
    keys, and validating such lines is a later piece's job, not this
    gate's. The subject rule is scoped to event-shaped records —
    objects carrying a ``type`` key — so plain payload lines appended
    through this primitive stay valid. Within that scope, a subject key
    present with a value that is not a non-empty string is rejected
    outright: the value is non-null, so piece 3's count alone would
    treat it as a named subject, but the event schema types every
    subject as string-or-null, and an empty string names nothing. The
    correction rule is
    scoped the same way: a ``correction`` event fixes an earlier event
    by reference, so its ``corrects_event_id`` must be a non-empty
    string; whether that event exists is the reader's concern, not the
    gate's.
    """
    try:
        record = json.loads(line)
    except ValueError:
        return
    if not isinstance(record, dict):
        return
    if "type" in record:
        malformed = [
            key
            for key in SUBJECT_KEYS
            if record.get(key) is not None
            and (not isinstance(record[key], str) or record[key] == "")
        ]
        if malformed:
            raise AppendRejectedError(
                "subject key(s) "
                f"{', '.join(malformed)} carry a value that is not a "
                "non-empty string; a malformed subject is rejected, "
                "not treated as absent"
            )
        subjects = [key for key in SUBJECT_KEYS if record.get(key) is not None]
        if len(subjects) != 1:
            raise AppendRejectedError(
                "event must name exactly one non-null subject among "
                f"{', '.join(SUBJECT_KEYS)}; found {len(subjects)}"
            )
        if record.get("type") == "correction":
            corrects = record.get("corrects_event_id")
            if not isinstance(corrects, str) or corrects == "":
                raise AppendRejectedError(
                    "correction event must carry a non-empty "
                    "corrects_event_id naming the event it fixes"
                )
    if channel != "agent":
        return
    event_type = record.get("type")
    if isinstance(event_type, str) and event_type in RESERVED_TYPES:
        raise AppendRejectedError(
            f"agent channel cannot append reserved type {event_type!r}"
        )
    if human_role is not None and record.get("actor") == human_role:
        raise AppendRejectedError(
            f"agent channel cannot append with actor {human_role!r} "
            "(the configured human role)"
        )


def _acquire(lock_fd: int) -> None:
    for attempt in range(_LOCK_ATTEMPTS):
        try:
            fcntl.flock(lock_fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
            return
        except BlockingIOError:
            if attempt == _LOCK_ATTEMPTS - 1:
                raise LockUnavailableError(
                    "writer lock unavailable after 50 attempts"
                ) from None
            time.sleep(_LOCK_RETRY_S)


def _append_under_lock(path: Path, line: str) -> None:
    payload = line.encode("utf-8") + b"\n"
    log_fd = os.open(path, os.O_CREAT | os.O_RDWR, 0o644)
    try:
        data = _read_all(log_fd)
        if data and not data.endswith(b"\n"):
            newline_at = data.rfind(b"\n")
            prefix = data[: newline_at + 1] if newline_at >= 0 else b""
            partial = data[newline_at + 1 :]
            note = _RECOVERY_PREFIX + partial + b"\n"
            _replace_atomically(path, prefix + note + payload)
        else:
            os.lseek(log_fd, 0, os.SEEK_END)
            _write_all(log_fd, payload)
            os.fsync(log_fd)
    finally:
        os.close(log_fd)


def _replace_atomically(path: Path, content: bytes) -> None:
    """Swap the log for ``content`` without ever putting the live log at risk.

    The replacement is written to a temp file in the same directory,
    fsynced, then moved over the log with os.replace (an atomic rename),
    and the directory is fsynced so the rename itself is durable. A crash
    at any point leaves either the old log or the complete replacement —
    never a truncated or half-written one. The temp file is removed on
    any failure path.
    """
    mode = stat.S_IMODE(os.stat(path).st_mode)
    tmp_fd, tmp_name = tempfile.mkstemp(
        dir=path.parent, prefix=path.name + ".", suffix=".tmp"
    )
    try:
        try:
            os.fchmod(tmp_fd, mode)
            _write_all(tmp_fd, content)
            os.fsync(tmp_fd)
        finally:
            os.close(tmp_fd)
        os.replace(tmp_name, path)
        _fsync_dir(path.parent)
    except BaseException:
        try:
            os.unlink(tmp_name)
        except FileNotFoundError:
            pass
        raise


def _fsync_dir(dir_path: Path) -> None:
    dir_fd = os.open(dir_path, os.O_RDONLY)
    try:
        os.fsync(dir_fd)
    finally:
        os.close(dir_fd)


def _read_all(fd: int) -> bytes:
    os.lseek(fd, 0, os.SEEK_SET)
    chunks: list[bytes] = []
    while True:
        chunk = os.read(fd, 65536)
        if not chunk:
            return b"".join(chunks)
        chunks.append(chunk)


def _write_all(fd: int, data: bytes) -> None:
    view = memoryview(data)
    while view:
        written = os.write(fd, view)
        view = view[written:]

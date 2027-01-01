"""Append path and writer lock (PLAN v0.3.1 §2.1, S1 pieces 1 and 2).

One append primitive. The lock is POSIX flock(2) on the sidecar
``<log_path>.lock``, never on the log file itself.

On the agent channel, an append-time gate (spec v0.1.4 §7.1) runs under
the lock before anything is written: reserved human-only types are
rejected, and so is any record whose actor is the configured human
role. A rejected append writes nothing and leaves the log byte-for-byte
unchanged.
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
    """Raised when the agent-channel gate rejects an append (spec §7.1)."""


def append_line(
    log_path: str | Path,
    line: str,
    *,
    channel: str = "agent",
    human_role: str | None = None,
) -> None:
    """Append exactly one newline-terminated line under the writer lock.

    On ``channel="agent"`` the §7.1 gate runs first, under the lock and
    before any write or partial-tail recovery: a reserved type, or an
    actor equal to ``human_role`` (when one is configured), raises
    AppendRejectedError and leaves the log unchanged. On
    ``channel="human"`` neither check applies.
    """
    path = Path(log_path)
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
    """Enforce the agent-channel rejection gate for one event record.

    Only the two §7.1 checks live here. A line that is not a JSON object
    carries no reserved type and no actor, so it passes; validating such
    lines is a later piece's job, not this gate's.
    """
    if channel != "agent":
        return
    try:
        record = json.loads(line)
    except ValueError:
        return
    if not isinstance(record, dict):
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

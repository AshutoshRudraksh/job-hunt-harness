"""Append path and writer lock (PLAN v0.3.1 §2.1, S1 piece 1).

One append primitive. The lock is POSIX flock(2) on the sidecar
``<log_path>.lock``, never on the log file itself.
"""

from __future__ import annotations

import fcntl
import os
import stat
import tempfile
import time
from pathlib import Path

_LOCK_ATTEMPTS = 50
_LOCK_RETRY_S = 0.1
_RECOVERY_PREFIX = b"recovery: partial tail preserved: "


class LockUnavailableError(Exception):
    """Raised when the sidecar lock is not acquired within the bounded retry."""


def append_line(log_path: str | Path, line: str) -> None:
    """Append exactly one newline-terminated line under the writer lock."""
    path = Path(log_path)
    lock_path = Path(str(path) + ".lock")
    lock_fd = os.open(lock_path, os.O_CREAT | os.O_RDWR, 0o644)
    try:
        _acquire(lock_fd)
        try:
            _append_under_lock(path, line)
        finally:
            fcntl.flock(lock_fd, fcntl.LOCK_UN)
    finally:
        os.close(lock_fd)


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

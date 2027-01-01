"""S1 gating cases (PLAN v0.3.1 §3, S1 row; §2.1 writer-lock piece only):
two concurrent appenders, no lost or interleaved lines; lock holder killed
mid-append, next writer proceeds, partial tail quarantined per §2.1; lock
timeout fails and writes nothing; every append is one complete line.

TARGET API — the S1 implementation patch is written against these tests.
§2.1 names no module or function, so the names below are chosen to match
the S0 conventions (harness.config.loader.ConfigError re-exported from
harness.config; verb_noun functions) and are the contract:

    Module:  src/harness/log/append.py  (package harness.log)
    append_line(log_path, line) -> None
        log_path: str | pathlib.Path — the event log file. The lock is
            POSIX flock(2) on the sidecar "<log_path>.lock", never on the
            log file itself (§2.1).
        line: str — one complete record, WITHOUT a trailing newline.
        Appends exactly one newline-terminated line, fsyncs the log
        before releasing the lock. On acquiring the lock, a trailing
        partial line is preserved verbatim in a recovery note appended
        first under the new hold, then truncated (§2.1).
        Raises LockUnavailableError after the bounded retry
        (50 attempts x 100 ms, LOCK_EX | LOCK_NB) and writes nothing.
    LockUnavailableError(Exception) — defined in harness.log.append and
        re-exported from harness.log, mirroring ConfigError.

No mocks: every test runs against the real filesystem (pytest tmp_path)
and real processes (multiprocessing, fork). The crash/timeout states are
set up with raw flock(2) from child processes because that is exactly the
state §2.1 defines — a holder that died mid-write, or one still holding
past the retry bound; the append primitive under test is only ever the
real append_line.
"""

import fcntl
import multiprocessing
import os
import signal
import time

import pytest

from harness.log.append import LockUnavailableError, append_line

LINES_PER_APPENDER = 25
# §2.1: 50 attempts x 100 ms. Bounds below are loose on purpose (slow CI),
# tight enough to prove the retry is bounded and actually happened.
LOCK_TIMEOUT_FLOOR_S = 3.0
LOCK_TIMEOUT_CEILING_S = 60.0
RECOVERY_CEILING_S = 4.0


def _wait_for(path, timeout=10.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if os.path.exists(path):
            return
        time.sleep(0.02)
    raise AssertionError(f"child did not signal readiness: {path}")


def _hold_lock_and_write_partial(log_path, partial, ready_path):
    """Child: hold the sidecar lock and leave a partial line, as a holder
    killed mid-append would (§2.1 crash signature)."""
    lock_fd = os.open(f"{log_path}.lock", os.O_CREAT | os.O_RDWR, 0o644)
    fcntl.flock(lock_fd, fcntl.LOCK_EX)
    log_fd = os.open(log_path, os.O_CREAT | os.O_WRONLY | os.O_APPEND, 0o644)
    os.write(log_fd, partial)
    os.close(log_fd)
    with open(ready_path, "w") as fh:
        fh.write("ready")
    time.sleep(60)


def _hold_lock(log_path, ready_path, hold_seconds):
    """Child: hold the sidecar lock without writing, past the retry bound."""
    lock_fd = os.open(f"{log_path}.lock", os.O_CREAT | os.O_RDWR, 0o644)
    fcntl.flock(lock_fd, fcntl.LOCK_EX)
    with open(ready_path, "w") as fh:
        fh.write("ready")
    time.sleep(hold_seconds)


def _append_many(log_path, lines):
    """Child: append each line through the real primitive."""
    for line in lines:
        append_line(log_path, line)


def test_append_writes_exactly_one_complete_line(tmp_path):
    log = tmp_path / "events.jsonl"
    append_line(log, '{"type":"note","n":1,"find_id":"find-1"}')
    assert log.read_bytes() == b'{"type":"note","n":1,"find_id":"find-1"}\n'
    # §2.1: the lock lives on the sidecar, never on the log file itself.
    assert (tmp_path / "events.jsonl.lock").exists()


def test_sequential_appends_stay_line_aligned(tmp_path):
    log = tmp_path / "events.jsonl"
    lines = ['{"type":"note","n":%d,"find_id":"find-1"}' % n for n in range(5)]
    for line in lines:
        append_line(log, line)
    data = log.read_bytes()
    assert data == "".join(line + "\n" for line in lines).encode()
    assert data.count(b"\n") == len(lines)


def test_two_concurrent_appenders_no_lost_or_interleaved_lines(tmp_path):
    log = tmp_path / "events.jsonl"
    ctx = multiprocessing.get_context("fork")
    expected = {
        appender: [
            '{"appender":"%s","seq":%d}' % (appender, seq)
            for seq in range(LINES_PER_APPENDER)
        ]
        for appender in ("a", "b")
    }
    procs = [
        ctx.Process(target=_append_many, args=(str(log), lines))
        for lines in expected.values()
    ]
    for proc in procs:
        proc.start()
    for proc in procs:
        proc.join(60)
        assert proc.exitcode == 0

    data = log.read_bytes()
    assert data.endswith(b"\n")
    got = data.decode().splitlines()
    want = [line for lines in expected.values() for line in lines]
    # Set equality at full-line granularity: a lost line shrinks the set,
    # an interleaved line matches no expected line.
    assert len(got) == len(want)
    assert sorted(got) == sorted(want)


def test_killed_holder_partial_tail_quarantined_next_writer_proceeds(tmp_path):
    log = tmp_path / "events.jsonl"
    partial = b'{"type":"note","actor":"writer-a","text":"cut off mid-wri'
    ready = tmp_path / "holder-ready"
    ctx = multiprocessing.get_context("fork")
    holder = ctx.Process(
        target=_hold_lock_and_write_partial,
        args=(str(log), partial, str(ready)),
    )
    holder.start()
    try:
        _wait_for(ready)
        os.kill(holder.pid, signal.SIGKILL)
        holder.join(10)
        assert holder.exitcode == -signal.SIGKILL
    finally:
        if holder.is_alive():
            holder.kill()
            holder.join(10)
    assert log.read_bytes() == partial

    # The OS released the dead holder's lock: the next writer proceeds
    # well inside the bounded retry.
    started = time.monotonic()
    append_line(log, '{"type":"note","actor":"writer-b","find_id":"find-1"}')
    assert time.monotonic() - started < RECOVERY_CEILING_S

    data = log.read_bytes()
    assert data.endswith(b"\n")
    lines = data.split(b"\n")[:-1]
    assert len(lines) == 2
    # §2.1: the partial tail is never silently dropped — its bytes are
    # preserved verbatim in the recovery note, the first append under the
    # new hold, and the partial tail itself is truncated from the log.
    assert partial in lines[0]
    assert lines[1] == b'{"type":"note","actor":"writer-b","find_id":"find-1"}'
    assert data.count(partial) == 1


def test_lock_timeout_fails_and_writes_nothing(tmp_path):
    log = tmp_path / "events.jsonl"
    log.write_bytes(b'{"type":"note","n":0,"find_id":"find-1"}\n')
    before = log.read_bytes()
    ready = tmp_path / "holder-ready"
    ctx = multiprocessing.get_context("fork")
    holder = ctx.Process(target=_hold_lock, args=(str(log), str(ready), 30))
    holder.start()
    try:
        _wait_for(ready)
        started = time.monotonic()
        with pytest.raises(LockUnavailableError):
            append_line(log, '{"type":"note","n":1,"find_id":"find-1"}')
        elapsed = time.monotonic() - started
    finally:
        if holder.is_alive():
            holder.kill()
            holder.join(10)
    # The bounded retry (50 x 100 ms) ran and gave up; it neither failed
    # instantly nor blocked indefinitely.
    assert LOCK_TIMEOUT_FLOOR_S <= elapsed < LOCK_TIMEOUT_CEILING_S
    assert log.read_bytes() == before

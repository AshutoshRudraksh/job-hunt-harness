"""Regression test for Wabi's S1 piece 1 audit FAIL (Dec 31, 2026):
crash during partial-tail recovery must not lose completed events.

Fault found by the audit, by fault injection: the §2.1 recovery path in
harness.log.append builds the replacement content in memory, calls
os.ftruncate(fd, 0) — erasing the whole log — and only then writes the
new content. A crash between the truncate and the completed write loses
every previously completed event in the log, not just the partial tail.
The five acceptance tests in test_log_append.py pass on that code and
do not cover this window; this test does.

The test is implementation-agnostic: it targets the failure mode, not
any internal function. A child process wraps os.ftruncate so that the
instant a real truncate completes, the child SIGKILLs itself, then calls
the real append_line on a log that needs recovery. Two outcomes are
acceptable:

- The implementation truncates before rewriting: the child dies at the
  truncate. The previously completed lines must still be in the file,
  verbatim and in order — if they are gone, recovery is not crash-safe
  and this test fails (the current behaviour).
- The implementation never truncates, or truncates only once the
  replacement is durable: the wrapper never fires or fires harmlessly,
  the child completes the append, and the §2.1 guarantees hold (prior
  lines intact, partial tail preserved verbatim in the recovery note).

When the child is killed mid-recovery, nothing is asserted about the
new line: whether it landed is exactly what the crash leaves undefined.
Only the previously completed lines are asserted.

No mocks in the parent: the log state is real bytes on the real
filesystem (pytest tmp_path) and the crash is a real child process
(multiprocessing, fork) killing itself with a real signal. The
os.ftruncate wrapper exists only inside the child, as the fault
injector — the append primitive under test is only ever the real
append_line.
"""

import multiprocessing
import os
import signal

from harness.log.append import append_line

COMPLETED_LINES = [
    b'{"type":"note","n":1,"find_id":"find-1"}',
    b'{"type":"note","n":2,"find_id":"find-1"}',
]
PARTIAL_TAIL = b'{"type":"note","actor":"writer-a","text":"cut off mid-wri'
NEW_LINE = '{"type":"note","actor":"writer-b","find_id":"find-1"}'


def _append_with_fatal_truncate(log_path, line):
    """Child: SIGKILL self the instant any real ftruncate completes,
    then run the real append. If recovery never truncates, the append
    simply completes."""
    real_ftruncate = os.ftruncate

    def fatal_ftruncate(fd, length):
        result = real_ftruncate(fd, length)
        os.kill(os.getpid(), signal.SIGKILL)
        return result  # unreachable once the signal lands

    os.ftruncate = fatal_ftruncate
    append_line(log_path, line)


def test_crash_during_partial_tail_recovery_preserves_completed_lines(tmp_path):
    log = tmp_path / "events.jsonl"
    # The state after a killed holder (§2.1 crash signature, as in the
    # acceptance tests): completed events, then a partial tail with no
    # trailing newline.
    completed = b"".join(line + b"\n" for line in COMPLETED_LINES)
    log.write_bytes(completed + PARTIAL_TAIL)

    ctx = multiprocessing.get_context("fork")
    child = ctx.Process(
        target=_append_with_fatal_truncate,
        args=(str(log), NEW_LINE),
    )
    child.start()
    child.join(60)
    # Either the child finished the append (no fatal truncate on the
    # recovery path) or it died at its own truncate. Nothing else.
    assert child.exitcode in (0, -signal.SIGKILL)

    data = log.read_bytes()
    # The audit's point: events that were complete before recovery began
    # are durable. A crash during recovery may lose the partial tail or
    # the new line — never these.
    assert data.startswith(completed), (
        "completed events lost in a crash during partial-tail recovery: "
        f"expected the log to still begin with {completed!r}, got {data!r}"
    )

    if child.exitcode == 0:
        # No crash: the append completed, so the full §2.1 guarantees
        # hold, as in the acceptance tests — the partial tail is
        # preserved verbatim in the recovery note and the log ends
        # newline-terminated.
        assert data.endswith(b"\n")
        assert data.count(PARTIAL_TAIL) == 1

# Job-Hunt Harness

A job-search operating system built from one real search: an append-only
event log as the only truth, gates as code (not prompt text), a human
approval gate that binds to the exact text shown, and reporting that
suppresses a percentage rather than print a precise-looking number on too
little evidence.

The contract is the spec: [`spec/canonical-spec.md`](spec/canonical-spec.md)
(v0.1.4). The build follows PLAN v0.3.1 in nine slices, S0–S8. **This repo
currently contains S0 — contracts and config.** The event log (S1), approval
gate (S2), and everything after land in their own slices; nothing here
anticipates them.

## Quickstart

```bash
python -m pip install -e .
python - <<'EOF'
from harness.config import load_config
config = load_config("path/to/your/config.json")  # raises ConfigError if invalid
EOF
```

S0's surface:

- `src/harness/schemas/` — the nine §9 JSON Schema contracts (Draft 2020-12),
  packaged inside the package so an installed wheel carries them.
- `src/harness/config/` — config load + validation against §9.1 (an invalid
  config cannot start a run; the D1–D4 ruling constants are enforced by the
  schema itself), the §4.0 algorithm registry with `rate_suppression` v1,
  and the §6.2 prefill layer (confirm-don't-type setup answers, conflicts
  preserved, never-prefill fields always asked directly).

## The four exit gates (spec §11)

Phase 3 exits only when all four pass:

1. **End-to-end synthetic run** — one synthetic instance driven through every
   stage, with the complete event log and the dashboard rendered from that
   log alone as proof.
2. **Approval-gate conformance suite** — exact-text SHA-256 binding,
   idempotency, denial lock, reserved human-only event types, the send-time
   recheck, the retry cap, and the §9.4 subject rule in both directions.
3. **Degraded-mode conformance test** — a missing capability changes no
   state and the block is recorded.
4. **8 offline replay tests** — synthetic fixtures only, reproducible in CI
   (the RC-01–RC-23 corpus in `tests/fixtures/replay/` covers these and
   more).

## Layout

The tree mirrors the spec — see `REPO-STRUCTURE.md` in the project records:
every directory maps to a spec section and a build slice. Directories for
later slices exist as empty markers only.

## Privacy

The system is public; your instance is not. See [SECURITY.md](SECURITY.md).

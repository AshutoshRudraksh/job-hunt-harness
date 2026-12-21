# Security

**Instance data is private by default.** This repo ships the system — spec,
schemas, templates, and synthetic examples — never a real instance. A user's
own config, event log, glossary, and cap ledger live in their instance
directory, outside this repo. The root `.gitignore` (`instance/`, `*.jsonl`,
`.env`, with a narrow exception for `examples/synthetic-instance/**`) exists
so a fork cannot accidentally publish the user's own search; do not weaken it.

Config never carries credentials: accounts are opaque labels plus a channel
(spec §9.1), and secrets stay in the user's vault.

## Reporting a leak

If you find real instance data (a real person's config, log, resumes, or
employer history) committed anywhere in this repo's history, open an issue
titled "instance data leak" with the file path and commit hash — and no
excerpt of the data itself — so it can be purged from history.

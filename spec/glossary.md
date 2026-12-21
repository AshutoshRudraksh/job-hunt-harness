<!-- Extracted verbatim from spec/canonical-spec.md §14 (spec v0.1.4). The spec is the source; this file never drifts from it. -->

## 14. Canonical vocabulary (glossary)

The harness ships its own glossary. Every term the system uses is defined **once**,
here, in plain words; the spec, the UI, and the docs use terms with exactly their
glossary meaning.

**Conformance rules.**
- A term enters the glossary **before** it is used anywhere in spec, UI, or docs.
- UI/docs strings must match glossary terms; a string that renames a glossary concept
  is a conformance failure.
- **Load-bearing rule.** Every glossary entry must name the check, gate, or decision
  the term changes. An entry tied to none is decoration and is removed at the next
  glossary version. The same rule applies to algorithm entries (§4.0).
- The glossary is **versioned** and evolves deliberately — terms are added or changed
  by a versioned edit, never by silent drift.
- **Naming conventions.** Stages are ladder rungs (§12 Q10) with free sublabels;
  events are snake_case names of facts — action and outcome events are past-tense
  (`application_submitted`, `stage_outcome_confirmed`, `approval_granted`), and a
  small set of recorded-thing nouns names the thing itself (`rejection`, `offer`,
  `correction`, `note`, `employer_response`); algorithms are snake_case nouns (`rate_suppression`);
  roles are snake_case (`tracker_writer`); gates are named for what they guard
  (approval gate, attachment gate).

**Starter vocabulary.** At install, the agent generates the starter vocabulary
aligned to the user's field, area of expertise, education, and search context
(§6.2) — the user confirms rather than authors. **On-the-fly suggestions:** during
use, when a concept in a live communication has no name yet, the agent may propose a
few candidate terms; the user picks or edits; accepted terms enter the glossary
through its versioning. Same propose/dispose pattern as the override promotion
prompt (§7, Q6).

**Live vocab coaching (addendum, ruled Dec 20, 2026).** The on-the-fly mechanism
also runs *during* live communication — voice prompting included. When the user is
mid-conversation and reaching for a concept they cannot name crisply, the agent
notices and offers the precise term on the spot, so the user's own prompting
vocabulary grows while they use the system, not only at install time. Candidate
terms are drawn first from the **masters' reference shelf** — the vocabularies of
the best practitioners in the field, Lauren Tan's PStack lexicon named first (her
craft terms and routing words) — before any generic coinage. Propose/dispose is
unchanged: the agent suggests, the user picks or edits, and only accepted terms
enter the glossary, through its versioning.

**Plugin boundary (B-04, v0.1.4).** The shelf the plugin draws from is
configuration (`plugins.vocab_coaching.reference_shelf`, §9.1), never
plugin-hardcoded. The term-proposal channel is a data boundary: a proposal is a
record in the entry format below (term — meaning — check/decision changed —
synonyms to avoid), validated as data before it is recorded; a proposal that
does not match the format is rejected, never edited into compliance and never
treated as prompt text. The plugin receives glossary reads and returns
proposals; it holds no write path into the event log, the glossary, or config.

**Root-source readings (addendum, ruled Dec 20, 2026).** A suggested term or
concept may carry its **root source**: the foundational book or article the
modern practitioners built on — Lauren Tan's posted reading lists are a named
source for these, and the same old-book roots run through the other masters'
work. The agent may suggest the reading alongside the term ("here's the book this
idea comes from"), on the reasoning that tools keep changing but the fundamentals
the original ideas sit in do not. Readings are suggestions only, never
assignments: a reading enters the user's list only on their yes — propose/dispose,
exactly as with terms.

**Entry format.** Term — one-sentence plain-words meaning — the check or decision it
changes — synonyms to avoid.

### Starter glossary (v1, generic core)
- **Process** — one pursuit with one employer for one role, however it started. —
  The funnel counts Processes; decides what dedupe and stage events attach to. —
  Avoid: "application" (a Process may have none), "lead."
- **Find** — a staged candidate that has not been promoted; not truth. — Decides
  what may be promoted only through §5.6 checks. — Avoid: "application," "job."
- **Application** — one submitted application belonging to exactly one Process. —
  Decides submission gates (§7.5) and confirmation proof. — Avoid: "Process."
- **Event** — an append-only record of something that happened, with an evidence
  source. — The log of events is the only truth (§5.2). — Avoid: "row," "entry"
  *as synonyms for an Event* (both words remain correct for config items, queue
  entries, and spreadsheet projections, which are not Events).
- **Evidence source** — where an event's claim can be checked (tracker / mail /
  portal / calendar / confirmation / human_report). — Decides whether a stage
  claim may render as final or provisional (§8). — Avoid: "proof" (proof is the
  check, not the source).
- **Screen** — the first live human stage, held (D1). — Decides the numerator of
  every screen rate. — Avoid: "interview" (too broad), "response."
- **Stage** — a rung of the ladder applied → screen → round → final → offer, with a
  free sublabel. — Decides funnel position, monotonically. — Avoid: "status"
  (status is booked/held/cancelled, not position).
- **Cohort** — the named set of Processes a rate is computed over. — No rate
  renders without one (§4.1). — Avoid: "segment" (a segment is a cohort cut by a
  recorded taxonomy).
- **Suppression** — withholding a percentage whose slice fails `rate_suppression`,
  while still showing the raw counts. — Decides what renders in §8. — Avoid:
  "hiding," "omission."
- **Flag** — a recorded mismatch that travels with the record and is shown to the
  human; it does not stop anything. — Decides promotion eligibility (flags never
  block, §4.3). — Avoid: "warning," "soft block."
- **Hard block** — one of the four enumerated stops in §4.3. — The only things
  that may stop a promotion or submission. — Avoid: "skip" (a skip is an
  unexplained non-action; blocks are always explained).
- **cap_blocked** — the label of the block outcome when the cap/cool-down hard
  block fires. — Decides the Find state and checklist verdict wording. — Avoid:
  using it for sponsorship (prohibited, D2) or as a fifth block.
- **Cap ledger** — the per-instance record of caps and cool-downs (§9.8) the
  validator reads for the `cap_or_cooldown_active` check. — Decides the
  `cap_blocked` outcome: a cap that is not an entry in the ledger does not
  exist for the gate. — Avoid: "history" (intake history is input; the ledger
  is the gate's only source).
- **Confirmation queue** — where undecided dedupe matches of any confidence,
  calendar-only Process candidates, re-posted requisitions, and aged
  unresolved-URL holds wait for a decision, as typed entries (§9.6) with
  visible aging (§8). — Decides who may
  clear what (§5.4, Q5) and blocks promotion while an item is open (§5.6). —
  Avoid: "review pile."
- **Instruction** — a human-issued directive carrying an `instruction_id`
  (§9.7). — Decides denial locks and approval chains: a denied payload stays
  locked until a new instruction exists (§7.1). — Avoid: "request," "ask"
  (neither binds anything).
- **Draft** — a staged payload that has not been approved (§9.7). — Decides
  executability: the executor rejects draft records; only an `approval_granted`
  event bound to the draft's hash makes its payload executable (§7.1). — Avoid:
  "ready to send" (a draft is never ready until approved).
- **tracker_writer** — the single role holding the data-layer write lock. —
  Decides who may mint IDs, promote, and clear non-blocking matches. — Avoid:
  any agent's name (it is a role, §2 principle 8).
- **Approval (event)** — a human decision recorded in the log, bound to the exact
  text shown. — Decides whether anything may execute (§7.1). — Avoid: "ok,"
  "thumbs-up" (text approval is its own event type and authorizes nothing).
- **Gate** — a validator check over config + log returning pass / flag / block. —
  Decides execution; skills never gate (§2 principle 4). — Avoid: "rule of
  thumb," "guideline."
- **Algorithm** — a named, versioned judgment-by-numbers rule in the registry
  (§4.0). — Decides by parameters, cited with the output it changed. — Avoid:
  "heuristic," "constant."
- **Degraded mode** — operation with a required capability missing; default-deny
  (§7.2). — Decides that the action changes no state and claims nothing, while
  the block itself is recorded with its reason. — Avoid: "offline mode,"
  "partial mode."
- **Debrief** — optional human-sourced post-call context on a Process (§5.7). —
  Decides what later drafts and prep may reference. — Avoid: "notes" (notes are
  unlabeled; debriefs are human-sourced by definition).
- **Gap** — a classified weakness from a debrief (knowledge / ownership /
  depth-articulation). — Decides the prep recipe and the cold-answer close rule
  (§5.7). — Avoid: "weakness" unclassified.


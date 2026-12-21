# Job-Hunt Harness — Canonical Spec v0.1.4

Status: RULED Dec 20, 2026; D4 AMENDED Dec 20, 2026. Phase 2 artifact (spec + schemas only; no code, no repo).
v0.1.4 amendment applied Dec 20, 2026, on Ashutosh's ruling of the same day
("Delete the numeric fit score, run the Brief G fix pass, then start S0"): D4 is
amended — the checklist is the only fit signal, and the optional numeric score is
deleted from §4.4, §9.1, and §9.5 (Appendix A carries the deletion record). The
same bump carries the Brief G B-04 fix: §9.1 gains a closed, optional `plugins`
object, so plugin-facing configuration (the vocab-coaching enable flag and the
masters' reference shelf) has a legal home under `additionalProperties: false`,
and §14 gains the plugin-boundary paragraph. No other ruling (D1–D3, D5,
Q1–Q10) changes and no algorithm parameter changes. v0.1.3 is superseded by
this version as the Phase 3 contract; the Phase 3 GO was given separately on
Dec 20, 2026 (D5).
v0.1.3 nit-only patch applied Dec 20, 2026: closes the four defects from the
Brief D verification of v0.1.2 (V012-01–V012-04) — the §9.4 nonempty-subject
guard (completing F-01), the §9.5 `evidence_unmet` guard, the §9.2
dedupe-candidate target-ID guard, and the §9.6/§14 `hold_aging` wording. No
ruling (D1–D5, Q1–Q10) is changed; no other schema semantics change. v0.1.2 is
superseded by this version as the Phase 3 contract candidate; Phase 3 still
requires a separate owner go (D5).
v0.1.2 surgical patch applied Dec 20, 2026: closes the v0.1.1 re-review findings
(V011-01–V011-09) and the finder-lane note findings (F-01–F-05) — the §9.4 event
subject rule, the §9.1 block-flag lock, schema tightenings in §9.1/§9.2/§9.5/§9.6/
§9.8, Find projection precedence and multi-candidate dedupe, provisional append
idempotency, and role-specific URL resolution. No ruling (D1–D5, Q1–Q10) is
changed. v0.1.1 is superseded by this version as the Phase 3 contract candidate;
Phase 3 still requires a separate owner go (D5).
v0.1.1 fix pass applied Dec 20, 2026 (ruled the same day): the overnight review
findings — Grok's interrogate pass (approve-with-fixes, SPEC-01–SPEC-13), Wabi's
finder-lane review (revise-before-build, W-01–W-16), and the replay cases' 7 spec
gaps — are folded in; the §7.8 retry cap is a single ruled integer (3); the §14
live-vocab-coaching amendments are folded in. v0.1 was superseded by v0.1.1
as the Phase 3 contract candidate; Phase 3 still requires a separate owner go (D5).
Authority: D1–D5 ruled Dec 20, 2026 (see §3); the 10 open questions of the draft were
ruled the same day (see §12). This spec encodes the rulings; where a ruling and an
earlier lane input conflict, the ruling wins and the conflict stays visible in §11.
Open-source rule: publish the system, not the instance. Instance specifics (numbers,
named companies, a person's history) appear only inside blocks marked
`EXAMPLE (instance)` and are never defaults. EXAMPLE blocks in this version use
synthetic round numbers that preserve the mechanism; they are not any real user's
figures.

---

## 1. The problem, in plain words

A serious job search run with AI agents fails in predictable ways, and none of them are
"the agent wasn't smart enough":

- Applications get submitted twice to the same requisition because dedupe was a vibe.
- A follow-up goes out written as if a call never happened, because nobody re-read the
  thread at send time.
- An email claims a resume is attached and carries no file.
- Drafts get reported as sent; batch summaries get trusted over the actual thread.
- Conversion rates get quoted from unnamed cohorts with undefined terms ("screen" meaning
  three different things), and strategy gets set from numbers that cannot be recomputed.
- Roles get skipped because a flag was treated as a block, and nobody can later say why.
- Whole interview processes live outside the tracker — sourced by a conversation, not an
  application — so the funnel understates itself and nobody notices.

The harness exists to make those failure classes structurally impossible, not to make
agents try harder. It is a thin layer of contracts around whatever agents and tools a
user already has: a config that states the user's own rules, an append-only event log
that is the only truth, a validator that enforces gates as code, and Markdown skills
that carry the *how* as guidance. Agents propose; the validator disposes; a human
approves anything that leaves the system.

What "working" means: every claim the system makes about the search (applied, sent,
screened, replied) can be traced to an event with an evidence source, and every rate it
shows names its cohort, definition, outcome column, and snapshot — or is not shown.

## 2. Design principles

1. **Staging is not truth.** Finds are candidates. Applications and the event log are truth.
2. **The log is truth; every view is regenerated.** Spreadsheets and dashboards are
   projections of the event log, rebuilt from it, never edited as sources.
3. **Corrections append, never rewrite.** New evidence produces a correction event.
4. **Gates are code, not prose.** Anything that can block, promote, submit, or send is
   enforced by the validator against config. Prompt text and skill text never gate.
5. **Flags are not skips.** A mismatch is a checklist flag unless config explicitly makes
   it a hard block, and the set of hard blocks is small and enumerated (§4.3).
6. **Default-deny degraded mode.** An agent or adapter that cannot produce
   machine-checkable evidence for a step is blocked from that step — it changes no
   state and claims nothing; the block itself is recorded as a diagnostic event
   (§7.2), so a blocked item names its reason instead of silently aging.
7. **Human approval is an event, not a vibe.** Submit/send require a human approval
   event in the log, bound to the exact text shown. Agents cannot mint approval events.
   Text approval ≠ send approval: they are distinct event types.
8. **One writer.** A single configured `tracker_writer` role holds a data-layer lock on
   the log and canonical records. Other agents append staging candidates only.
   Verifier is a separate pass where more than one agent exists; single-agent setups
   label their checks `self_checked`.
9. **Publish the system, not the instance.** Canonical defaults are generic. A user's
   numbers, companies, and history live in their instance config only.
10. **Completeness before rates.** No metric renders until its underlying records pass
    the completeness floor (§8).
11. **Names are load-bearing.** Every term the system uses is defined once in the
    canonical glossary (§14) and used with exactly that meaning; every judgment-by-
    numbers rule is a named, versioned algorithm (§4.0). A name that changes no check
    and no decision does not belong in the system.

## 3. Decision records (ruled Dec 20, 2026)

### D1 — "Screen" and rate discipline — RULED as recommended
`screen` = the first live human stage (recruiter screen, hiring-manager call, or
interview round), recorded as an event with a date and an evidence source
(`tracker` / `mail` / `portal` / `calendar` / `confirmation` / `human_report`).
Stage evidence is multi-source by design; no single source is complete (§5.2).
An online assessment alone is not a screen. A booked-but-not-held stage is not a
screen. Any rate must name cohort + definition + outcome column + snapshot date, and
is suppressed when n or completeness is too small to support it (§8, algorithm
`rate_suppression` §4.1). Stage-reached is monotonic and recorded separately from
status, so finer cuts remain possible later.

### D2 — Sponsorship — RULED: flag + human review
A posting stating "no sponsorship" (or equivalent) produces a **flag routed to human
review**, never an automatic `cap_blocked`. Sponsorship state is 3-state:
`stated_eligible` / `stated_ineligible` / `unstated`; unstated stays unstated and is
never inferred. Form answers and outreach wording are instance behaviour governed by
config, not by this spec.

### D3 — The gate is stated years + skills — RULED
Promotion and application decisions gate on exactly two things: the posting's stated
years requirement against the user's configured experience, and skills match against
the user's verified claims inventory. Title wording is never a gate. Unevidenced
specialist must-haves and all other secondary mismatches are checklist flags
(`unmet` / `unknown`), not skips. The complete list of hard blocks is in §4.3.

### D4 — Fit is a checklist, and there is no numeric score — RULED, AMENDED Dec 20, 2026
The fit artifact is a structured must-have checklist copied from the posting,
each item `met` / `unmet` / `unknown`. That checklist is the only fit signal in
the system: no record carries a numeric fit score, no config enables one, and no
verdict may be derived from a lone number. Verdict labels derived from a number
(e.g. "90%+") are prohibited; verdicts use
`evidence_met` / `evidence_unmet` / `unknown` / `cap_blocked(reason)`.
(As first ruled, an optional numeric score existed — default `null`, never
sufficient alone. Ashutosh's amendment of Dec 20, 2026 deleted it outright: the
field was null on every real record, while its required-const presence in two
closed schemas was pure blast radius. Deletion record: Appendix A, v0.1.4.)

### D5 — Plan-mode lift scope — RULED
Plan mode lifted for Phase 2 (canonical spec + schemas) only. Building (Phase 3)
requires a separate owner go after the owner approves this spec. Approval of this spec
is not a build go.

## 4. Validator config: D1–D4 encoded

All of §4 lives in instance config validated against the config schema (§9.1). None of
it is prompt text. Changing a value here changes behaviour without touching skills.
The YAML blocks in §4.1–§4.5 are shorthand for the §9.1 schema: every key shown here
has a home in §9.1, and keys marked "fixed by" a ruling are spec constants the
validator enforces whether or not they appear in an instance's config file. §9.1
is the normative form.

### 4.0 Algorithm registry

Any rule that decides a rendered metric or rate by numbers ships as a **named,
versioned algorithm** in this registry — never as a scattered constant or a prose
instruction. Each registry entry carries: name, version, a plain-words explanation
a lost user can read, its parameters, worked examples, and a changelog. A change to
an algorithm is a **new version**, never a silent edit; instance config pins the
version it runs (§9.1).

**Operational parameters are not algorithms.** A single integer or duration that
throttles behaviour (the §7.8 retry cap, the §5.6 hold-aging threshold, the §5.4
posting-date window, the §7.2 fetch-freshness bound) has exactly one home: the
`operations` object in config (§9.1). Prose elsewhere names the parameter; it never
restates a value, so a threshold can never drift between two copies.

**Citation rule.** Invoking a named algorithm in any output must name the concrete
output it changed (e.g. "rate_suppression v1 suppressed the percentage for this slice;
raw counts shown"). A citation without a changed output counts as non-conformance —
the name is load-bearing or it is decoration (§14).

**Load-bearing rule.** An algorithm entry must be tied to at least one validator check
or one rendered decision it changes. An entry tied to neither is removed at the next
registry version, not kept as documentation.

The registry in v0.1.2 contains one algorithm: `rate_suppression` (§4.1).

### 4.1 Algorithm `rate_suppression` v1 (D1)

*Plain-words explanation.* A percentage built on too few records, or on records with
too many missing fields, looks precise and is not. This algorithm decides when a rate
may be shown as a percentage: the slice must have at least `min_support_n` records and
at least `completeness_floor` of them must carry the required fields. Below either
threshold, the raw counts still render — the percentage is suppressed, and the
suppression itself is shown, never silently omitted.

```yaml
algorithm: rate_suppression
version: 1
parameters:
  min_support_n: 30            # slices with n below this render counts only (configurable)
  completeness_floor: 0.90     # fraction of cohort rows with required fields present
fixed_by_D1:
  screen_definition: first_live_human_stage
  screen_excludes: [oa_only, booked_not_held, ai_led_interview, one_way_video]
  rate_requires: [cohort, definition, outcome_column, snapshot_date]
  small_n_method: clopper_pearson_95   # bounds shown with EVERY rendered rate
changelog:
  - "v1 (Dec 20, 2026): initial version; 30 / 0.90 adopted as configurable starting defaults (Q1 ruling)."
```

*Worked examples (synthetic).*
- A slice with 50 applications, 3 screens, and field completeness 0.80: n passes,
  completeness fails → counts render ("3 of 50"), percentage suppressed.
- A slice with 12 applications and completeness 1.00: completeness passes, n fails →
  counts render, percentage suppressed.
- A slice with 50 applications, 3 screens, completeness 0.96: both pass → the rate
  renders with its cohort, definition, outcome column, snapshot date, n, and
  Clopper–Pearson 95% bounds.

### 4.2 Sponsorship config (D2)
```yaml
sponsorship:
  on_stated_ineligible: flag_and_human_review   # never cap_blocked
  unknown_state: unstated                        # never inferred from silence
  user_authorization:                            # self-declared only; never prefilled (§6.2)
    authorized_now: null        # true | false | null(unanswered)
    sponsorship_needed_future: null
    hard_restrictions: []       # e.g. citizenship-only, clearance — user-stated
```

### 4.3 Gate config (D3)
```yaml
gate:
  years: { user_experience_months: null, rule: stated_years_within_experience }
  skills: { source: verified_claims_inventory }   # §6.1 item 4
  title_wording_is_gate: false                    # fixed by D3
  hard_blocks:                                    # the COMPLETE list; nothing else blocks
    - eligibility_untruthful    # user cannot truthfully meet a stated requirement
    - cap_or_cooldown_active    # per-instance cap ledger (§6.1 item 7, §9.8)
    - duplicate_confirmed       # §5.4 human-confirmed duplicate only
    - employer_excluded         # §6.1 item 8 — user-declared never-touch employers
  flag_types: [sponsorship_text, specialist_must_have_unevidenced, location_mismatch,
               pay_band_unstated, pay_below_floor, secondary_mismatch]
```
`cap_blocked` is the **label** of the block outcome when `cap_or_cooldown_active`
fires (and the Find state / checklist verdict that records it, §5.6, §9.5). It is not
a fifth hard block, and it may never be produced for sponsorship (D2). A confirmed
duplicate is **not** `cap_blocked`: it puts the Find in state `duplicate` and records
its own outcome (§5.6, §9.5). §9.1 encodes exactly this list, closed: the schema
requires all four entries and permits no others.

**Item-9 choices cannot widen this list.** The blocks-vs-flags choices (§6.1 item 9,
§9.1 `gate.block_flag_choices`) record `flag` for every secondary mismatch type:
the schema pins every key to `flag`, so a config that tries to set one to `block`
does not validate. `sponsorship_text` is `flag` permanently — D2 is a ruling, not
a preference, and config cannot configure it away. No item-9 choice creates a hard
block outside the four above, and none weakens `eligibility_untruthful`. A human
who wants one specific item stopped uses a per-item override (Q6) or an exclusion
(§6.1 item 8) — never a config-wide block on a mismatch type.

**Years parsing (D3).** A posting's `stated_years` is kept verbatim (§9.2). The
validator also derives `stated_min_months`: the smallest figure stated as a
requirement, ×12 (figures marked "preferred" or "a plus" are not requirements). If
no required figure can be parsed, `stated_min_months` is `null` and the years
checklist item is `unknown` — never a silent pass and never a title judgment.

`EXAMPLE (instance, synthetic)`: one user's experience figure is 60 months. That
number is that user's config value, not a spec constant.

### 4.4 Fit config (D4)
```yaml
fit:
  checklist: { required: true, states: [met, unmet, unknown], source: posting_text }
  verdict_labels: [evidence_met, evidence_unmet, unknown, cap_blocked]
  numeric_verdict_labels: prohibited              # e.g. "90%+" — fixed by D4
```
The checklist is the whole of fit (D4 as amended): there is no numeric-score
key in this config, and §9.1's closed `fit` object permits none.

### 4.5 Pay config (per-instance; part of D3's flag system)
```yaml
pay:
  floor: null                    # user's walk-away or target floor; semantics flagged below
  floor_semantics: null          # walk_away | target
  company_type_flex: []          # per-type adjustments, user-authored
  below_floor_handling: flag_with_reason   # never silent pass, never auto-block by default
```
`EXAMPLE (instance, synthetic)`: floor 150K standard; flex to ~120K for one company
type; very-large-company bands in the 100K–120K range still considered; startups with
high bands are pushed high; any below-floor entry enters as a flag carrying company
type, band top, and total-comp context. These are invented round numbers illustrating
the mechanism, not defaults and not any real user's figures.

## 5. Data model

### 5.1 Entities
- **Find** — a staged candidate. Lives in staging only. Not truth.
- **Process** — one job-search pursuit with one employer for one role (or one
  role-shaped opportunity). The unit the funnel counts. A Process may be created by an
  application, by outreach, by a referral, or by an inbound contact.
- **Application** — a submitted application belonging to exactly one Process. A Process
  has zero or one Application at creation and may exist with none (§5.5).
- **Event** — an append-only record of something that happened to a Find, a Process,
  a confirmation-queue entry, or a run/cohort. Every Event names exactly one subject
  (§9.4). The log of Events is the only truth — including for Finds: Find state is
  derived from Find-lifecycle events, never stored as a mutable field that outranks
  the log.
- **Checklist** — the D4 fit artifact attached to a Process (or, pre-promotion, to a
  Find — §9.5).
- **Confirmation-queue entry** — a working record of one undecided item (a dedupe
  match, a calendar-only Process candidate, a re-posted requisition) waiting for a
  decision (§9.6). Every transition of an entry is also an Event, so the entry can
  be rebuilt from the log.
- **Instruction** — a human-issued directive carrying an `instruction_id` (§9.7).
  Approval and execution chains bind to one; a denial locks a payload until a new
  instruction exists (§7.1).
- **Draft** — a staged payload (email, follow-up, reachout, application payload)
  that has not been approved (§9.7). A draft is a distinct record type; the executor
  rejects drafts (§7.1).
- **Cap ledger** — the per-instance record of caps and cool-downs the validator
  reads for the `cap_or_cooldown_active` check (§9.8).
- **Approval** — a human decision, recorded as an Event of a reserved type (§7.1).
- **Debrief** — optional human-sourced post-call context attached to a Process (§5.7).
- **Gap** — a recorded weakness from a debrief, classified and tracked until closed
  by the cold-answer rule (§5.7).

### 5.2 The event log is truth
- Storage: append-only JSONL (one event per line) is the canonical form. CSV/spreadsheet
  and dashboard views are regenerated projections.
- No event is ever edited or deleted. An error is fixed by appending a `correction`
  event that references the original `event_id`, carries timestamp, actor, and evidence
  link, and states the corrected value. Readers apply corrections in order; the
  original stays visible.
- Every stage/outcome event carries `evidence_source` ∈ {`tracker`, `mail`, `portal`,
  `calendar`, `confirmation`, `human_report`} and, where the claim is about the outside
  world, an `evidence_ref` (link or record ID). **Stage evidence is multi-source by
  design: no single source is complete.** A stage that exists only as a calendar
  invite is real evidence and must enter the log (§5.5); a funnel computed from one
  source alone is provisional (§8).
- `evidence_source: tracker` names the tracker's own log-backed record system. A
  regenerated view (spreadsheet, dashboard) is a projection of the log and may
  **never** serve as the evidence source for a stage or outcome claim — a view
  cannot be evidence for the truth it is projected from.
- **Manual edits to a regenerated view.** Views are never edited as sources (§2
  principle 2). If a person edits one anyway, the next rebuild detects the
  divergence (the projection no longer matches the log) and surfaces it to the
  human as a named discrepancy. The edit is never silently discarded and never
  imported as truth; it is resolved only by a `correction` event or an explicit
  human decision recorded in the log.

### 5.3 Identity
- `application_id`: minted locally, once, at submission (or at Process creation for
  application-less processes, where it stays `null` until/unless an application exists —
  see `process_id`). Never derived from free text. Never reused.
- `process_id`: minted locally, once, at Process creation, by the `tracker_writer`.
  Every event references exactly one subject — a `process_id`, a `find_id`, a
  `queue_id`, or a `run_id` (§9.4); application events also carry `application_id`.
- `find_id`: minted locally, once, at append time, by the appending lane, as
  lane-prefix + UUID (or lane-prefix + a per-lane counter). Never reused, unique
  across lanes by construction. Find candidates carry a `find_id` only; promotion
  mints the `process_id`.
- **Staging append serialization.** Lanes append to per-lane staging files (or
  append under the data-layer lock); the `tracker_writer` merges them. Two lanes
  can never mint the same `find_id`, and a merge collision is detected, never
  silently overwritten.
- **Find-append idempotency.** A find append carries an idempotency key, in two
  forms. **URL normalization** (used wherever a URL enters a key or fingerprint):
  lowercase scheme and host, drop the fragment, drop tracking parameters (`utm_*`
  and source decoration), drop a trailing slash. **Provisional key** (at append,
  before official-URL resolution): normalized employer + normalized title +
  location + posting-date window (the §5.4 fallback fingerprint) + the normalized
  req ID when any source supplies one. The provisional key is deliberately
  source-independent: the same posting arriving from two sources — a board and an
  aggregator, a forwarded link — merges into one Find instead of minting two.
  **Canonical key** (once the official URL resolves): normalized official URL +
  normalized req fingerprint; it replaces the provisional key, and the upgrade is
  recorded on the Find's `find_appended` event. A repeat delivery of the same
  find (e.g. a lane retrying a batch after a timeout) merges into the existing
  Find under either key — provenance is appended and a `find_appended` event
  notes the repeat — it never creates a second Find. Append-time merging never
  skips dedupe: §5.4 still runs before promotion, and promotion stays atomic
  under the writer lock (§5.6).

### 5.4 Dedupe
- Dedupe runs before promotion and before submission.
- Output is never binary. It is `duplicate_candidate` + `confidence` + `reasons[]`,
  or `no_candidate_found` (which is a statement about the search, not about reality).
- Primary signal: requisition fingerprint (employer + req ID from the official posting).
- **Req-ID normalization.** "Exact" is defined, not vibes: the req ID is extracted
  bare from decorated forms (URL query decoration such as `gh_jid=1234567` →
  `1234567`; source-system prefixes that are part of the identifier, such as
  Workday's `R-1234567`, are kept), then compared by exact string equality on
  (normalized employer, normalized req ID). The req ID counts only if it comes
  from the official posting; an aggregator or agency listing ID is recorded with
  `req_id_source` (§9.2) and never treated as the employer's req ID.
- Fallback fingerprint, used when the req ID or official URL is missing **or the
  req ID present is not confirmed to come from the official posting** (a routine
  case, not an edge case — a substantial share of real application rows lack one
  or both): normalized employer + normalized title + location + posting date
  window (length: `operations.posting_window_days`). If location or posting date
  is itself missing, dedupe returns `duplicate_candidate` at **low** confidence
  routed to the confirmation queue — missing fields never produce
  `no_candidate_found` on their own.
- **Confidence by basis.** An exact official-req-ID fingerprint match is **high**
  confidence. A non-exact req-ID near-match (same employer, similar ID) is
  **medium**. A fallback match is **medium** when employer + title + location all
  match, otherwise **low**.
- **No automatic confirmation — ever (Q5).** Even a high-confidence exact-fingerprint
  match produces only a `duplicate_candidate` routed to the **confirmation queue**.
  The `duplicate_confirmed` hard block (§4.3) is produced **only** by a human
  `duplicate_confirmed` event. Low-confidence matches never auto-block and never
  auto-clear.
- **Re-posted requisitions.** An exact req-ID match against a **closed** Process
  (terminal outcome reached, no cap-ledger cool-down active) is a candidate with
  reason `reposted_req`, routed to the queue — a re-post months later is not
  automatically the same pursuit. If a cool-down is active, `cap_or_cooldown_active`
  fires separately, on its own terms.
- **Search scope.** Dedupe searches Processes, staging Finds (§5.6 — a Find can
  match another Find, recorded as `matched_find_id`), and per-requisition history
  entries (§9.1). Applications made outside the harness are learned of through
  history; history entries are per-requisition (employer, title, req ID or URL,
  date), and a known direct application should also be logged as a Process.
- **Confirmation-queue ownership (Q5, ruled Dec 20, 2026).** The `tracker_writer` may
  clear a non-blocking match of any confidence, with the reason logged as a
  `dedupe_match_cleared` event. Only the human confirms a duplicate that produces
  the `duplicate_confirmed` hard block, recorded as a `duplicate_confirmed` event.
  A block never rests on an agent's say-so.
- **Event emission for queue decisions (exactly this, no more, no less).** A
  dedupe decision emits exactly two events: the typed decision event —
  `dedupe_match_cleared` (subject: the Find's `find_id`) or `duplicate_confirmed`
  (subject: the entry's `queue_id`) — and one `queue_decision` event (subject:
  `queue_id`) recording the entry's transition (§9.6). A decision on any other
  queue kind (`process_candidate`, `reposted_req`, `hold_aging`) emits exactly
  one event — the `queue_decision` (subject: `queue_id`) — plus whatever
  state-change event it causes on its subject record (e.g. a `find_state_changed`
  event for a `hold_aging` retirement, §5.6).
- A duplicate discovered *after* applying is handled by a correction event (§5.2), not
  by rewriting the application record.

`EXAMPLE (instance, synthetic)`: in a 200-row application window, 30 rows lacked a req
ID and 26 lacked an official URL — which is why the fallback fingerprint is a routine
path with its own confirmation queue, not an afterthought.

### 5.5 Processes with no application row (required)
The event model must represent a pursuit that reaches a human stage with no submitted
application — referral-sourced, agency-sourced, or inbound.
- A Process is created by whichever comes first: an application, an outreach send, a
  referral, or an inbound contact. `origin` ∈ {`application`, `outreach`, `referral`,
  `inbound`, `agency`}; it is carried on the `process_created` event (§9.4), which
  is its schema home.
- `application_id` is nullable for the life of the Process. Stage events (including a
  D1 `screen`) attach to the Process, not to the Application.
- **Calendar-only stages.** A calendar invite evidencing a live human stage with no
  matching application or Process mints a Process **candidate** into the confirmation
  queue — never silently dropped. `calendar` is an evidence source usable for any
  origin; it is not itself an origin.
- **Booked ≠ held.** Stage events carry `stage_status` ∈ {`held`, `booked`,
  `cancelled`, `rescheduled`, `no_show`}. A stage whose outcome has not been confirmed
  by the human (§5.7) renders as **"booked, unconfirmed"** in every funnel and view.
  Only `held` stages count toward D1 screens.
- Funnel queries must count Processes, and must state whether the cohort is
  application-only or all-processes. An application-only cohort that silently drops
  application-less processes is a spec violation.

`EXAMPLE (instance, synthetic)`: in one search, 3 of 12 processes that reached a human
stage had no application row; an application-only funnel would have understated
human-stage processes by a quarter.

### 5.6 Finds staging and the state machine
Find states: `unscored_hold` → `queued`, plus terminal/side states `duplicate`,
`cap_blocked`, `stale_or_closed`, `excluded` (the `employer_excluded` hard block,
§4.3), and `ineligible` (the `eligibility_untruthful` hard block, §4.3). Every
state change is a `find_state_changed` event (§9.4); the state shown anywhere is
derived from the log (§5.1).
- **Projection precedence.** The `state` stored on a Find record (§9.2) is a
  materialized projection of its Find-lifecycle events. If the stored value and
  the log-derived state ever disagree, the log-derived state is authoritative:
  the stored value is regenerated and the disagreement is surfaced as a named
  discrepancy (§5.2). The stored field never outranks the log, and no decision
  (promotion, dedupe, gating) may read the stored value against the log.
- Agents (any lane) may append Finds with provenance (source, `found_by`, date,
  the source URL as received, and the official URL once resolved — §9.2 carries
  both `source_url` and `official_url`; a URL is *official* only if it is the
  employer's own careers page or its applicant-tracking page).
- **Official-URL resolution.** Resolving a missing official URL is a named step
  owned by the `tracker_writer` (any lane may propose a candidate URL; the
  writer's fetch confirms it). Resolution requires the **specific posting**: the
  fetched page must carry this role — matching title and, where the posting
  carries one, its req ID. Fetch outcomes are defined, never improvised:
  posting live and specific → resolved, fetch date recorded; the fetch lands on
  a generic careers index, search-results page, or employer home page → **not**
  a resolution: the Find stays in `unscored_hold`, the fetch is recorded as
  unresolved-generic, and resolution is retried on a later pass; posting closed
  or gone → the Find moves to `stale_or_closed` with the fetch date and reason
  recorded; fetch error → the Find stays in `unscored_hold` with the failure
  recorded as a `capability_blocked` event (§7.2). A Find still unresolved past
  `operations.hold_aging_days` is surfaced in the dashboard (§8) with the
  `tracker_writer` as its owner, and the human may retire it to `stale_or_closed`
  by queue decision on a `hold_aging` entry (§9.6): the `queue_decision` event
  records the retirement, the entry's status becomes `expired`, and the Find
  moves by a `find_state_changed` event — a Find never sits in hold with no
  owner and no exit.
- **Find-vs-Find dedupe.** Dedupe (§5.4) runs against staging Finds as well as
  Processes, and dedupe + promotion run atomically under the writer lock, so two
  unpromoted copies of the same posting can never both promote: the second copy
  matches the first via `matched_find_id`, and once the first promotes, the
  second's candidate re-points at the minted Process. The re-point is itself an
  event — a `find_state_changed` event on the second Find whose `detail` carries
  `repointed_from_find_id` and `repointed_to_process_id` — and the second Find's
  dedupe candidate (§9.2 `candidates`) is updated in projection to the minted
  `process_id`, never edited in place (§5.2). A Find may carry several candidate
  references at once (§9.2); each is decided independently.
- Promotion `unscored_hold` → `queued` requires, checked by the validator:
  schema-valid record, official URL resolved with a fetch inside the freshness
  bound (§7.2), dedupe run (§5.4) with no confirmed duplicate **and no open
  duplicate candidate** — every candidate for this Find has been cleared
  (`tracker_writer`, logged) or decided; an undecided candidate keeps the Find in
  `unscored_hold` — checklist present (§4.4 — the checklist may reference the
  `find_id` before promotion mints a `process_id`, §9.5), and gate evaluation
  (§4.3) with no hard block. Flags do not prevent promotion; they travel with the
  record and are shown to the human.
- `cap_blocked` is produced only by the validator from the cap ledger
  (`cap_or_cooldown_active`) — never by an agent's judgment, and never for
  sponsorship (D2). A confirmed duplicate puts the Find in state `duplicate`,
  not `cap_blocked` (§9.5 records the two outcomes distinctly).
- Hold aging is visible: Finds sitting in `unscored_hold` past
  `operations.hold_aging_days` are surfaced in the dashboard (§8) **with the
  reason each is held** (unresolved URL, open candidate, blocked capability), so
  the hold pile cannot grow silently or anonymously.

### 5.7 Post-call confirmation, debrief, and gaps (prep loop, part 1)

**Post-call confirmation.** After a scheduled stage's end time, the harness asks the
human who took the call — once, one tap: held / rescheduled / cancelled / no_show.
The answer is recorded as a `stage_outcome_confirmed` event (§9.4) with the human as
actor. Agents cannot mint this event; it is the same reserved class as approval
events (§2 principle 7). Until it lands, the stage stays "booked, unconfirmed" (§5.5).

**Debrief (optional).** The same check-in offers — never requires — a short debrief:
what was discussed, what the other side cared about, names, promised next steps. The
debrief is recorded as a `debrief_recorded` event attached to the Process and labeled
human-sourced. It feeds (a) prep for the next round of that Process and (b) follow-ups
and reachouts for that Process. Claims discipline applies: drafts may use **only what
the human stated** in the debrief — no embellishment, no inferred details (cross-ref
§7.4, §7.5 gate 6). Skipping the debrief costs nothing; the outcome tap alone
completes the check-in.

**Gaps.** The debrief also asks what didn't go well — where the human felt they
lacked, which questions they couldn't answer. Each gap is recorded as a `gap_recorded`
event on the Process, classified as exactly one of:
- **knowledge** — never learned it. Prep recipe: fundamentals-first micro-lesson
  (what it is, the 3–4 core concepts, one tiny worked example the user runs or
  traces), then cold questions. Where the topic is also a resume claim, it is
  simultaneously an ownership gap and gets both treatments.
- **ownership** — couldn't answer a question about their own resume bullet. Prep
  recipe: a "bullet defense" card per bullet (context, what they built, the numbers,
  the tradeoffs, what they'd do differently) plus the most likely follow-up questions
  with answers in their own words, drilled by cold quiz checked against documented
  facts — an answer may never invent a fact the record doesn't carry.
- **depth-articulation** — knew it, couldn't go deep or say it clean. Prep recipe:
  trace-through of the user's own real code on that topic, then timed follow-up
  chains — each answer gets a "why" and a "what breaks" until the chain holds.

Each gap generates a targeted prep item for the next round of that Process. Gaps
aggregate across Processes: a recurring topic becomes a standing prep backlog item, so
the same weakness is never paid for twice. The harness may offer drill help on a named
gap; prep work starts only on the human's yes. **Close rule: a gap closes only when
the user answers that class of question cold and unprompted** — never when they have
merely read or heard the material. Closing is recorded as a `gap_closed` event
(§9.4); exposure to material never closes a gap.

### 5.8 Response and reply events (Q3, Q4 — ruled Dec 20, 2026)

**First response (Q3).** `employer_response` = the **first employer-initiated contact
of any kind** (recruiter email, platform reply, screening invite), **excluding
auto-acknowledgements**. The event records `kind` ∈ {`rejection`, `screen_invite`,
`substantive_reply`, `other`} so rendered figures can split by kind. First-response
date is derived from this event, never from free-text notes.

**Outreach reply minimum (Q4).** A `reply_received` event must carry, at minimum:
`process_id`, `channel`, `date`, `kind` ∈ {`positive`, `neutral`, `rejection`,
`referral`, `next_step`}, `evidence_source`, and the **linked outreach event +
touch number** it answers — so reply rates are attributable to the touch that
produced them and recomputable per channel.

## 6. Config and intake

### 6.1 The questionnaire (setup intake)
Every answer lands in validator config, is changeable without re-onboarding, and the
harness must be able to show the user which answers are currently acting as blocks vs
flags. The 13 intake items:

1. Work authorization, three parts (never one binary): authorized now? sponsorship
   needed in the future? hard restrictions (citizenship-only, clearance)?
2. Experience: total years + years per core skill.
3. Target roles: titles in scope, titles out of scope, seniority band in years. The
   role-family taxonomy is **per-instance** (Q2, ruled Dec 20, 2026): the starter
   list is generated from the user's own profile, resume, and stated goal — never a
   generic list — and the user confirms or corrects it. The taxonomy is recorded and
   versioned in config; **no family rate renders until the instance's taxonomy is
   recorded** (§8).
4. Verified claims inventory: every claim the user will put on a resume, each with its
   evidence. (The intake asks for claims *with evidence*, never "list your skills.")
5. Pay: floor + floor semantics (walk-away vs target) + company-type flex (§4.5).
   Never asked: current salary. Never phrased as one anchoring "expected salary."
6. Geography: locations in scope, remote rules, relocation willingness,
   location-disclosure posture.
7. History: employers already applied to / in process / in cool-down (feeds dedupe
   and the cap ledger).
8. Exclusions: employers never to touch, each with a reason.
9. Blocks vs flags: per mismatch type, flag-for-review. Defaults follow D2/D3
   (flags), and the schema (§9.1) pins every item-9 choice to `flag` — a secondary
   mismatch type can never be configured to block. The limits are fixed by ruling,
   not preference: `sponsorship_text` may never be set to block (D2); no item-9
   choice creates a hard block beyond the §4.3 list; and stopping one specific
   item is a per-item override (Q6) or an exclusion (item 8), never a config
   setting. Exclusions (item 8) are not an item-9 choice — they always hard-block
   via `employer_excluded` (§4.3, §7.5).
10. Capacity + cadence: applications/day target, follow-up cadence, hours/day,
    submission windows. (Windows are instance config, never universal defaults.)
11. Approval posture: per action type (draft / submit / send / reach out) one of
    `agent_acts` / `stage_for_approval` / `never`. Send authority is never bundled
    with any other action type. In v0.1, `agent_acts` is an available value for
    `draft` only: for submit / send / reach_out the schema (§9.1) permits only
    `stage_for_approval` or `never` (Q7).
12. Runway: deadline or financial runway (sets volume strategy).
13. Identity/routes: which accounts applications go under (opaque user-defined
    labels, never credentials) and which channels are in bounds. Per Q9 (ruled
    Dec 20, 2026), each account entry carries an opaque label + `channel` +
    session-health requirement only — never an address or credential (§9.1).

**Adaptive branching.** The questionnaire adapts to the user's answers:
authorization answers gate which later questions appear. A user who declares
citizenship / no sponsorship need is **never forced through sponsorship flag logic**
or sponsorship follow-up branches; the branches exist only for users whose answers
make them relevant. The same rule applies to any branch whose premise an earlier
answer has already settled: settled premises are not re-asked.

**Banned questions** (the harness must not ask, and config must not encode):
"Do you require sponsorship? (yes/no)"; "What's your level?" or any title-based
screening question; "What's your fit score?" as a lone number; "How many applications
have you sent?" as a success metric; "What's your current salary?"; any question
whose answer is silently treated as a hard block when the user stated a preference.

### 6.2 Prefill layer
Setup pre-fills the questionnaire from the user's own documents, then asks the user
to confirm or correct — never to type from scratch what their documents already say.
- Sources: resume(s), professional profile (e.g. LinkedIn), email/personal info.
- Every pre-filled field carries `prefill_source` and the extracted value; on conflict
  between sources, **both values are shown and the user picks** — never silently
  merged (contradiction preservation).
- Auto-derivable: contact/identity basics, work history, years of experience, listed
  skills, education, locations, prior employers (feeds item 7).
- **Never auto-derived, always asked directly:** work authorization + sponsorship
  (item 1), blocks-vs-flags choices (item 9), exclusions (item 8), pay floor (item 5),
  approval posture (item 11). These are decisions and legal facts, not scrapeable data.
- A pre-filled value is a draft: it acts as a gate only after user confirmation.
  Config records per-field `confirmed: true|false` and `prefill_source` (§9.1).
- **Generated starters (Q2/Q10, ruled Dec 20, 2026).** At install, once the harness
  has the user's info, the agent does background research and **generates the starter
  role-family taxonomy (item 3) and the starter glossary vocabulary (§14) aligned to
  the user's field, expertise, education, and search context**. The user confirms
  rather than authors. Generated starters are prefill: they gate nothing until
  confirmed.

## 7. Gates as code

All gates are validator checks over config + the event log. A gate returns
`pass` / `flag(reason)` / `block(reason)`. Agents cannot override a block; a human
can, only by appending an override approval event that names the gate and the reason.

**Override scope (Q6, ruled Dec 20, 2026).** Overrides are **per-item only** in v0.1;
nothing is silently learned from exceptions. The harness may, however, run a
**promotion prompt**: scoped to that context (this kind of role, this kind of
question), it asks the user "should this become a standing rule going forward?" The
prompt may fire on the **first** override — it does not wait for a pattern of repeats.
Only the user's yes promotes it, and promotion lands as a deliberate config or skill
change, never as an inferred habit.

### 7.1 Approval gate
- Any submit or send requires a prior human approval event in the log.
- The approval is bound to the **exact text shown** to the human: the gate stores a
  SHA-256 of the approved payload; execution re-hashes and refuses on any drift.
- Approval is idempotent: the same approval event cannot execute twice
  (SHA-256 idempotency key over payload + approval event ID).
- A draft intent cannot execute: `draft` records are a distinct type and the executor
  rejects them.
- A denial is locked: after an `approval_denied` event, the same payload cannot be
  re-presented for execution until a new instruction ID exists.
- Every approval, denial, and execution appends an audit event.
- **Reserved types are unmintable by construction, not by convention.** Human-only
  event types (`approval_*`, `human_override`, `stage_outcome_confirmed`,
  `duplicate_confirmed`) are written only through the human's own confirmation
  path (the UI/CLI action the human performs). Agent append channels have no
  write permission for reserved types: an agent-appended event carrying a
  reserved type or the human role as `actor` is rejected at append time by the
  log writer, before validation. The validator additionally checks
  `actor` = the configured `human_role` (§9.1) on every reserved type.
- Instruction IDs and draft records are typed records (§9.7): an `instruction_id`
  exists only when a human instruction minted it, and a draft becomes executable
  only via an `approval_granted` event binding its `payload_sha256` under a live
  instruction.
- **No pre-approved send classes (Q7, ruled Dec 20, 2026).** In v0.1 there are no
  classes of sends exempt from per-item exact-text approval. Pre-approved templates
  may exist as drafts; every send is still approved per item, on its exact text.
  (This is a conscious divergence from "never block on the human" advice in the
  research inputs; revisit only on dogfood data.)
- **Draft-only adapters:** an adapter that cannot technically enforce the above
  (e.g. a mail tool that can send without a pre-check) runs in draft-only mode: the
  harness may create drafts through it, never send.
- **Adapter attestation (Q8, ruled Dec 20, 2026).** An adapter leaves draft-only mode
  only by **passing a conformance test** — including the gentle-retry + human-handoff
  failure policy (§7.8) where the adapter touches social platforms or job boards.
  A config declaration of `enforces_approval_gate` declares intent only; it is not
  attestation. Undeclared = draft-only.
- The approval gate does **not** replace the send-time recheck (§7.4). Both compose:
  approval binds *what* may be sent; the recheck verifies the world hasn't moved.

### 7.2 Degraded-mode default-deny
- Each capability an action needs (schema validation, official-URL fetch, log read,
  Sent/thread read, attachment inventory read) is declared. If any required capability
  is unavailable or unverifiable, the action's outcome is
  `blocked_missing_capability`: the action **changes no state** — no Find, Process,
  Application, stage, or canonical-record mutation, and no completeness claim.
- **The block itself is recorded.** "Changes no state" does not mean "leaves no
  trace": the run wrapper appends a `capability_blocked` diagnostic event (§9.4)
  naming the blocked action and the missing capability, and partial runs append
  `run_incomplete`. Diagnostic events are log appends, not state mutations; a
  blocked action is never recorded as having happened, but a held item always
  names the reason it is held (§5.6, §8).
- **Stale evidence is a missing capability.** An official-URL fetch older than
  `operations.fetch_freshness_days` does not satisfy a step that requires a fetch;
  the step is `blocked_missing_capability` until a fresh fetch lands. The
  single-writer lock being unavailable likewise blocks writes (reads may proceed
  and must label their output with the lock state).
- A read-only, mail-less agent fixture must be blocked from: promotion, submission,
  and any "sweep finished" / completeness claim. A finder fixture whose
  official-URL fetch is down must be blocked from promotion the same way, with the
  block recorded. (These are Phase 3 conformance tests, §11.)
- Partial runs must self-report incompleteness as an event (`incomplete: true`,
  missing slices named) rather than summarizing as if complete.

### 7.3 Attachment gate
- If an outbound payload's body asserts an attachment ("attached", "enclosed", a named
  file), the gate verifies the attachment inventory on the staged draft before send
  and on the sent record after send. A body claiming an attachment the message does
  not carry is a blocked send; fix the claim or attach the file first.

### 7.4 Recheck-before-send
- Immediately before any send, the sender re-reads: the newest inbound messages on
  that exact thread **in full**, the Sent record for anything already sent on it, and
  any newer context (a call already held, a reply already landed).
- If the thread's state has moved past the draft's premise, the send is blocked and
  the item is re-presented to the human with the new state. Earlier approval never
  waives this check; it runs at send time, every time.
- Replies continue the existing thread; a reply staged as a new out-of-thread message
  fails the gate.
- Send proof is scoped: a "sent" claim requires a Sent-folder-scoped read of the sent
  record (unscoped search results, which mix drafts and sent mail, are not proof).

### 7.5 Submit gates (order fixed)
For an application submission, in order: (1) live posting verified on the official
careers page; (2) exclusions (§6.1 item 8 — an excluded employer hard-blocks here
via `employer_excluded`, §4.3); (3) dedupe (§5.4); (4) cap/cool-down ledger (§9.8);
(5) eligibility truth (D3 gate — years + skills; title is not a gate); (6)
resume/claims gate (only claims from the verified claims inventory may ship);
(7) session + timing gate (live session check before a wave, per the account's
session-health requirement §6.1 item 13; instance submission windows from config
item 10).

### 7.6 Named-person rule
Outreach sends go to a specific named person at their own address. If only a generic
or corporate inbox exists, the item is held and flagged — never sent — until a person
is found through a configured discovery route.

### 7.7 Anti-slop drafting gate
Every draft (email, follow-up, reachout) passes this named gate before it may be
shown for approval. Four layers, in order:
1. **Fact/placeholder lint** (validator-side, deterministic) — no placeholders, no
   unverified claims, correct contact facts. A placeholder or contact-fact failure
   blocks the draft until fixed. An unverified-claim failure blocks until the claim
   is removed or corrected, **or** the claim is added to the verified claims
   inventory through intake with its evidence — there is no per-draft override that
   ships an unverified claim (claims discipline, §7.5 gate 6).
2. **Slop-pattern pass** (validator-side, deterministic) — a Detect pass over named
   AI-writing patterns: binary contrasts, throat-clearing, faux-insight setups, colon
   reveals, fake-profound kickers (**deleted, never rewritten**), negative listing,
   summary-recap endings, formatting slop. Minimum effective edit: fix the pattern,
   change nothing else.
3. **Voice anchor** (skill-side, human-judged) — the draft is checked against the
   **user's own exemplar corpus** (§9.1 `drafting.exemplar_corpus_ref`: their real
   sent mail and named exemplar drafts): plain, specific, one concrete example,
   verified facts only — and must pass a **read-aloud test**. The reference voice is
   the user's corpus, never a generic "professional tone." Layers 1–2 are
   validator checks; this layer runs in the drafting skill with the human as judge
   — it is guidance with a named corpus, not a validator verdict.
4. **Human exact-text approval** (§7.1, Q7) is the final gate. Slop cannot ship
   silently because nothing ships without the human reading the exact text.

### 7.8 Gentle-retry + human-handoff failure policy
For failures on social platforms and job boards (login failures, checkpoints,
session drops), adapters and agents **never retry aggressively**:
- Retries use **jittered backoff, max 3 attempts** total (`operations.retry_cap: 3`,
  §9.1 — a single ruled integer, not a range).
- After that, the harness **stops and asks the user for help**, stating plainly: what
  it was trying to do, that the login/session isn't working, and that it does not want
  to get the user flagged or blocked.
- The handoff offers the **takeover path**: the user logs in on their own computer
  and hands the session back.
- No hammering through a checkpoint, ever. A checkpoint stops all attempts on that
  adapter until the user clears it.
- This policy is part of the adapter conformance test (§7.1, Q8): an adapter that
  retries past the cap fails conformance and stays draft-only / blocked.

## 8. Reporting and dashboard rules

- **Completeness before rates.** The dashboard first shows field completeness for the
  cohort (e.g. fraction of rows with resume variant, portal, first-response date,
  stage reached). A rate renders **as a percentage** only for cohorts passing
  `rate_suppression` (§4.1); below either threshold the raw counts still render
  and only the percentage is suppressed (rate rendering contract, below).
- **Rate rendering contract.** Every rendered rate displays: cohort definition,
  metric definition (D1 for screens), outcome column, snapshot date, and n, with
  Clopper–Pearson 95% bounds. Below either `rate_suppression` threshold, the raw
  counts render, the percentage is suppressed, and the suppression is shown
  ("n too small" / "completeness too low"), never silently omitted and never shown
  anyway.
- **Reconciliation is a publication gate.** No funnel or rate publishes as final
  until tracker + calendar + mail evidence are reconciled for the cohort window,
  recorded as a `reconciliation_completed` event (§9.4). Unreconciled output is
  labeled **"provisional"** — the label is machine-checkable state, not prose.
- **Taxonomy gate.** No role-family segment rate renders until the instance's
  taxonomy is recorded and versioned in config (§6.1 item 3, Q2).
- **Stage confirmation state.** Stages not yet confirmed by the human render as
  "booked, unconfirmed" (§5.5, §5.7); they never inflate held-stage counts.
- **Employer-response honesty.** A "responded" figure must distinguish employer
  actions from the user's own follow-ups recorded in the same system; a combined
  figure must be labelled as such.

`EXAMPLE (instance, synthetic)`: a 25% "responded" headline whose largest component
recorded the user's own follow-up sends, not employer replies — the failure this rule
exists to prevent.
- **Hold aging.** `unscored_hold` count and age distribution are first-class dashboard
  elements, **with the held reason shown per Find** (unresolved URL, open duplicate
  candidate, blocked capability — §5.6, §7.2). Age without reason is not enough.
- **Confirmation-queue aging.** Open queue entries (§9.6) render with count, age
  distribution, and kind; entries older than `operations.hold_aging_days` are
  escalated (shown first, with their reason and who must decide). A queue item can
  never age invisibly.
- **Blocks vs flags view.** The user can see, at any time, which config answers are
  currently acting as blocks and which as flags (§6.1 design rule).

## 9. JSON Schema contracts

Contracts are JSON Schema (draft 2020-12). Markdown skills (§10) are guidance only and
never override these contracts or the validator. Field lists below are normative;
`additionalProperties: false` unless stated.

### 9.1 Config (`harness-config`)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "harness-config",
  "type": "object",
  "additionalProperties": false,
  "required": ["version", "human_role", "authorization", "gate", "fit", "sponsorship",
               "pay", "approval_posture", "tracker_writer", "metrics", "algorithms",
               "operations"],
  "properties": {
    "version": { "type": "string" },
    "human_role": { "type": "string",
      "description": "Role label of the human. approval_*, human_override, duplicate_confirmed, and stage_outcome_confirmed events require actor = this role (§9.4); agents cannot mint them." },
    "tracker_writer": { "type": "string",
      "description": "Role label holding the single-writer lock. A role, never an agent name." },
    "authorization": {
      "type": "object", "additionalProperties": false,
      "required": ["authorized_now", "sponsorship_needed_future", "hard_restrictions", "confirmed"],
      "properties": {
        "authorized_now": { "type": ["boolean", "null"] },
        "sponsorship_needed_future": { "type": ["boolean", "null"] },
        "hard_restrictions": { "type": "array", "items": { "type": "string" } },
        "confirmed": { "const": true,
          "description": "Self-declared by the user; prefill may not set this block (§6.2)." }
      }
    },
    "experience": {
      "type": "object", "additionalProperties": false,
      "properties": {
        "total_months": { "type": ["integer", "null"], "minimum": 0 },
        "per_skill_months": { "type": "object",
          "additionalProperties": { "type": "integer", "minimum": 0 } }
      }
    },
    "target_roles": {
      "type": "object", "additionalProperties": false,
      "description": "§6.1 item 3. Taxonomy is per-instance (Q2): starter list generated from the user's profile/resume/goal, confirmed by the user; no family rate renders until taxonomy.version is recorded.",
      "properties": {
        "titles_in_scope": { "type": "array", "items": { "type": "string" } },
        "titles_out_of_scope": { "type": "array", "items": { "type": "string" } },
        "seniority_band_years": { "type": ["string", "null"] },
        "taxonomy": { "type": ["object", "null"], "additionalProperties": false,
          "required": ["version", "families"],
          "properties": {
            "version": { "type": "string" },
            "families": { "type": "array", "items": { "type": "string" } },
            "generated_from": { "type": "array",
              "items": { "enum": ["profile", "resume", "stated_goal"] } }
          } }
      }
    },
    "claims_inventory_ref": { "type": ["string", "null"],
      "description": "Pointer to the verified claims inventory (§6.1 item 4). Claims ship only from this inventory (§7.5 gate 6)." },
    "geography": {
      "type": "object", "additionalProperties": false,
      "description": "§6.1 item 6.",
      "properties": {
        "locations_in_scope": { "type": "array", "items": { "type": "string" } },
        "remote_rules": { "type": ["string", "null"] },
        "relocation_willing": { "type": ["boolean", "null"] },
        "disclosure_posture": { "type": ["string", "null"] }
      }
    },
    "history": {
      "type": "object", "additionalProperties": false,
      "description": "§6.1 item 7. Feeds dedupe (§5.4) and the cap ledger.",
      "properties": {
        "cap_ledger_ref": { "type": ["string", "null"],
          "description": "Pointer to the cap ledger: a file of cap-ledger-entry records (§9.8). The validator's cap_or_cooldown_active check reads only entries in that shape." },
        "applied_employers": { "type": "array",
          "description": "Per-requisition history: employer alone cannot distinguish a repeat requisition from a different role at the same employer.",
          "items": { "type": "object", "additionalProperties": false,
            "required": ["employer"],
            "properties": {
              "employer": { "type": "string" },
              "title": { "type": ["string", "null"] },
              "req_id": { "type": ["string", "null"] },
              "official_url": { "type": ["string", "null"], "format": "uri" },
              "applied_at": { "type": ["string", "null"], "format": "date" }
            } } }
      }
    },
    "exclusions": { "type": "array",
      "description": "§6.1 item 8. Never auto-derived (§6.2).",
      "items": { "type": "object", "additionalProperties": false,
        "required": ["employer", "reason"],
        "properties": {
          "employer": { "type": "string" },
          "reason": { "type": "string" }
        } } },
    "gate": {
      "type": "object", "additionalProperties": false,
      "required": ["title_wording_is_gate", "hard_blocks"],
      "properties": {
        "title_wording_is_gate": { "const": false },
        "years_rule": { "const": "stated_years_within_experience",
          "description": "§4.3. Parsing of stated_years into stated_min_months is defined in §4.3." },
        "skills_source": { "const": "verified_claims_inventory",
          "description": "§4.3 / §6.1 item 4." },
        "hard_blocks": { "type": "array", "uniqueItems": true,
          "minItems": 4, "maxItems": 4,
          "items": { "enum": ["eligibility_untruthful", "cap_or_cooldown_active",
                              "duplicate_confirmed", "employer_excluded"] },
          "description": "The single canonical list (§4.3), closed: all four entries required, no others permitted — an empty or shortened list does not validate. cap_blocked is NOT a hard block: it is the label of the outcome when cap_or_cooldown_active fires (§5.6, §9.5), and it may never be produced for sponsorship (D2). A confirmed duplicate is not cap_blocked (§5.6, §9.5)." },
        "block_flag_choices": { "type": "object", "additionalProperties": false,
          "properties": {
            "sponsorship_text": { "const": "flag",
              "description": "D2 is fixed by ruling: sponsorship_text may NEVER be set to block. Config cannot configure D2 away." },
            "specialist_must_have_unevidenced": { "const": "flag" },
            "location_mismatch": { "const": "flag" },
            "pay_band_unstated": { "const": "flag" },
            "pay_below_floor": { "const": "flag" },
            "secondary_mismatch": { "const": "flag" }
          },
          "description": "Per mismatch type (item 9). Every key is pinned to flag: a secondary mismatch is a flag, never a block (D3), and pay_below_floor in particular can never contradict pay.below_floor_handling = flag_with_reason. Only the enumerated keys exist; no key creates a hard block outside the §4.3 list, and a config setting any key to block does not validate." }
      }
    },
    "fit": {
      "type": "object", "additionalProperties": false,
      "required": ["numeric_verdict_labels"],
      "properties": {
        "checklist_required": { "const": true, "description": "§4.4." },
        "verdict_labels": { "const": ["evidence_met", "evidence_unmet", "unknown", "cap_blocked"],
          "description": "§4.4. cap_blocked here is the verdict label for the cap_or_cooldown_active outcome only (§9.5)." },
        "numeric_verdict_labels": { "const": "prohibited" }
      }
    },
    "sponsorship": {
      "type": "object", "additionalProperties": false,
      "required": ["on_stated_ineligible", "unknown_state"],
      "properties": {
        "on_stated_ineligible": { "const": "flag_and_human_review" },
        "unknown_state": { "const": "unstated",
          "description": "§4.2: unstated stays unstated, never inferred." }
      }
    },
    "pay": {
      "type": "object", "additionalProperties": false,
      "required": ["below_floor_handling"],
      "properties": {
        "floor": { "type": ["number", "null"] },
        "floor_semantics": { "enum": ["walk_away", "target", null] },
        "company_type_flex": { "type": "array", "items": {
          "type": "object", "additionalProperties": false,
          "required": ["company_type", "effective_floor"],
          "properties": {
            "company_type": { "type": "string" },
            "effective_floor": { "type": "number" },
            "note": { "type": "string" }
          } } },
        "below_floor_handling": { "const": "flag_with_reason" }
      }
    },
    "capacity": {
      "type": "object", "additionalProperties": false,
      "description": "§6.1 item 10. Submission windows are instance config, never universal defaults.",
      "properties": {
        "applications_per_day": { "type": ["integer", "null"], "minimum": 0 },
        "followup_cadence": { "type": ["string", "null"] },
        "hours_per_day": { "type": ["number", "null"], "minimum": 0 },
        "submission_windows": { "type": "array", "items": { "type": "string" } }
      }
    },
    "runway": {
      "type": "object", "additionalProperties": false,
      "description": "§6.1 item 12.",
      "properties": {
        "deadline": { "type": ["string", "null"], "format": "date" },
        "note": { "type": ["string", "null"] }
      }
    },
    "accounts": { "type": "array",
      "description": "§6.1 item 13 + Q9: opaque label + channel + session-health requirement ONLY. Never an email address or credential; secrets stay in the vault.",
      "items": { "type": "object", "additionalProperties": false,
        "required": ["label", "channel"],
        "properties": {
          "label": { "type": "string" },
          "channel": { "type": "string" },
          "session_health_required": { "type": "boolean", "default": true }
        } } },
    "approval_posture": {
      "type": "object", "additionalProperties": false,
      "required": ["draft", "submit", "send", "reach_out"],
      "properties": {
        "draft":     { "enum": ["agent_acts", "stage_for_approval", "never"] },
        "submit":    { "enum": ["stage_for_approval", "never"] },
        "send":      { "enum": ["stage_for_approval", "never"] },
        "reach_out": { "enum": ["stage_for_approval", "never"] }
      },
      "description": "Per-action, never bundled. In v0.1, agent_acts exists for draft only: submit / send / reach_out can never be configured to act without per-item human approval (Q7, §7.1). Execution additionally always passes §7.1 + §7.4."
    },
    "adapters": { "type": "object",
      "additionalProperties": { "type": "object", "additionalProperties": false,
        "required": ["enforces_approval_gate"],
        "properties": {
          "enforces_approval_gate": { "type": "boolean",
            "description": "Declares intent only. Leaving draft_only requires passing the conformance test (§7.1, Q8), including §7.8 where applicable." },
          "mode": { "enum": ["full", "draft_only"] },
          "conformance_test_passed_at": { "type": ["string", "null"], "format": "date-time" }
        },
        "allOf": [
          { "if": { "properties": { "mode": { "const": "full" } },
                      "required": ["mode"] },
            "then": { "required": ["conformance_test_passed_at"],
                      "properties": { "conformance_test_passed_at":
                        { "type": "string", "format": "date-time" } } } }
        ] },
      "description": "Undeclared adapter = draft_only (§7.1). mode = full with a null or absent conformance_test_passed_at does not validate: full mode is attested, never self-declared (Q8)." },
    "metrics": {
      "type": "object", "additionalProperties": false,
      "required": ["screen_definition", "screen_excludes", "rate_requires", "small_n_method"],
      "description": "Fixed D1 rendering constants. The suppression parameters (min_support_n, completeness_floor) live ONLY in algorithms.rate_suppression below — one home, no mirror (§4.1).",
      "properties": {
        "screen_definition": { "const": "first_live_human_stage" },
        "screen_excludes": { "const": ["oa_only", "booked_not_held", "ai_led_interview", "one_way_video"] },
        "rate_requires": { "const": ["cohort", "definition", "outcome_column", "snapshot_date"] },
        "small_n_method": { "const": "clopper_pearson_95" }
      }
    },
    "algorithms": {
      "type": "object", "additionalProperties": false,
      "required": ["rate_suppression"],
      "description": "Registry pins (§4.0). An instance runs exactly the versions pinned here; changing a version is a deliberate config change.",
      "properties": {
        "rate_suppression": { "type": "object", "additionalProperties": false,
          "required": ["version", "min_support_n", "completeness_floor"],
          "properties": {
            "version": { "const": 1 },
            "min_support_n": { "type": "integer", "minimum": 1, "default": 30 },
            "completeness_floor": { "type": "number", "minimum": 0, "maximum": 1, "default": 0.9 }
          } }
      }
    },
    "operations": {
      "type": "object", "additionalProperties": false,
      "required": ["retry_cap", "hold_aging_days", "posting_window_days", "fetch_freshness_days"],
      "description": "Operational parameters (§4.0): single integers/durations, each with exactly one home — here. Prose names them; it never restates a value. The object itself is required in config (top-level required above): a config without operations does not validate.",
      "properties": {
        "retry_cap": { "const": 3,
          "description": "§7.8 gentle-retry cap: max attempts total, ruled Dec 20, 2026. A checkpoint stops all attempts regardless of the remaining count." },
        "hold_aging_days": { "type": "integer", "minimum": 1, "default": 14,
          "description": "§5.6 / §8: a Find or queue entry older than this is surfaced/escalated with its reason." },
        "posting_window_days": { "type": "integer", "minimum": 1, "default": 90,
          "description": "§5.4 fallback-fingerprint posting-date window length." },
        "fetch_freshness_days": { "type": "integer", "minimum": 0, "default": 7,
          "description": "§7.2: an official-URL fetch older than this does not satisfy a step that requires a fetch." }
      }
    },
    "drafting": {
      "type": "object", "additionalProperties": false,
      "description": "§7.7 anti-slop drafting gate configuration.",
      "properties": {
        "exemplar_corpus_ref": { "type": ["string", "null"],
          "description": "Pointer to the user's own exemplar corpus (real sent mail + named exemplar drafts) used by the §7.7 layer-3 voice anchor." }
      }
    },
    "prefill": { "type": "object",
      "additionalProperties": { "type": "object", "additionalProperties": false,
        "required": ["confirmed"],
        "properties": {
          "value": {},
          "prefill_source": { "enum": ["resume", "profile", "email", "user_typed", "generated_starter"] },
          "confirmed": { "type": "boolean" },
          "conflict_values": { "type": "array",
            "description": "Other sources' values, kept visible until the user picks (§6.2)." }
        } },
      "description": "Per-field prefill provenance for intake fields. Unconfirmed values gate nothing." },
    "plugins": {
      "type": "object", "additionalProperties": false,
      "description": "Optional side plugins (B-04 fix, v0.1.4). Absent = no plugins installed. Plugin-facing configuration lives here, inside the closed config schema, so a plugin never needs an unlisted key; enabling a plugin changes no gate and no other schema, and the core validates and runs identically with this object absent.",
      "properties": {
        "vocab_coaching": {
          "type": "object", "additionalProperties": false,
          "description": "Live vocab coaching (§14 addendum). Opt-in; off unless enabled here.",
          "properties": {
            "enabled": { "type": "boolean", "default": false },
            "reference_shelf": { "type": "array",
              "description": "The masters' reference shelf (§14): the practitioner vocabularies the plugin draws candidate terms from before any generic coinage. Shelf membership is configuration, never plugin-hardcoded; array order is the draw order.",
              "items": { "type": "object", "additionalProperties": false,
                "required": ["name"],
                "properties": {
                  "name": { "type": "string" },
                  "source": { "type": ["string", "null"],
                    "description": "Where the vocabulary or its root-source reading list lives (a publication, a posted list, a local file reference)." }
                } } }
          }
        }
      }
    }
  }
}
```

### 9.2 Find candidate (`find-candidate`)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "find-candidate",
  "type": "object",
  "additionalProperties": false,
  "required": ["find_id", "employer", "title", "source", "found_by", "found_at", "state"],
  "properties": {
    "find_id": { "type": "string",
      "description": "Minted once at append, lane-prefixed, never reused (§5.3)." },
    "employer": { "type": "string" },
    "title": { "type": "string" },
    "source_url": { "type": ["string", "null"], "format": "uri",
      "description": "The URL as received (board, aggregator, forwarded link). Always kept; never silently treated as official." },
    "official_url": { "type": ["string", "null"], "format": "uri",
      "description": "The employer's own careers page or its applicant-tracking page for this specific posting only (§5.6). A generic careers index or search page never resolves it. Null until resolved." },
    "url_fetched_at": { "type": ["string", "null"], "format": "date-time" },
    "req_id": { "type": ["string", "null"] },
    "req_id_source": { "enum": ["official_posting", "aggregator", "unknown", null],
      "description": "Where the req ID came from, recorded at append time — before dedupe runs. Only official_posting IDs ground the primary fingerprint (§5.4); an aggregator or agency listing ID is never treated as the employer's req ID." },
    "posted_at": { "type": ["string", "null"], "format": "date",
      "description": "Posting date where known; feeds the §5.4 fallback fingerprint's posting-date window." },
    "location": { "type": ["string", "null"] },
    "stated_years": { "type": ["string", "null"],
      "description": "As written in the posting; never normalized into a title judgment." },
    "stated_min_months": { "type": ["integer", "null"], "minimum": 0,
      "description": "Derived by the §4.3 parsing rule (smallest required figure × 12). Null when unparseable — the years checklist item is then unknown, never a silent pass (D3)." },
    "comp_band": { "type": ["string", "null"] },
    "sponsorship_state": { "enum": ["stated_eligible", "stated_ineligible", "unstated"] },
    "source": { "type": "string" },
    "found_by": { "type": "string", "description": "Lane/role label." },
    "found_at": { "type": "string", "format": "date-time" },
    "state": { "enum": ["unscored_hold", "queued", "duplicate", "cap_blocked", "stale_or_closed", "excluded", "ineligible"],
      "description": "A materialized projection of the Find's lifecycle events: on any disagreement the log-derived state wins and this value is regenerated (§5.6, projection precedence). excluded = the employer_excluded hard block (§4.3); ineligible = the eligibility_untruthful hard block (§4.3); neither is cap_blocked, which records only cap_or_cooldown_active." },
    "dedupe": { "type": ["object", "null"], "additionalProperties": false,
      "required": ["result"],
      "allOf": [
        { "if": { "properties": { "result": { "const": "duplicate_candidate" } },
                    "required": ["result"] },
          "then": { "required": ["confidence", "reasons"] } }
      ],
      "properties": {
        "result": { "enum": ["duplicate_candidate", "no_candidate_found"] },
        "confidence": { "enum": ["low", "medium", "high"],
          "description": "By basis (§5.4): exact official-req-ID match = high; non-exact req-ID near-match = medium; fallback = medium when employer+title+location all match, else low. Required when result = duplicate_candidate (the allOf above); a candidate without a confidence and reasons does not validate (§5.4)." },
        "fingerprint_basis": { "enum": ["official_req_id", "fallback"] },
        "reasons": { "type": "array", "items": { "type": "string" } },
        "candidates": { "type": "array",
          "description": "Every candidate reference the dedupe run produced (§5.4). A Find may match several records at once — a Process and another Find, or two Finds — and each candidate is decided independently; promotion requires every candidate in this list cleared or decided (§5.6). The dedupe-level matched_process_id / matched_find_id / queue_id fields mirror the strongest still-open candidate, or the confirmed one.",
          "items": { "type": "object", "additionalProperties": false,
            "required": ["confidence", "reasons"],
            "oneOf": [
              { "properties": { "matched_process_id": { "type": "string" } },
                "required": ["matched_process_id"] },
              { "properties": { "matched_find_id": { "type": "string" } },
                "required": ["matched_find_id"] }
            ],
            "properties": {
              "confidence": { "enum": ["low", "medium", "high"] },
              "fingerprint_basis": { "enum": ["official_req_id", "fallback"] },
              "reasons": { "type": "array", "items": { "type": "string" } },
              "matched_process_id": { "type": ["string", "null"] },
              "matched_find_id": { "type": ["string", "null"] },
              "queue_id": { "type": ["string", "null"] },
              "cleared_by": { "type": ["string", "null"] },
              "cleared_reason": { "type": ["string", "null"] }
            } } },
        "matched_process_id": { "type": ["string", "null"] },
        "matched_find_id": { "type": ["string", "null"],
          "description": "Find-vs-Find staging match (§5.6): two unpromoted copies of one posting can never both promote." },
        "queue_id": { "type": ["string", "null"],
          "description": "The confirmation-queue entry (§9.6) holding this candidate while undecided. An open candidate blocks promotion (§5.6)." },
        "cleared_by": { "type": ["string", "null"],
          "description": "Role that cleared the match (tracker_writer, §5.4 Q5), with the dedupe_match_cleared event as the record." },
        "cleared_reason": { "type": ["string", "null"] }
      } },
    "flags": { "type": "array", "items": {
      "type": "object", "additionalProperties": false,
      "required": ["type"],
      "properties": {
        "type": { "type": "string" },
        "reason": { "type": "string" }
      } } }
  }
}
```

### 9.3 Application (`application`)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "application",
  "type": "object",
  "additionalProperties": false,
  "required": ["application_id", "process_id", "employer", "title", "submitted_at", "account_label"],
  "properties": {
    "application_id": { "type": "string",
      "description": "Minted locally once at submission (§5.3). Never derived from free text, never reused." },
    "process_id": { "type": "string" },
    "employer": { "type": "string" },
    "title": { "type": "string" },
    "req_id": { "type": ["string", "null"] },
    "official_url": { "type": ["string", "null"], "format": "uri" },
    "submitted_at": { "type": "string", "format": "date-time" },
    "account_label": { "type": "string",
      "description": "Opaque user-defined label matching a config accounts[] entry (Q9). Never an email address or credential." },
    "resume_variant": { "type": ["string", "null"] },
    "referral_state": { "enum": ["none", "requested", "confirmed", "unknown"] },
    "confirmation": { "type": ["object", "null"], "additionalProperties": false,
      "properties": {
        "kind": { "enum": ["screenshot", "confirmation_email", "portal_record"] },
        "ref": { "type": "string" }
      } }
  }
}
```

### 9.4 Event (`event`)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "event",
  "type": "object",
  "additionalProperties": false,
  "required": ["event_id", "type", "at", "actor", "evidence_source"],
  "oneOf": [
    { "required": ["process_id"],
      "properties": { "process_id": { "type": "string", "minLength": 1 },
                      "find_id": { "type": "null" },
                      "queue_id": { "type": "null" },
                      "run_id": { "type": "null" } } },
    { "required": ["find_id"],
      "properties": { "find_id": { "type": "string", "minLength": 1 },
                      "process_id": { "type": "null" },
                      "queue_id": { "type": "null" },
                      "run_id": { "type": "null" } } },
    { "required": ["queue_id"],
      "properties": { "queue_id": { "type": "string", "minLength": 1 },
                      "process_id": { "type": "null" },
                      "find_id": { "type": "null" },
                      "run_id": { "type": "null" } } },
    { "required": ["run_id"],
      "properties": { "run_id": { "type": "string", "minLength": 1 },
                      "process_id": { "type": "null" },
                      "find_id": { "type": "null" },
                      "queue_id": { "type": "null" } } }
  ],
  "properties": {
    "event_id": { "type": "string" },
    "process_id": { "type": ["string", "null"],
      "description": "Subject option 1 of 4: exactly one subject is present-and-non-null (the oneOf above pins the chosen subject to a string and the other three to null-or-absent). Process-scoped events carry process_id. See the serializer contract after this schema." },
    "find_id": { "type": ["string", "null"],
      "description": "Subject option 2 of 4: Find-scoped events (the whole pre-promotion lifecycle: find_appended, find_state_changed, dedupe_match_cleared, capability_blocked on a Find) carry find_id — a Find has no process_id before promotion (§5.3)." },
    "queue_id": { "type": ["string", "null"],
      "description": "Subject option 3 of 4: queue-scoped events (queue_decision, duplicate_confirmed, process_candidate_created) carry the confirmation-queue entry ID (§9.6)." },
    "run_id": { "type": ["string", "null"],
      "description": "Subject option 4 of 4: run/cohort-scoped events (run_incomplete, capability_blocked at run scope, reconciliation_completed) carry run_id." },
    "application_id": { "type": ["string", "null"],
      "description": "Null for application-less processes (§5.5)." },
    "origin": { "enum": ["application", "outreach", "referral", "inbound", "agency", null],
      "description": "Set on process_created only (§5.5); this field is origin's schema home." },
    "type": { "enum": [
      "process_created", "application_submitted", "stage_reached",
      "stage_outcome_confirmed", "debrief_recorded", "gap_recorded", "gap_closed",
      "employer_response", "rejection", "offer", "outreach_sent", "followup_sent",
      "reply_received", "approval_granted", "approval_denied", "approval_text_only",
      "send_executed", "submit_executed", "human_override", "correction",
      "reconciliation_completed", "run_incomplete", "capability_blocked",
      "find_appended", "find_state_changed", "dedupe_match_cleared",
      "duplicate_confirmed", "queue_decision", "process_candidate_created", "note"
    ],
      "description": "There is NO separate screen event type: a D1 screen is recorded as exactly one stage_reached event with stage = 'screen' (held, not booked, not OA-only) — one event per stage, never two, so funnels cannot double-count. approval_text_only is distinct from approval_granted: text approval never authorizes a send (§7.1). Human-only types — approval_*, human_override, stage_outcome_confirmed, duplicate_confirmed — require actor = the configured human role (§9.1 human_role) AND the human confirmation append path; agent channels cannot write them at all (§7.1). employer_response = first employer-initiated contact of any kind excluding auto-acknowledgements, kind recorded (§5.8). reply_received must carry the §5.8 minimum (channel, kind, linked outreach event + touch number in detail). reconciliation_completed records that tracker+calendar+mail were reconciled for a window; its detail must carry window_start, window_end, and sources_reconciled[]; until it exists, output for that window is provisional (§8). capability_blocked records a degraded-mode block: detail names the blocked action and the missing capability, and detail.outcome = 'blocked_missing_capability' (§7.2). queue_decision records a confirmation-queue decision (detail: decision + reason, §9.6); dedupe_match_cleared and duplicate_confirmed are the two dedupe decisions with their own types (§5.4). A dedupe decision emits both its typed event and a queue_decision event; a decision on any other queue kind emits the queue_decision alone (§5.4, emission rule). find_state_changed records a Find state transition (detail: from_state, to_state; on a dedupe re-point, repointed_from_find_id + repointed_to_process_id, §5.6)." },
    "at": { "type": "string", "format": "date-time" },
    "actor": { "type": "string",
      "description": "Role label. Reserved human-only types are listed in the type description above; the append-path enforcement is §7.1." },
    "evidence_source": { "enum": ["tracker", "mail", "portal", "calendar", "confirmation", "human_report"],
      "description": "'tracker' = the tracker's log-backed record system, never a regenerated view (§5.2)." },
    "evidence_ref": { "type": ["string", "null"] },
    "stage": { "type": ["string", "null"],
      "description": "For stage_reached: a rung of the canonical ladder (applied/screen/round/final/offer, Q10) plus an optional free sublabel in detail. Monotonic, recorded separately from status." },
    "stage_status": { "enum": ["held", "booked", "cancelled", "rescheduled", "no_show", null],
      "description": "Booked != held (§5.5). A stage with no stage_outcome_confirmed event renders as 'booked, unconfirmed'." },
    "payload_sha256": { "type": ["string", "null"],
      "description": "Required on approval_granted, send_executed, and submit_executed; must match (§7.1)." },
    "instruction_id": { "type": ["string", "null"],
      "description": "Binds an approval/execution chain to an instruction record (§9.7); a denial locks the payload until a new instruction_id appears (§7.1)." },
    "corrects_event_id": { "type": ["string", "null"],
      "description": "Required when type = correction; the corrected event is never modified (§5.2)." },
    "incomplete": { "type": "boolean", "default": false },
    "detail": { "type": "object", "description": "Event-type-specific fields." }
  }
}
```

**Subject rule and serializer contract.** An event names exactly one subject:
exactly one of `process_id` / `find_id` / `queue_id` / `run_id` is present with a
non-null string value, and the other three are **absent or null** — the `oneOf`
above pins the chosen subject to `"string"` and each unused subject to `"null"`,
so presence alone never counts as a subject. The two serializations of an unused
subject (key omitted, key present with value `null`) are equivalent: a writer
MAY emit either, a reader MUST accept either, and a validator MUST reject both
an event with zero non-null subjects (e.g. only `process_id: null`) and an
event with two or more non-null subjects. Conformance tests for both failure
directions are named in §11 gate (2).

### 9.5 Checklist (`checklist`)
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "checklist",
  "type": "object",
  "additionalProperties": false,
  "required": ["items", "verdict"],
  "anyOf": [ { "required": ["process_id"] }, { "required": ["find_id"] } ],
  "not": { "required": ["process_id", "find_id"] },
  "properties": {
    "process_id": { "type": "string",
      "description": "Set once the Process exists. Exactly one of process_id / find_id is present: pre-promotion checklists reference the Find; promotion re-points the checklist to the minted process_id, recorded by the promotion's find_state_changed event (§5.6) whose detail names the checklist's new process_id. A checklist is not an event and has no event_id, so a correction event (corrects_event_id, §9.4) can never target it." },
    "find_id": { "type": "string",
      "description": "Set pre-promotion, when no process_id exists yet (§5.6)." },
    "items": { "type": "array", "minItems": 1, "items": {
      "type": "object", "additionalProperties": false,
      "required": ["must_have", "state"],
      "properties": {
        "must_have": { "type": "string",
          "description": "Copied from the posting text (D4)." },
        "state": { "enum": ["met", "unmet", "unknown"] },
        "basis": { "type": ["string", "null"],
          "description": "Which verified claim or evidence supports met/unmet." }
      } } },
    "verdict": { "enum": ["evidence_met", "evidence_unmet", "unknown", "cap_blocked"] },
    "hard_block_reason": { "enum": ["eligibility_untruthful", "cap_or_cooldown_active",
                                     "duplicate_confirmed", "employer_excluded", null],
      "description": "The hard-block outcome recorded with the verdict — one of the four §4.3 hard blocks, or null. verdict = cap_blocked has exactly ONE legal producer — cap_or_cooldown_active — and the allOf below enforces hard_block_reason = 'cap_or_cooldown_active' for it. A confirmed duplicate is NOT cap_blocked: its verdict is evidence_unmet with hard_block_reason = 'duplicate_confirmed'; eligibility_untruthful and employer_excluded likewise record their own names with verdict evidence_unmet. verdict = evidence_met or unknown carries hard_block_reason = null (enforced below). cap_blocked may never be produced for sponsorship (D2)." }
  },
  "allOf": [
    { "if": { "properties": { "verdict": { "const": "cap_blocked" } },
                "required": ["verdict"] },
      "then": { "properties": { "hard_block_reason": { "const": "cap_or_cooldown_active" } },
                "required": ["hard_block_reason"] } },
    { "if": { "properties": { "verdict": { "const": "evidence_met" } },
                "required": ["verdict"] },
      "then": { "properties": { "hard_block_reason": { "type": "null" } } } },
    { "if": { "properties": { "verdict": { "const": "unknown" } },
                "required": ["verdict"] },
      "then": { "properties": { "hard_block_reason": { "type": "null" } } } },
    { "if": { "properties": { "verdict": { "const": "evidence_unmet" } },
                "required": ["verdict"] },
      "then": { "properties": { "hard_block_reason":
                  { "not": { "const": "cap_or_cooldown_active" } } } } }
  ]
}
```

### 9.6 Confirmation-queue entry (`confirmation-queue-entry`)
The queue (§5.4, §5.5, §14) is a typed record, not a pile. An entry is a working
record: every transition is also an event (§9.4), so the entry can be rebuilt from
the log and no decision exists only inside the entry.
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "confirmation-queue-entry",
  "type": "object",
  "additionalProperties": false,
  "required": ["queue_id", "kind", "reason", "status", "created_at", "created_by"],
  "properties": {
    "queue_id": { "type": "string",
      "description": "Minted once at entry creation; the queue_id is the §9.4 subject for queue_decision / duplicate_confirmed / process_candidate_created events." },
    "kind": { "enum": ["dedupe_match", "process_candidate", "reposted_req", "hold_aging"],
      "description": "dedupe_match: an undecided duplicate candidate (§5.4). process_candidate: a calendar-only stage candidate (§5.5). reposted_req: an exact req-ID match against a closed Process (§5.4). hold_aging: an aged unresolved-URL Find awaiting the human's retirement decision (§5.6); deciding it sets status = expired and moves the Find to stale_or_closed." },
    "subject_find_id": { "type": ["string", "null"] },
    "candidate_ref": { "type": ["string", "null"],
      "description": "Staging reference for a Process candidate that has no find_id/process_id yet (calendar-only evidence, §5.5)." },
    "matched_process_id": { "type": ["string", "null"] },
    "matched_find_id": { "type": ["string", "null"] },
    "confidence": { "enum": ["low", "medium", "high", null],
      "description": "Dedupe confidence by basis (§5.4); null for process candidates." },
    "reason": { "type": "string" },
    "reasons": { "type": "array", "items": { "type": "string" } },
    "status": { "enum": ["open", "cleared", "confirmed", "rejected", "expired"],
      "description": "open = undecided (an open dedupe_match blocks promotion of its Find, §5.6). cleared = tracker_writer cleared a non-blocking match (Q5). confirmed = human confirmed (a duplicate, or a Process candidate to mint). rejected = human decided against. expired = aged out under the aging rule below." },
    "decided_by": { "type": ["string", "null"],
      "description": "Role that decided. confirmed on a dedupe_match requires the human role (§5.4, Q5)." },
    "decided_at": { "type": ["string", "null"], "format": "date-time" },
    "decision_reason": { "type": ["string", "null"] },
    "created_at": { "type": "string", "format": "date-time" },
    "created_by": { "type": "string" }
  }
}
```
**Queue aging rule.** An entry's age is `now − created_at`, computed at render
time. Open entries render in §8 with age; an open entry older than
`operations.hold_aging_days` is escalated (shown first, with reason and decider).
Entries never auto-expire silently: `expired` is set only by a recorded
`queue_decision` event (by the `tracker_writer` for non-blocking kinds, by the
human for a `dedupe_match` or `hold_aging` entry), never by the passage of
time alone.

### 9.7 Instruction and Draft (`instruction`, `draft`)
§7.1's machinery is typed: instruction IDs and draft records are records, not
conventions.
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "instruction",
  "type": "object",
  "additionalProperties": false,
  "required": ["instruction_id", "issued_by", "issued_at", "status"],
  "properties": {
    "instruction_id": { "type": "string",
      "description": "Minted only when a human issues an instruction (§7.1). Agents cannot mint instruction records." },
    "issued_by": { "type": "string",
      "description": "The configured human role (§9.1 human_role)." },
    "issued_at": { "type": "string", "format": "date-time" },
    "scope": { "type": ["string", "null"],
      "description": "What the instruction covers (item, thread, or batch reference)." },
    "status": { "enum": ["active", "consumed", "superseded"] }
  }
}
```
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "draft",
  "type": "object",
  "additionalProperties": false,
  "required": ["draft_id", "kind", "body", "payload_sha256", "status", "created_at", "created_by"],
  "properties": {
    "draft_id": { "type": "string" },
    "kind": { "enum": ["email", "followup", "reachout", "application_payload"] },
    "body": { "type": "string",
      "description": "The exact text as it would be shown for approval (§7.1). Any edit changes payload_sha256 and voids prior approval." },
    "payload_sha256": { "type": "string" },
    "instruction_id": { "type": ["string", "null"] },
    "status": { "enum": ["draft", "presented", "approved", "denied", "executed"],
      "description": "A draft record is never itself executable: the executor rejects draft records (§7.1). Status moves only via approval/denial/execution events (§9.4) bound to payload_sha256 under a live instruction_id." },
    "created_at": { "type": "string", "format": "date-time" },
    "created_by": { "type": "string" }
  }
}
```

### 9.8 Cap-ledger entry (`cap-ledger-entry`)
The cap ledger (§6.1 item 7) is a file of entries in this shape, pointed to by
§9.1 `history.cap_ledger_ref`. The validator's `cap_or_cooldown_active` check
reads only these entries — a cap that is not an entry in this shape does not
exist for the gate. Intake history answers (§6.1 item 7) are input only: a
cool-down learned at intake exists for the gate solely as a `cooldown` entry
materialized here; config carries no second copy of it (§9.1 `history` holds
the ledger pointer and per-requisition history, nothing else).
```json
{
  "$schema": "https://json-schema.org/draft/2020-12/schema",
  "$id": "cap-ledger-entry",
  "type": "object",
  "additionalProperties": false,
  "required": ["employer", "scope", "kind", "source", "recorded_at"],
  "allOf": [
    { "if": { "properties": { "scope": { "const": "requisition" } },
                "required": ["scope"] },
      "then": { "properties": { "req_id": { "type": "string" } },
                "required": ["req_id"] } },
    { "if": { "properties": { "kind": { "const": "max_applications" } },
                "required": ["kind"] },
      "then": { "properties": { "limit": { "type": "integer" },
                                "window_days": { "type": "integer" } },
                "required": ["limit", "window_days"] } },
    { "if": { "properties": { "kind": { "const": "cooldown" } },
                "required": ["kind"] },
      "then": { "properties": { "cooldown_until": { "type": "string" } },
                "required": ["cooldown_until"] } }
  ],
  "properties": {
    "employer": { "type": "string" },
    "scope": { "enum": ["employer", "requisition"],
      "description": "Whether the cap binds the whole employer or one requisition." },
    "req_id": { "type": ["string", "null"],
      "description": "Required non-null when scope = requisition (the allOf above enforces it; normalized per §5.4)." },
    "kind": { "enum": ["max_applications", "cooldown"] },
    "limit": { "type": ["integer", "null"], "minimum": 1,
      "description": "For max_applications: the maximum permitted applications inside window_days." },
    "window_days": { "type": ["integer", "null"], "minimum": 1 },
    "cooldown_until": { "type": ["string", "null"], "format": "date",
      "description": "For cooldown: the first date the pursuit may resume." },
    "source": { "type": "string",
      "description": "Where the cap came from (employer notice, portal message, user ruling) — a pointer, never prose-only." },
    "recorded_at": { "type": "string", "format": "date-time" }
  }
}
```

## 10. Skills layer (guidance only)

- Skills are Markdown playbooks, one per stage (find, verify, screen, submit, outreach,
  follow-up, prep). They carry the *how*: sequence, wording patterns, worked examples
  (synthetic only).
- Skills may reference gates; they may not create, weaken, or restate them. If a skill
  and the validator disagree, the validator wins and the skill gets a correction.
- Proven patterns a skill set should ship with (from the reference process review):
  verify-on-official-posting before apply; named-person outreach (never a generic
  inbox); recheck-before-send; scoped Sent/Drafts proof for send claims; session-health
  check before a send/apply wave; steelman prep before major calls.
- Anti-patterns a skill set should name explicitly: unscoped mailbox search as send
  proof; reply helpers that bake quoted thread text into the outgoing body; trusting
  batch summaries over full threads; acting on tracker state without a live recheck;
  retrying through an account checkpoint.
- Drafting skills route every draft through the anti-slop drafting gate (§7.7);
  layers 1–2 of the gate are validator-side, layer 3 (voice anchor) runs in the
  skill with the human as judge, layer 4 is the §7.1 approval gate. The skill
  teaches the sequence; it never weakens a layer.

### 10.1 Prep-packet contract (prep loop, part 2)
Before **every** scheduled call, the harness builds a packet specific to that one
interview:
- **Company brief** — what they build, recent news, the hiring team's actual problem.
- **Interviewer brief** — from public/official sources only (role, background, posts,
  talks).
- **Stage brief** — what this stage at this company tests, from official
  process/candidate pages where published.
- **Predicted questions** — from the posting + prior rounds' debriefs and gaps for
  that Process (§5.7); predicted questions are generated from this round's gaps and
  the role's posting before generic prep (steelman the interviewer).
- **Talking points** — tying the user's verified claims to that team's problems.
  Claims discipline applies: nothing unverified enters the packet (§7.5 gate 6).
- Delivered ahead of the call in two depths: a **2-minute scan** and the **full
  version**. Generic prep is the fallback only when a packet cannot be built, and
  the packet must say so.

## 11. Phase gates this spec must satisfy (from PLAN v0.2)

Phase 3 exit criteria (build phase, not this spec) — recorded here so the spec is
checked against them. Each gate names its steps and its pass artifact; a gate
without both is not a gate.

**(1) End-to-end synthetic run.** One synthetic instance, driven through every
stage in order: intake from a synthetic profile → Find appended → dedupe run →
promotion → checklist → application staged → approval → submit (sandboxed) →
stage event recorded → reconciliation → funnel rendered. *Proof artifact:* the
complete event log of the run plus the dashboard rendered from that log alone,
each expected event present exactly once.

**(2) Approval-gate conformance suite.** Assertions, each pass/fail: exact-text
SHA-256 binding (any payload drift refuses execution); idempotency (one approval
event cannot execute twice); a draft record cannot execute; a denial locks the
payload until a new `instruction_id` exists; reserved human-only event types
cannot be appended from an agent channel; the §7.4 recheck runs at send time (a
fixture whose thread state moved past the draft's premise is blocked); the §7.8
retry cap is exactly `operations.retry_cap` (3) and a checkpoint stops all
attempts immediately, at any count; the §9.4 event subject rule in both failure
directions — an event whose only subject key is null (zero non-null subjects)
is rejected, an event with exactly one non-null subject and the remaining
subject keys serialized as explicit nulls validates, and an event with two
non-null subjects is rejected.

**(3) Degraded-mode conformance test.** Two fixtures: the §7.2 read-only,
mail-less agent (blocked from promotion, submission, and completeness claims),
and a finder whose official-URL fetch is down (blocked from promotion, with the
block recorded as a `capability_blocked` event — the held Find names its reason).

**(4) 8 offline replay tests.** Synthetic/anonymized fixtures only, reproducible
in CI; an additional private replay on local copies of real records may be run
locally and never enters the public repo. The 8 scenarios, each with a named
expected final state:
  1. *Calendar-only stage* — a stage evidenced only by a calendar invite mints a
     Process candidate into the confirmation queue (§5.5); the candidate renders
     in the funnel as a provisional, unconfirmed candidate until decided — that
     is what "survives the funnel" means for a queue item.
  2. *Booked ≠ held* — a booked stage with no `stage_outcome_confirmed` renders
     "booked, unconfirmed" and counts toward no screen rate (D1).
  3. *Application-less entry* — a Process entering the ladder at `round` with no
     application validates and counts in an all-processes cohort (§5.5).
  4. *Dedupe candidate, not auto-block* — a high-confidence exact-fingerprint
     match produces a queue candidate only; no `duplicate_confirmed` exists until
     a human event creates it (§5.4, Q5).
  5. *Sponsorship flag* — a stated-no-sponsorship posting yields a flag routed
     to human review; no config produces a block for it (D2).
  6. *Own-follow-up honesty* — a "responded" figure excludes the user's own
     follow-up events; only `employer_response` counts (§5.8, §8).
  7. *Denial lock* — after `approval_denied`, the same payload cannot execute
     until a new `instruction_id` exists (§7.1, §9.7).
  8. *Degraded default-deny* — with a required capability down, the action
     changes no state, claims nothing, and the block is recorded (§7.2).

Nothing in this spec is a build go (D5).

**Benchmark sequencing (ruled Dec 20, 2026).** Build first, benchmark after. The
public benchmark — a frozen task suite with a held-out split, a labeling policy equal
to this spec, deterministic scoring, gate violations scored as hard fails (never
averaged away), a one-command runner, and a freeze rule (the system under test may
never edit its own benchmark) — ships with Phase 5 or as a follow-on, after v0.1
passes its exit gates. It is **not** a Phase 3 exit criterion. Fixtures are synthetic
or anonymized only.

### 11.1 Research quarantine — external benchmark inputs
A prior set of external-benchmark research inputs is **research input, not spec
input**. Its baselines predate a later evidence reconciliation and are stale; its
proposed fit gate (a numeric submit threshold, title hard-outs, a CSV fit column)
directly conflicts with ruled D3/D4 and must not enter this spec. Borrowable
engineering patterns from it (a portal registry with live-URL checks; a
deterministic pre-filter) are noted as Phase 3 options only. Schema ideas enter
this spec only through the Q-rulings, in event terms (Q4's reply minimum, §5.8),
never as imported columns. (Provenance for this note lives in the project's
decision log, not in the spec.)

## 12. Ruled questions (all ruled Dec 20, 2026)

The draft's 10 open questions were ruled in a single walkthrough on Dec 20, 2026.
No open questions remain in v0.1.

1. **Q1 — Suppression defaults.** Ships as the named algorithm `rate_suppression` v1
   (§4.0, §4.1): `min_support_n: 30` / `completeness_floor: 0.90` as configurable
   starting defaults. Below threshold, raw counts render; the percentage is suppressed.
2. **Q2 — Role-family taxonomy.** Per-instance, never canonical. The starter list is
   generated from the user's own profile, resume, and stated goal; the user confirms
   or corrects it. No family rate renders until the taxonomy is recorded and
   versioned (§6.1 item 3).
3. **Q3 — First response.** The first employer-initiated contact of any kind,
   excluding auto-acknowledgements; `kind` recorded with the event (§5.8).
4. **Q4 — Outreach reply minimum.** Reply event = process_id, channel, date, kind,
   evidence source, linked outreach event + touch number (§5.8).
5. **Q5 — Confirmation-queue ownership.** The `tracker_writer` may clear non-blocking
   dedupe matches with a logged reason; only the human confirms a duplicate that
   produces the hard block (§5.4).
6. **Q6 — Override scope.** Per-item only in v0.1; nothing silently learned. The
   harness may ask a scoped promotion prompt ("should this become a standing rule?")
   — it may fire on the first override — and only the user's yes promotes it, as a
   deliberate config/skill change (§7).
7. **Q7 — Pre-approved send classes.** None in v0.1. Exact-text per-item approval is
   non-negotiable (§7.1). A conscious divergence from "never block on the human";
   revisit only on dogfood data.
8. **Q8 — Adapter attestation.** A conformance test is required before an adapter
   leaves draft-only mode; self-declaration declares intent only (§7.1).
9. **Q9 — Multi-account identity.** Opaque label + `channel` + session-health
   requirement per label; never an address or credential (§6.1 item 13, §9.1).
10. **Q10 — Stage vocabulary.** Canonical ladder `applied → screen → round → final →
    offer` with a free sublabel; application-less processes may enter at any rung.
    The vocabulary is alive: the starter vocabulary is generated at install, aligned
    to the user's field, expertise, education, and search context, and evolves
    through glossary versioning (§14) — including on-the-fly term suggestions the
    user picks or edits, live vocab coaching during communication, and root-source
    reading suggestions (§14, addendum ruled Dec 20, 2026).

## 13. What this spec deliberately does not do

- **No code, no repo, no build.** This is a Phase 2 document (D5). Nothing here
  authorizes Phase 3.
- **No auto-apply or auto-send defaults.** The harness never gains send authority;
  approval posture is the user's per-action config, and execution always passes
  §7.1 + §7.4.
- **No instance defaults.** No user's salary floor, years figure, city list, employer
  names, cap ledger, or schedule windows appear as defaults. Examples are marked and
  synthetic.
- **No hosted service or account requirement.** Local files (JSONL log + regenerated
  views) are a complete implementation target.
- **No people-discovery or email-verification tooling.** Discovery routes are
  instance-configured adapters behind the named-person rule (§7.6); the spec does not
  pick vendors.
- **No resume content.** Claims discipline is specified (§7.5 gate 6); resume text,
  variants, and tailoring quality are the user's and the skills' concern.
- **Prep loop is in; negotiation and post-offer are out.** Post-call confirmation,
  optional debrief + gaps, and per-call prep packets are v0.1 scope (§5.7, §10.1).
  Negotiation and post-offer process stay out of v0.1; the funnel ends at offer
  events.
- **No shared user dataset.** Rates are computed per instance, from that instance's
  log, under D1. This bars pooling user data — it does **not** ban the public task
  benchmark (§11), which runs on synthetic fixtures and shares no user data.
- **No silent conflict resolution.** Where sources disagree (prefill conflicts,
  tracker vs mail vs calendar), the spec requires both values to stay visible. It
  never defines an automatic winner.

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

## Appendix A — Changelog
- **v0.1.4 — Dec 20, 2026:** Amendment patch on Ashutosh's ruling of Dec 20, 2026
  ("Delete fit_score, run the Brief G fix pass, then start S0"). Unlike
  v0.1.1–v0.1.3, this version changes a ruling: D4 is amended. No other ruling
  (D1–D3, D5, Q1–Q10) changes and no algorithm parameter changes.
  - D4 amended — `fit_score` deleted entirely (Brief G SF-03). §3 D4 rewritten:
    the checklist is the only fit signal. §4.4: the `numeric_score` config block
    removed; `numeric_verdict_labels: prohibited` retained as the guard against
    number-derived verdict labels. §9.1 `fit`: `numeric_score_sufficient_alone`
    removed from `required` and `properties`. §9.5: the `fit_score` property
    removed from the checklist schema. Fixture records refreshed to match —
    5 config records and 6 checklist records in the refreshed replay corpus
    carried the deleted keys (every checklist value was `null` in practice).
  - B-04 — Plugin configuration contradiction closed. §9.1 gains a closed,
    optional `plugins` object: the vocab-coaching enable flag and the masters'
    reference shelf now have a legal home under `additionalProperties: false`,
    so PLAN §4.1's shelf-as-configuration no longer breaks config validation.
    §14's vocab-coaching addendum gains the plugin-boundary paragraph:
    proposals are entry-format-validated data records, and the plugin holds no
    write path into the log, the glossary, or config. PLAN v0.3.1 §4.1 carries
    the matching build contract (out-of-process data-in/data-out runner).
- **v0.1.3 — Dec 20, 2026:** Nit-only patch closing the four defects from the
  Brief D verification of v0.1.2 (V012-01–V012-04). No ruling (D1–D5, Q1–Q10)
  changed; no algorithm parameter changed; no other schema semantics changed.
  - V012-01 — §9.4: `"minLength": 1` added to the chosen subject property in
    each of the four `oneOf` branches, so an empty-string subject no longer
    validates; a subject is a nonempty string (completes F-01).
  - V012-02 — §9.5: a fourth `if/then` in the checklist `allOf` forbids
    `hard_block_reason = "cap_or_cooldown_active"` when
    `verdict = "evidence_unmet"`, matching the §9.5 prose.
  - V012-03 — §9.2: `dedupe.candidates[]` items gain a two-branch `oneOf`
    requiring a non-null `matched_process_id` or a non-null `matched_find_id`,
    so a candidate must reference a Process or a Find.
  - V012-04 — §9.6/§14: `hold_aging` wording aligned — the queue-aging rule
    now names `hold_aging` entries as human-decided alongside `dedupe_match`,
    and the §14 Confirmation queue entry lists aged unresolved-URL holds.
- **v0.1.2 — Dec 20, 2026:** Surgical patch closing the v0.1.1 re-review findings
  (V011-01–V011-09) and the finder-lane note findings (F-01–F-05). No ruling
  (D1–D5, Q1–Q10) changed; no algorithm parameter changed.
  - V011-01 — §9.4 event subject rule redefined: the `oneOf` pins the chosen
    subject to a string and the unused subjects to null-or-absent, so a
    subjectless event is rejected and explicit-null serialization validates;
    serializer contract stated in §9.4 prose; conformance tests named in §11.
  - V011-02 — §9.1 `gate.block_flag_choices`: all five secondary-mismatch keys
    pinned to `flag` (const), so config cannot contradict the closed §4.3
    hard-block list or `pay.below_floor_handling`; §4.3 and §6.1 item 9 prose
    aligned (per-item override and exclusions are the only stop paths).
  - V011-03 — §9.1: `operations` added to top-level `required` with its own
    inner `required`; an adapter at `mode = "full"` now requires a non-null
    `conformance_test_passed_at`.
  - V011-04 — §9.6 `kind` gains `hold_aging`, so the §5.6 aged-Find retirement
    path names a valid queue decision (also closes F-05).
  - V011-05 — §9.2: `req_id_source` moved to top level beside `req_id`; Find
    `state` gains `excluded` and `ineligible`; `dedupe` requires `confidence`
    and `reasons` when its result is `duplicate_candidate`.
  - V011-06 — §9.1 `history.in_cooldown` removed (intake cool-downs exist for
    the gate only as §9.8 entries, materialized before gating); §9.8 gains
    conditional requirements (`req_id` for requisition scope, `limit` +
    `window_days` for `max_applications`, `cooldown_until` for `cooldown`).
  - V011-07 — §9.5: `cap_block_reason` renamed `hard_block_reason`, closed to
    the four §4.3 hard-block names or null, and forced null for `evidence_met`
    and `unknown` verdicts; checklist re-pointing is recorded by the
    promotion's `find_state_changed` event, not a `correction` event.
  - V011-08 — Nits: §14 `cap_blocked` entry now says "fifth block"; §9.1
    `human_role` description includes `duplicate_confirmed`; internal review
    IDs removed from normative text (§9.1, §9.5, §6.1); `employer_response`
    added to the §14 noun-event list; `Cap ledger` glossary entry added (§14).
  - V011-09 — §5.4/§9.4/§9.6: queue-decision event emission stated exactly —
    a dedupe decision emits its typed event plus one `queue_decision`; other
    kinds emit the `queue_decision` alone (plus any state-change event it
    causes).
  - F-01 — Same defect as V011-01, closed by the same §9.4 fix: a nonempty
    subject is required, the serializer contract is defined, and conformance
    tests for both serialization cases are named in §11 gate (2).
  - F-02 — §5.6/§9.2: projection precedence defined (the log-derived state is
    authoritative; the stored `state` is a regenerated projection); dedupe
    carries a `candidates` list so multiple candidate references are
    representable; Find-match re-pointing is defined as a `find_state_changed`
    event carrying `repointed_from_find_id` / `repointed_to_process_id`.
  - F-03 — §5.3: provisional idempotency keys (source-independent fallback
    fingerprint + req ID when supplied) and URL normalization defined for
    appends before official-URL resolution; canonical key replaces the
    provisional key on resolution; dedupe and atomic promotion unchanged.
  - F-04 — §5.6/§9.2: official-URL resolution requires role-specific official
    content — the specific posting; a generic careers page leaves the Find in
    `unscored_hold` as unresolved-generic.
  - F-05 — Same gap as V011-04, closed by the same fix: the aged-Find
    retirement path is a decision on a `hold_aging` queue entry (§9.6), and
    the hold reason is the entry's recorded `reason`.
- **v0.1.1 — Dec 20, 2026:** Fix pass (ruled the same day) folding in the overnight
  reviews of v0.1. Schema subjects fixed: an Event names exactly one subject
  (process / find / queue / run), so Find-lifecycle, queue, and cohort events
  validate (SPEC-01, W-01); Find lifecycle is in the log. `cap_blocked` has one
  definition everywhere — the `cap_or_cooldown_active` outcome label only
  (SPEC-02). Dedupe never auto-confirms: even an exact-fingerprint match is a
  high-confidence queue candidate; `duplicate_confirmed` is human-event-only per
  Q5, with req-ID normalization and a re-post rule (SPEC-03, W-06, W-09).
  Config loopholes closed: sponsorship can never be configured to block (D2),
  the hard-block list is closed at four with `employer_excluded` added and wired
  to §7.5 gate 2 (SPEC-04); `approval_posture` cannot permit `agent_acts` for
  submit/send/reach_out (SPEC-06, Q7). Confirmation queue is a typed record with
  states and an aging rule (§9.6, W-02); instruction and draft records are typed
  (§9.7); the cap ledger has a schema (§9.8, W-15 history is per-requisition).
  Find-vs-Find dedupe, the official-URL resolution step with defined fetch
  outcomes, and the open-candidate promotion block landed (W-05, W-10, W-12,
  W-13). Degraded mode records its blocks with reasons and covers stale evidence
  (§7.2); reserved human-only events are unmintable at the append path (§7.1).
  §11 exit gates are testable as written, with all 8 replay scenarios named
  (SPEC-09); the §7.8 retry cap is the ruled single integer 3. §14 gains live
  vocab coaching from the masters' reference shelf and root-source reading
  suggestions (addenda, Dec 20, 2026). §11.1's provenance note rephrased
  generically (SPEC-11); the v0.1 entry below is retained as history.
- **v0.1 — Dec 20, 2026:** E1–E18 and rulings Q1–Q10 applied; supersedes v0.1 DRAFT.
  Prep loop folded in (E1–E7); calendar added as an evidence source (E2);
  suppression encoded as algorithm `rate_suppression` v1 (E8/E15); schema gaps
  closed (E9–E11); adaptive intake branching restored (E12); benchmark sequencing
  and the Grok Job 3 quarantine recorded (E13/E14); algorithm registry added (E15);
  canonical vocabulary added (E16); anti-slop drafting gate added (E17);
  gentle-retry + human-handoff failure policy added (E18); all instance figures
  outside EXAMPLE blocks removed and EXAMPLE blocks syntheticized.

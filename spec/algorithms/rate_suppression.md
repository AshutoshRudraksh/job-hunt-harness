<!-- Extracted verbatim from spec/canonical-spec.md §4.0-§4.1 (spec v0.1.4). The spec is the source; this file never drifts from it. -->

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


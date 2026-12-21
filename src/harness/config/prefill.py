"""Prefill layer (spec §6.2): setup answers pre-filled from the user's own
documents, confirmed — never typed from scratch, never silently merged.

Rules encoded here, all from §6.2:
- every pre-filled field carries its ``prefill_source``;
- on conflict between sources, all values stay visible and the user picks
  (contradiction preservation);
- a pre-filled value is a draft: it is effective only after confirmation;
- the never-prefill set (decisions and legal facts, not scrapeable data) is
  always asked directly: work authorization + sponsorship (item 1),
  exclusions (item 8), blocks-vs-flags choices (item 9), pay floor (item 5),
  approval posture (item 11).
"""

from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Any, Mapping, Optional

# §9.1 `prefill` provenance enum.
PREFILL_SOURCES: tuple[str, ...] = (
    "resume",
    "profile",
    "email",
    "user_typed",
    "generated_starter",
)

# Dotted config paths that may never be pre-filled (§6.2). A path under any
# of these roots is likewise barred.
NEVER_PREFILL_FIELDS: frozenset[str] = frozenset(
    {
        "authorization",  # item 1: work authorization + sponsorship
        "exclusions",  # item 8
        "gate.block_flag_choices",  # item 9
        "pay",  # item 5: pay floor and its semantics
        "approval_posture",  # item 11
    }
)


def _is_never_prefill(field: str) -> bool:
    return any(field == root or field.startswith(root + ".") for root in NEVER_PREFILL_FIELDS)


@dataclass(frozen=True)
class PrefillEntry:
    """One field's prefill record — the shape §9.1 stores under ``prefill``."""

    field: str
    value: Any = None
    prefill_source: Optional[str] = None
    confirmed: bool = False
    conflict_values: tuple = ()  # tuple of (source, value) pairs, kept visible until picked

    @property
    def has_conflict(self) -> bool:
        return bool(self.conflict_values)

    @property
    def is_effective(self) -> bool:
        """A pre-filled value acts as a gate only after user confirmation (§6.2)."""
        return self.confirmed and not self.has_conflict and self.value is not None

    def to_config_value(self) -> dict:
        """Serialize to the §9.1 ``prefill`` per-field shape."""
        return {
            "value": self.value,
            "prefill_source": self.prefill_source,
            "confirmed": self.confirmed,
            "conflict_values": [
                {"prefill_source": source, "value": value}
                for source, value in self.conflict_values
            ],
        }


def propose_prefill(field: str, value: Any, source: str) -> PrefillEntry:
    """Propose one pre-filled value from one source. Unconfirmed by construction."""
    if _is_never_prefill(field):
        raise ValueError(f"{field!r} is never pre-filled (§6.2); it is asked directly")
    if source not in PREFILL_SOURCES:
        raise ValueError(f"unknown prefill_source {source!r}; expected one of {PREFILL_SOURCES}")
    return PrefillEntry(field=field, value=value, prefill_source=source)


def propose_from_sources(field: str, values: Mapping[str, Any]) -> PrefillEntry:
    """Propose a prefill from several sources at once.

    Sources that agree collapse to one unconfirmed entry. Sources that
    disagree produce an entry carrying every value in ``conflict_values`` —
    nothing is merged and nothing is picked on the user's behalf.
    """
    if _is_never_prefill(field):
        raise ValueError(f"{field!r} is never pre-filled (§6.2); it is asked directly")
    if not values:
        raise ValueError("propose_from_sources needs at least one source value")
    for source in values:
        if source not in PREFILL_SOURCES:
            raise ValueError(f"unknown prefill_source {source!r}; expected one of {PREFILL_SOURCES}")
    distinct = set(values.values())
    if len(distinct) == 1:
        source = next(iter(values))
        return PrefillEntry(field=field, value=values[source], prefill_source=source)
    return PrefillEntry(
        field=field,
        value=None,
        prefill_source=None,
        conflict_values=tuple(values.items()),
    )


def confirm_prefill(entry: PrefillEntry, *, value: Any = None) -> PrefillEntry:
    """Confirm an entry. A conflicted entry confirms only with the user's pick,
    which must be one of the conflicting values."""
    if entry.has_conflict:
        offered = [v for _, v in entry.conflict_values]
        if value not in offered:
            raise ValueError(
                f"{entry.field!r} has conflicting source values {offered!r}; "
                "confirmation requires the user's pick among them"
            )
        return PrefillEntry(field=entry.field, value=value, confirmed=True)
    if value is not None and value != entry.value:
        return PrefillEntry(field=entry.field, value=value, confirmed=True)
    return PrefillEntry(
        field=entry.field,
        value=entry.value,
        prefill_source=entry.prefill_source,
        confirmed=True,
    )


def _set_dotted(config: dict, field: str, value: Any) -> None:
    parts = field.split(".")
    node = config
    for part in parts[:-1]:
        node = node.setdefault(part, {})
    node[parts[-1]] = value


def apply_prefill(config: dict, entry: PrefillEntry) -> dict:
    """Record ``entry``'s provenance under the config's ``prefill`` object and
    return the new config (the input is not mutated).

    The field's own value is set only from a confirmed, conflict-free entry —
    an unconfirmed prefill gates nothing (§6.2).
    """
    if _is_never_prefill(entry.field):
        raise ValueError(f"{entry.field!r} is never pre-filled (§6.2); it is asked directly")
    new_config = copy.deepcopy(config)
    new_config.setdefault("prefill", {})[entry.field] = entry.to_config_value()
    if entry.is_effective:
        _set_dotted(new_config, entry.field, entry.value)
    return new_config

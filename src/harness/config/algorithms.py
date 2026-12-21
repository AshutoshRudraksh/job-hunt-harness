"""Algorithm registry (spec §4.0) — implementation for `rate_suppression` v1 (§4.1).

An instance runs exactly the versions pinned in its config (§9.1
``algorithms``). The decision function is the load-bearing surface: it is the
check that decides whether a rate renders as a percentage (§8). Per the §4.0
citation rule, every decision names the concrete output it changed.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Algorithm:
    name: str
    version: int
    default_parameters: dict
    fixed: dict  # constants fixed by ruling (D1), mirrored as §9.1 `metrics` consts


RATE_SUPPRESSION_V1 = Algorithm(
    name="rate_suppression",
    version=1,
    default_parameters={"min_support_n": 30, "completeness_floor": 0.90},
    fixed={
        "screen_definition": "first_live_human_stage",
        "screen_excludes": ["oa_only", "booked_not_held", "ai_led_interview", "one_way_video"],
        "rate_requires": ["cohort", "definition", "outcome_column", "snapshot_date"],
        "small_n_method": "clopper_pearson_95",
    },
)

REGISTRY: dict[tuple[str, int], Algorithm] = {
    (RATE_SUPPRESSION_V1.name, RATE_SUPPRESSION_V1.version): RATE_SUPPRESSION_V1,
}


def get_algorithm(name: str, version: int) -> Algorithm:
    """Return the registered algorithm ``name`` at ``version`` (KeyError if absent)."""
    try:
        return REGISTRY[(name, version)]
    except KeyError:
        raise KeyError(f"no registered algorithm {name!r} version {version!r}") from None


@dataclass(frozen=True)
class RateDecision:
    show_percentage: bool
    suppressed: bool
    reasons: tuple[str, ...]
    citation: str


def rate_suppression_decision(
    n: int,
    completeness: float,
    *,
    min_support_n: int,
    completeness_floor: float,
) -> RateDecision:
    """Decide whether a slice's rate may render as a percentage (§4.1).

    Below either threshold the raw counts still render; only the percentage
    is suppressed, and the suppression is shown (§8).
    """
    reasons = []
    if n < min_support_n:
        reasons.append(f"n={n} below min_support_n={min_support_n}")
    if completeness < completeness_floor:
        reasons.append(f"completeness={completeness} below completeness_floor={completeness_floor}")
    suppressed = bool(reasons)
    if suppressed:
        citation = (
            "rate_suppression v1 suppressed the percentage for this slice ("
            + "; ".join(reasons)
            + "); raw counts shown"
        )
    else:
        citation = "rate_suppression v1 allowed the percentage for this slice; rate renders with Clopper-Pearson 95% bounds"
    return RateDecision(
        show_percentage=not suppressed,
        suppressed=suppressed,
        reasons=tuple(reasons),
        citation=citation,
    )


def resolve_rate_suppression(config: dict) -> tuple[Algorithm, dict]:
    """Resolve the config-pinned `rate_suppression` version and its effective
    parameters. Raises KeyError if the config pins an unregistered version."""
    pin = config["algorithms"]["rate_suppression"]
    algorithm = get_algorithm("rate_suppression", pin["version"])
    params = {
        "min_support_n": pin["min_support_n"],
        "completeness_floor": pin["completeness_floor"],
    }
    return algorithm, params

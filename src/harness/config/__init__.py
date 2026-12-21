"""Config layer (spec §4, §6): load + validate against §9.1, the §4.0
algorithm registry, and the §6.2 prefill layer."""

from .algorithms import (
    RATE_SUPPRESSION_V1,
    Algorithm,
    RateDecision,
    get_algorithm,
    rate_suppression_decision,
    resolve_rate_suppression,
)
from .loader import ConfigError, load_config, validate_config
from .prefill import (
    NEVER_PREFILL_FIELDS,
    PREFILL_SOURCES,
    PrefillEntry,
    apply_prefill,
    confirm_prefill,
    propose_from_sources,
    propose_prefill,
)

__all__ = [
    "Algorithm",
    "ConfigError",
    "NEVER_PREFILL_FIELDS",
    "PREFILL_SOURCES",
    "PrefillEntry",
    "RATE_SUPPRESSION_V1",
    "RateDecision",
    "apply_prefill",
    "confirm_prefill",
    "get_algorithm",
    "load_config",
    "propose_from_sources",
    "propose_prefill",
    "rate_suppression_decision",
    "resolve_rate_suppression",
    "validate_config",
]

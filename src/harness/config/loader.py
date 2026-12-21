"""Config load + validate (spec §9.1, PLAN v0.3.1 slice S0).

An invalid config cannot start a run: ``load_config`` raises ``ConfigError``
listing every schema violation. The ruling constants (D1–D4) are enforced by
the schema itself — the closed four-entry ``hard_blocks`` list, every
``block_flag_choices`` key pinned to ``flag``, ``operations.retry_cap`` as
``const: 3``, ``agent_acts`` permitted for ``draft`` only — so this module
adds no second copy of any rule.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import Union

from ..schemas import iter_errors

Source = Union[str, Path, dict]


class ConfigError(ValueError):
    """Raised when a config does not validate against the §9.1 schema."""

    def __init__(self, errors: list[str]):
        self.errors = errors
        super().__init__("invalid harness config:\n" + "\n".join(f"- {e}" for e in errors))


def _format(error) -> str:
    path = ".".join(str(p) for p in error.absolute_path) or "<root>"
    return f"{path}: {error.message}"


def validate_config(config: dict) -> list[str]:
    """Return the §9.1 violations in ``config`` (empty list = valid)."""
    return [_format(e) for e in iter_errors("harness-config", config)]


def load_config(source: Source) -> dict:
    """Load a config from a JSON file path or an already-parsed dict and
    validate it against §9.1. Returns the config unchanged on success;
    raises ``ConfigError`` on any violation."""
    if isinstance(source, dict):
        config = source
    else:
        config = json.loads(Path(source).read_text("utf-8"))
    errors = validate_config(config)
    if errors:
        raise ConfigError(errors)
    return config

"""The nine §9 JSON Schema contracts (spec v0.1.4), packaged inside the
package so importlib.resources finds them in an installed wheel, not only in
a source checkout.

Schemas are extracted verbatim from spec §9.1–§9.8; §9.7 defines two
contracts (instruction, draft), so nine files cover eight subsections.
"""

from __future__ import annotations

import json
from importlib import resources

from jsonschema import Draft202012Validator, FormatChecker

SCHEMA_NAMES: tuple[str, ...] = (
    "harness-config",
    "find-candidate",
    "application",
    "event",
    "checklist",
    "confirmation-queue-entry",
    "instruction",
    "draft",
    "cap-ledger-entry",
)


def load_schema(name: str) -> dict:
    """Return the parsed §9 schema registered under ``name`` (its ``$id``)."""
    if name not in SCHEMA_NAMES:
        raise KeyError(f"unknown schema {name!r}; known: {', '.join(SCHEMA_NAMES)}")
    text = resources.files(__package__).joinpath(f"{name}.schema.json").read_text("utf-8")
    return json.loads(text)


def validator_for(name: str) -> Draft202012Validator:
    """A Draft 2020-12 validator with format checking for schema ``name``."""
    return Draft202012Validator(load_schema(name), format_checker=FormatChecker())


def iter_errors(name: str, instance: object) -> list:
    """All validation errors for ``instance`` against schema ``name``,
    sorted by instance path (empty list = valid)."""
    return sorted(
        validator_for(name).iter_errors(instance),
        key=lambda e: [str(p) for p in e.absolute_path],
    )

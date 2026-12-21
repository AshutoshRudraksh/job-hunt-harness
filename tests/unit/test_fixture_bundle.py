"""Fixture-bundle verification (S0 gating item, per the fix-pass report):
the JSON bundle regenerated from Fixtures-refreshed-v0.1.4.md validates
against the packaged v0.1.4 schemas — positives pass, and negatives reject
for their original reasons (an error whose schema path / validator names
the rule the record was built to break)."""

import json
import pathlib

import pytest

from harness.schemas import iter_errors

_BUNDLE = json.loads(
    (pathlib.Path(__file__).resolve().parents[1] / "fixtures" / "replay" / "rc-v0.1.4-fixtures.json").read_text("utf-8")
)


def _error_text(error) -> str:
    parts = [str(p) for p in error.absolute_path]
    parts += [str(p) for p in error.absolute_schema_path]
    parts.append(error.validator or "")
    parts.append(error.message or "")
    return " ".join(parts)


def test_bundle_shape(bundle):
    assert bundle["spec_version"] == "0.1.4"
    assert len(bundle["records"]) == 114
    assert sum(1 for r in bundle["records"] if r["expected"] == "pass") == 101
    assert sum(1 for r in bundle["records"] if r["expected"] == "fail") == 13
    # Corpus labels may repeat (RC-10 shows QUEUE-SYN-1001 at three lifecycle
    # states); bundle entry_ids are keyed by case+id+occurrence and are unique.
    entry_ids = [r["entry_id"] for r in bundle["records"]]
    assert len(set(entry_ids)) == len(entry_ids)


@pytest.mark.parametrize(
    "entry", [pytest.param(e, id=e["entry_id"]) for e in _BUNDLE["records"]]
)
def test_record_matches_expectation(entry):
    errors = iter_errors(entry["schema"], entry["record"])
    if entry["expected"] == "pass":
        assert errors == [], f"{entry['id']}: expected PASS, got {[e.message for e in errors]}"
    else:
        assert errors != [], f"{entry['id']}: expected FAIL, but the record validated"
        texts = [_error_text(e) for e in errors]
        for keyword in entry["failure_keywords"]:
            assert any(keyword in t for t in texts), (
                f"{entry['id']}: no rejection error names {keyword!r}; "
                f"errors were: {texts}"
            )

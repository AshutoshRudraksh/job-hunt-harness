"""The nine §9 contracts load from inside the package and are themselves
valid Draft 2020-12 schemas (PLAN v0.3.1 S0)."""

import copy

import pytest
from jsonschema import Draft202012Validator

from harness.schemas import SCHEMA_NAMES, iter_errors, load_schema


def test_all_nine_schemas_present_and_well_formed():
    assert len(SCHEMA_NAMES) == 9
    for name in SCHEMA_NAMES:
        schema = load_schema(name)
        assert schema["$id"] == name
        Draft202012Validator.check_schema(schema)


def test_unknown_schema_name_rejected():
    with pytest.raises(KeyError):
        load_schema("no-such-schema")


def test_fit_score_is_deleted_from_the_contracts():
    """D4 as amended (Dec 20, 2026): there is no numeric fit score anywhere."""
    checklist = load_schema("checklist")
    assert "fit_score" not in checklist["properties"]
    fit = load_schema("harness-config")["properties"]["fit"]
    assert fit["required"] == ["numeric_verdict_labels"]
    assert "numeric_score_sufficient_alone" not in fit["properties"]
    assert fit["properties"]["numeric_verdict_labels"] == {"const": "prohibited"}


def test_retry_cap_is_a_single_three():
    operations = load_schema("harness-config")["properties"]["operations"]
    assert operations["properties"]["retry_cap"] == {
        "const": 3,
        "description": operations["properties"]["retry_cap"]["description"],
    }
    assert operations["properties"]["retry_cap"]["const"] == 3


def test_hard_blocks_list_is_closed_at_four():
    hard_blocks = load_schema("harness-config")["properties"]["gate"]["properties"]["hard_blocks"]
    assert hard_blocks["minItems"] == hard_blocks["maxItems"] == 4
    assert hard_blocks["items"]["enum"] == [
        "eligibility_untruthful",
        "cap_or_cooldown_active",
        "duplicate_confirmed",
        "employer_excluded",
    ]


def test_minimal_event_validates_and_subject_rule_both_directions():
    base = {
        "event_id": "EVT-T-1",
        "type": "note",
        "at": "2026-12-20T09:00:00-08:00",
        "actor": "tracker_writer",
        "evidence_source": "tracker",
    }
    one_subject = {**base, "process_id": "PRC-T-1", "find_id": None, "queue_id": None, "run_id": None}
    assert iter_errors("event", one_subject) == []
    zero_subjects = {**base, "process_id": None}
    assert iter_errors("event", zero_subjects) != []
    two_subjects = {**base, "process_id": "PRC-T-1", "find_id": "FIND-T-1"}
    assert iter_errors("event", two_subjects) != []
    empty_subject = {**base, "process_id": ""}
    assert iter_errors("event", empty_subject) != []

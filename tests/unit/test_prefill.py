"""Prefill layer (§6.2): confirm-don't-type, conflicts preserved, and the
never-prefill set always asked directly."""

import copy

import pytest

from harness.config import (
    apply_prefill,
    confirm_prefill,
    propose_from_sources,
    propose_prefill,
    validate_config,
)


def test_proposal_is_unconfirmed_and_ineffective():
    entry = propose_prefill("experience.total_months", 49, "resume")
    assert not entry.confirmed and not entry.is_effective
    confirmed = confirm_prefill(entry)
    assert confirmed.is_effective and confirmed.value == 49


def test_unknown_source_rejected():
    with pytest.raises(ValueError):
        propose_prefill("experience.total_months", 49, "linkedin_scrape")


@pytest.mark.parametrize(
    "field",
    [
        "authorization",  # item 1
        "authorization.authorized_now",
        "exclusions",  # item 8
        "gate.block_flag_choices",  # item 9
        "gate.block_flag_choices.sponsorship_text",
        "pay",  # item 5
        "pay.floor",
        "approval_posture",  # item 11
        "approval_posture.send",
    ],
)
def test_never_prefill_fields_rejected(field):
    with pytest.raises(ValueError):
        propose_prefill(field, None, "resume")
    with pytest.raises(ValueError):
        propose_from_sources(field, {"resume": None})


def test_agreeing_sources_collapse():
    entry = propose_from_sources(
        "experience.total_months", {"resume": 49, "profile": 49}
    )
    assert not entry.has_conflict and entry.value == 49


def test_conflicting_sources_are_both_kept_visible():
    entry = propose_from_sources(
        "experience.total_months", {"resume": 49, "profile": 36}
    )
    assert entry.has_conflict and entry.value is None
    assert set(entry.conflict_values) == {("resume", 49), ("profile", 36)}
    assert not entry.is_effective


def test_conflict_confirms_only_with_the_users_pick():
    entry = propose_from_sources(
        "experience.total_months", {"resume": 49, "profile": 36}
    )
    with pytest.raises(ValueError):
        confirm_prefill(entry)
    with pytest.raises(ValueError):
        confirm_prefill(entry, value=40)  # not one of the offered values
    picked = confirm_prefill(entry, value=49)
    assert picked.is_effective and picked.value == 49 and not picked.has_conflict


def test_generated_starter_is_a_legal_source_for_the_taxonomy():
    # §6.2: the starter taxonomy (item 3) is generated, then confirmed.
    entry = propose_prefill("target_roles.taxonomy", {"version": "1", "families": ["swe"]},
                            "generated_starter")
    assert confirm_prefill(entry).is_effective


def test_apply_records_provenance_and_sets_value_only_when_confirmed(shared_config):
    config = copy.deepcopy(shared_config)
    unconfirmed = propose_prefill("experience.total_months", 60, "resume")
    out = apply_prefill(config, unconfirmed)
    assert out["prefill"]["experience.total_months"]["confirmed"] is False
    assert out["experience"]["total_months"] == shared_config["experience"]["total_months"]
    assert validate_config(out) == []

    confirmed = confirm_prefill(unconfirmed)
    out = apply_prefill(config, confirmed)
    assert out["experience"]["total_months"] == 60
    assert out["prefill"]["experience.total_months"]["value"] == 60
    assert validate_config(out) == []
    # input untouched
    assert "prefill" not in config

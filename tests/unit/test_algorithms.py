"""rate_suppression v1 (§4.1): the registry pin and the three worked
examples from the spec, verbatim."""

import pytest

from harness.config import (
    RATE_SUPPRESSION_V1,
    get_algorithm,
    rate_suppression_decision,
    resolve_rate_suppression,
)

PARAMS = {"min_support_n": 30, "completeness_floor": 0.90}


def test_registry_pins_v1_with_d1_defaults():
    algorithm = get_algorithm("rate_suppression", 1)
    assert algorithm is RATE_SUPPRESSION_V1
    assert algorithm.default_parameters == {"min_support_n": 30, "completeness_floor": 0.90}
    assert algorithm.fixed["screen_definition"] == "first_live_human_stage"
    assert algorithm.fixed["small_n_method"] == "clopper_pearson_95"


def test_unregistered_version_rejected():
    with pytest.raises(KeyError):
        get_algorithm("rate_suppression", 2)


def test_worked_example_completeness_fails():
    # 50 applications, completeness 0.80: n passes, completeness fails.
    decision = rate_suppression_decision(50, 0.80, **PARAMS)
    assert decision.suppressed and not decision.show_percentage
    assert any("completeness" in r for r in decision.reasons)


def test_worked_example_support_fails():
    # 12 applications, completeness 1.00: completeness passes, n fails.
    decision = rate_suppression_decision(12, 1.00, **PARAMS)
    assert decision.suppressed and not decision.show_percentage
    assert any("min_support_n" in r for r in decision.reasons)


def test_worked_example_both_pass():
    # 50 applications, completeness 0.96: the rate renders.
    decision = rate_suppression_decision(50, 0.96, **PARAMS)
    assert not decision.suppressed and decision.show_percentage
    assert decision.reasons == ()


def test_citation_names_the_changed_output():
    # §4.0 citation rule: a citation without a changed output is non-conformance.
    decision = rate_suppression_decision(12, 1.00, **PARAMS)
    assert "rate_suppression v1" in decision.citation
    assert "suppressed the percentage" in decision.citation


def test_resolve_from_shared_config(shared_config):
    algorithm, params = resolve_rate_suppression(shared_config)
    assert algorithm.version == 1
    assert params == {"min_support_n": 30, "completeness_floor": 0.90}

"""S0 gating cases (PLAN v0.3.1 §3): the v0.1.4-refreshed shared replay
config passes; configs with 3 hard_blocks, sponsorship_text "block", or
agent_acts on send fail (RC-15 config side, RC-19)."""

import copy
import json

import pytest

from harness.config import ConfigError, load_config, validate_config


def test_shared_config_passes(shared_config):
    assert validate_config(shared_config) == []
    assert load_config(copy.deepcopy(shared_config)) == shared_config


def test_load_from_file(tmp_path, shared_config):
    path = tmp_path / "config.json"
    path.write_text(json.dumps(shared_config), "utf-8")
    assert load_config(path) == shared_config


def test_three_hard_blocks_fail(shared_config):
    config = copy.deepcopy(shared_config)
    config["gate"]["hard_blocks"] = config["gate"]["hard_blocks"][:3]
    errors = validate_config(config)
    assert errors and any("hard_blocks" in e for e in errors)
    with pytest.raises(ConfigError):
        load_config(config)


def test_five_hard_blocks_fail(shared_config):
    config = copy.deepcopy(shared_config)
    config["gate"]["hard_blocks"] = config["gate"]["hard_blocks"] + ["cap_blocked"]
    assert validate_config(config) != []


def test_sponsorship_text_block_fails(shared_config):
    config = copy.deepcopy(shared_config)
    config["gate"]["block_flag_choices"]["sponsorship_text"] = "block"
    errors = validate_config(config)
    assert any("sponsorship_text" in e for e in errors)


@pytest.mark.parametrize(
    "key", ["location_mismatch", "pay_below_floor", "secondary_mismatch",
            "specialist_must_have_unevidenced", "pay_band_unstated"]
)
def test_any_block_flag_choice_set_to_block_fails(shared_config, key):
    config = copy.deepcopy(shared_config)
    config["gate"]["block_flag_choices"][key] = "block"
    assert validate_config(config) != []


def test_agent_acts_on_send_fails(shared_config):
    config = copy.deepcopy(shared_config)
    config["approval_posture"]["send"] = "agent_acts"
    assert validate_config(config) != []


def test_agent_acts_on_draft_is_the_only_agent_acts(shared_config):
    config = copy.deepcopy(shared_config)
    config["approval_posture"]["draft"] = "agent_acts"
    assert validate_config(config) == []
    for action in ("submit", "reach_out"):
        bad = copy.deepcopy(shared_config)
        bad["approval_posture"][action] = "agent_acts"
        assert validate_config(bad) != []


def test_retry_cap_cannot_be_reconfigured(shared_config):
    config = copy.deepcopy(shared_config)
    config["operations"]["retry_cap"] = 2
    assert validate_config(config) != []


def test_missing_operations_fails(shared_config):
    config = copy.deepcopy(shared_config)
    del config["operations"]
    assert validate_config(config) != []


def test_unlisted_top_level_key_fails(shared_config):
    config = copy.deepcopy(shared_config)
    config["fit_score"] = 87
    assert validate_config(config) != []


def test_config_error_carries_every_violation(shared_config):
    config = copy.deepcopy(shared_config)
    config["gate"]["hard_blocks"] = []
    config["operations"]["retry_cap"] = 5
    with pytest.raises(ConfigError) as excinfo:
        load_config(config)
    assert len(excinfo.value.errors) >= 2

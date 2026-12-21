import json
import pathlib
import sys

import pytest

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

BUNDLE_PATH = REPO_ROOT / "tests" / "fixtures" / "replay" / "rc-v0.1.4-fixtures.json"


@pytest.fixture(scope="session")
def bundle() -> dict:
    return json.loads(BUNDLE_PATH.read_text("utf-8"))


@pytest.fixture(scope="session")
def shared_config(bundle) -> dict:
    for entry in bundle["records"]:
        if entry["id"] == "shared_config_v013":
            return entry["record"]
    raise AssertionError("bundle is missing shared_config_v013")

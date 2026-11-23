"""Where a bake-off run's results go, and what its meta.json records: the results folder sits in
the server folder, each run gets a folder of its own named by its start and label, and meta.json
holds the arms with their models and roles and the prices of exactly the models the run plays."""

import json
from datetime import datetime
from pathlib import Path

import pytest

from narrative_rogue.engine.cost import COST_PER_MILLION
from narrative_rogue.evals.arms import ARMS
from narrative_rogue.evals.cost import CostLine, CostProjection
from narrative_rogue.evals.fake_model import FAKE_MODEL_NAME
from narrative_rogue.evals.results import default_results_dir, make_run_dir, write_meta

SERVER = Path(__file__).resolve().parents[1]
STARTED = datetime(2026, 11, 23, 9, 5)


def test_results_go_to_eval_results_in_the_server_folder() -> None:
    assert default_results_dir() == SERVER / "eval-results"


def test_each_run_gets_its_own_folder_named_by_its_start_and_label(tmp_path: Path) -> None:
    first = make_run_dir(tmp_path, "smoke", STARTED)
    second = make_run_dir(tmp_path, "smoke", STARTED)
    assert first.name == "2026-11-23_0905_smoke"
    assert first.is_dir() and second.is_dir()
    assert first != second
    assert second.name.startswith(first.name)


@pytest.mark.parametrize("label", ["", "../up", "a b", "dry/run"])
def test_a_label_that_is_no_plain_name_is_refused(tmp_path: Path, label: str) -> None:
    with pytest.raises(ValueError):
        make_run_dir(tmp_path, label, STARTED)


def test_meta_records_the_arms_and_the_prices_of_exactly_the_models_in_play(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delitem(COST_PER_MILLION, FAKE_MODEL_NAME, raising=False)
    arms = [ARMS["luna-low"], ARMS["sol-medium"]]
    line = CostLine("luna-low", "gpt-6-luna", True, 3, 100.0, 50.0, "assumed", 0.01, 0.03)
    projection = CostProjection(arms=(line,), grader=None, total_usd=0.03)

    path = write_meta(
        tmp_path,
        dry_run=True,
        arms=arms,
        grader_model="gpt-6-sol",
        prompt_version="abc123",
        content_hash="c0ffee",
        cases_hash="ca5e5",
        arguments={"repeats": 5, "cases": ["anchor"]},
        full_run_calls_per_arm=40,
        projection=projection,
    )

    meta = json.loads(path.read_text(encoding="utf-8"))
    assert [(arm["name"], arm["model"], arm["role"]) for arm in meta["arms"]] == [
        (arm.name, arm.model, arm.role) for arm in arms
    ]
    prices = meta["prices_usd_per_million"]
    assert set(prices) == {"gpt-6-luna", "gpt-6-sol", FAKE_MODEL_NAME}
    assert prices["gpt-6-luna"] == COST_PER_MILLION["gpt-6-luna"]
    assert prices[FAKE_MODEL_NAME] is None
    assert meta["projection"]["total_usd"] == 0.03
    assert meta["projection"]["arms"][0]["name"] == "luna-low"
    assert (meta["prompt_version"], meta["content_hash"], meta["cases_hash"]) == (
        "abc123", "c0ffee", "ca5e5",
    )
    assert meta["arguments"] == {"repeats": 5, "cases": ["anchor"]}


def test_a_paid_runs_meta_prices_no_fake(tmp_path: Path) -> None:
    projection = CostProjection(arms=(), grader=None, total_usd=0.0)
    path = write_meta(
        tmp_path, dry_run=False, arms=[ARMS["luna-high"]], grader_model=None,
        prompt_version="v", content_hash="h", cases_hash="c", arguments={},
        full_run_calls_per_arm=40, projection=projection,
    )
    meta = json.loads(path.read_text(encoding="utf-8"))
    assert set(meta["prices_usd_per_million"]) == {"gpt-6-luna"}

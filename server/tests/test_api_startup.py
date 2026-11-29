"""The composition root: an app built from its settings wires the run store to RUNS_DIR, the
tellings to the stand-in ARBITER names and the spend cap to RUN_SPEND_CAP_USD; a live arbiter
without its key refuses to start, naming the stand-ins (ADR-0025)."""

from functools import partial
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from narrative_rogue.api import app as app_module
from narrative_rogue.api.app import check_arbiter_can_tell, create_app
from narrative_rogue.api.stand_ins import ModelFor, rehearsal
from narrative_rogue.settings import ArbiterMode, load_settings


def test_a_live_arbiter_without_a_key_refuses_to_start_and_names_the_stand_ins():
    with pytest.raises(RuntimeError, match="OPENAI_API_KEY") as refused:
        check_arbiter_can_tell(load_settings({}))
    assert "ARBITER=haiku" in str(refused.value)
    assert "ARBITER=rehearsal" in str(refused.value)


@pytest.mark.parametrize(
    "env",
    [
        {"OPENAI_API_KEY": "sk-test"},
        {"ARBITER": "rehearsal"},
        {"ARBITER": "haiku"},
    ],
    ids=["live-with-key", "rehearsal", "haiku"],
)
def test_an_arbiter_that_can_tell_starts(env):
    check_arbiter_can_tell(load_settings(env))


def test_an_app_built_from_its_settings_keeps_runs_tells_and_caps_as_they_say(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
):
    asked: list[ArbiterMode] = []

    def rehearsal_without_pauses(mode: ArbiterMode) -> ModelFor | None:
        asked.append(mode)
        return partial(rehearsal, pause_s=0)

    monkeypatch.setattr(app_module, "stand_in_for", rehearsal_without_pauses)
    runs = tmp_path / "runs"
    settings = load_settings(
        {"ARBITER": "rehearsal", "RUNS_DIR": str(runs), "RUN_SPEND_CAP_USD": "0.05"}
    )
    app = create_app(settings)
    with TestClient(app) as client:
        assert asked == ["rehearsal"]
        assert app.state.spend_cap == settings.run_spend_cap_usd
        started = client.post("/api/runs", json={"randomize": True})
        assert started.status_code == 201, started.text
        run = started.json()
        assert (runs / f"{run['id']}.json").is_file()
        walker = run["crew"][0]
        forward = [
            {"member": walker["member"], "stance": "lead", "carries_item": bool(walker["item"])}
        ]
        set_out = client.post(f"/api/runs/{run['id']}/set-out", json={"forward": forward})
        assert set_out.status_code == 202, set_out.text
        telling = client.get(f"/api/runs/{run['id']}/telling")
        assert "event: told" in telling.text
        assert client.get(f"/api/runs/{run['id']}").json()["position"] == 1


def test_an_app_on_a_live_arbiter_without_a_key_refuses_to_start(tmp_path: Path):
    app = create_app(load_settings({"RUNS_DIR": str(tmp_path / "runs")}))
    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"), TestClient(app):
        pass

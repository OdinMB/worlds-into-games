from pathlib import Path

import pytest

from narrative_rogue.settings import DEFAULT_RUN_SPEND_CAP_USD, DEFAULT_RUNS_DIR, load_settings


def test_defaults():
    settings = load_settings({})
    assert settings.environment == "development"
    assert settings.log_level == "DEBUG"
    assert settings.openai_api_key == ""
    assert settings.arbiter == "live"


@pytest.mark.parametrize("environment", ["development", "production"])
def test_every_environment_runs_the_live_arbiter_by_default(environment):
    assert load_settings({"ENVIRONMENT": environment}).arbiter == "live"


@pytest.mark.parametrize("mode", ["live", "rehearsal", "haiku"])
def test_development_takes_any_arbiter_mode(mode):
    assert load_settings({"ARBITER": mode}).arbiter == mode


@pytest.mark.parametrize("mode", ["rehearsal", "haiku"])
def test_production_refuses_the_stand_ins(mode):
    with pytest.raises(ValueError, match="development only"):
        load_settings({"ENVIRONMENT": "production", "ARBITER": mode})


def test_an_unknown_arbiter_mode_is_refused():
    with pytest.raises(ValueError, match="ARBITER must be one of"):
        load_settings({"ARBITER": "gpt"})


def test_log_level_is_read_and_upper_cased():
    assert load_settings({"LOG_LEVEL": "info"}).log_level == "INFO"


def test_the_run_spend_cap_has_a_default_and_is_read():
    assert load_settings({}).run_spend_cap_usd == DEFAULT_RUN_SPEND_CAP_USD
    assert load_settings({"RUN_SPEND_CAP_USD": "0.25"}).run_spend_cap_usd == 0.25


@pytest.mark.parametrize("value", ["0", "-0.1", "ten cents", "nan", "inf"])
def test_a_run_spend_cap_that_is_not_a_positive_number_is_refused(value):
    with pytest.raises(ValueError, match="RUN_SPEND_CAP_USD"):
        load_settings({"RUN_SPEND_CAP_USD": value})


def test_runs_are_kept_in_server_runs_unless_runs_dir_names_another_folder(tmp_path: Path):
    assert load_settings({}).runs_dir == DEFAULT_RUNS_DIR
    assert DEFAULT_RUNS_DIR.parts[-2:] == ("server", "runs")
    assert load_settings({"RUNS_DIR": ""}).runs_dir == DEFAULT_RUNS_DIR
    assert load_settings({"RUNS_DIR": str(tmp_path / "kept")}).runs_dir == tmp_path / "kept"


def test_the_api_key_is_read_and_kept_out_of_repr():
    settings = load_settings({"OPENAI_API_KEY": "sk-test"})
    assert settings.openai_api_key == "sk-test"
    assert "sk-" not in repr(settings)

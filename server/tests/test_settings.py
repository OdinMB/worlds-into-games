from pathlib import Path

import pytest

from worlds_into_games.settings import (
    DEFAULT_RUN_SPEND_CAP_USD,
    DEFAULT_RUNS_DIR,
    DEFAULT_WORLDS_DIR,
    load_settings,
)

# Production as far as the database goes: an address of no real server, without a credential.
PRODUCTION = {"ENVIRONMENT": "production", "DATABASE_URL": "postgresql://db.invalid/runs"}


def test_defaults():
    settings = load_settings({})
    assert settings.environment == "development"
    assert settings.log_level == "DEBUG"
    assert settings.openai_api_key == ""
    assert settings.arbiter == "live"


@pytest.mark.parametrize("environment", ["development", "production"])
def test_every_environment_runs_the_live_arbiter_by_default(environment):
    assert load_settings({**PRODUCTION, "ENVIRONMENT": environment}).arbiter == "live"


@pytest.mark.parametrize("value", ["Production", "prod", "staging"])
def test_an_environment_that_is_neither_of_the_two_is_refused(value):
    with pytest.raises(ValueError, match="ENVIRONMENT must be one of"):
        load_settings({**PRODUCTION, "ENVIRONMENT": value})


def test_the_environment_loses_its_outer_space_and_is_development_when_empty():
    assert load_settings({**PRODUCTION, "ENVIRONMENT": " production\n"}).environment == "production"
    assert load_settings({"ENVIRONMENT": ""}).environment == "development"


@pytest.mark.parametrize("mode", ["live", "rehearsal", "haiku"])
def test_development_takes_any_arbiter_mode(mode):
    assert load_settings({"ARBITER": mode}).arbiter == mode


@pytest.mark.parametrize("mode", ["rehearsal", "haiku"])
def test_production_refuses_the_stand_ins(mode):
    with pytest.raises(ValueError, match="development only"):
        load_settings({**PRODUCTION, "ARBITER": mode})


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


@pytest.mark.parametrize("unset", [{}, {"DATABASE_URL": ""}], ids=["missing", "empty"])
def test_production_refuses_to_start_without_a_database(unset):
    with pytest.raises(ValueError, match="DATABASE_URL"):
        load_settings({"ENVIRONMENT": "production", **unset})
    assert not load_settings(unset).database_url


def test_the_database_address_is_read_and_kept_out_of_repr():
    settings = load_settings(PRODUCTION)
    assert settings.database_url == PRODUCTION["DATABASE_URL"]
    assert "db.invalid" not in repr(settings)


def test_the_schema_and_the_pool_size_are_read():
    settings = load_settings({"DB_SCHEMA": "caravan_2", "DB_POOL_SIZE": "7"})
    assert (settings.db_schema, settings.db_pool_size) == ("caravan_2", 7)


@pytest.mark.parametrize(
    "value", ["Narrative", "2nd", "salt-caravan", "salt caravan", "runs;drop", "salt\n", "_salt"]
)
def test_a_schema_name_that_is_not_plain_lower_case_is_refused(value):
    with pytest.raises(ValueError, match="DB_SCHEMA"):
        load_settings({"DB_SCHEMA": value})


@pytest.mark.parametrize("value", ["0", "-1", "2.5", "three", "3\n"])
def test_a_pool_size_that_is_not_a_positive_whole_number_is_refused(value):
    with pytest.raises(ValueError, match="DB_POOL_SIZE"):
        load_settings({"DB_POOL_SIZE": value})


def test_one_world_is_named_only_where_setting_names_it():
    assert load_settings({}).setting is None
    assert load_settings({"SETTING": ""}).setting is None
    assert load_settings({"SETTING": "night_ferry"}).setting == "night_ferry"


def test_worlds_are_found_in_the_repository_unless_worlds_dir_names_another_folder(tmp_path: Path):
    assert load_settings({}).worlds_dir == DEFAULT_WORLDS_DIR
    assert Path(__file__).resolve().parents[2] / "worlds" == DEFAULT_WORLDS_DIR
    assert load_settings({"WORLDS_DIR": ""}).worlds_dir == DEFAULT_WORLDS_DIR
    assert load_settings({"WORLDS_DIR": str(tmp_path)}).worlds_dir == tmp_path


@pytest.mark.parametrize(
    "value", ["Night_Ferry", "night-ferry", "../elsewhere", "C:/ferry", "2nd", "ferry\n"]
)
def test_a_setting_that_is_not_a_plain_lower_case_name_is_refused(value):
    with pytest.raises(ValueError, match="SETTING must be"):
        load_settings({"SETTING": value})


def test_the_alerts_topic_and_token_are_read_without_outer_space_and_kept_out_of_repr():
    settings = load_settings({"NTFY_TOPIC": " a-topic\n", "NTFY_TOKEN": "a-pass\r\n"})
    assert (settings.ntfy_topic, settings.ntfy_token) == ("a-topic", "a-pass")
    assert "a-topic" not in repr(settings)
    assert "a-pass" not in repr(settings)


def test_alerts_go_to_ntfy_sh_unless_ntfy_url_names_another_server():
    assert load_settings({}).ntfy_url == "https://ntfy.sh"
    assert load_settings({"NTFY_URL": ""}).ntfy_url == "https://ntfy.sh"
    assert load_settings({"NTFY_URL": "https://ntfy.invalid"}).ntfy_url == "https://ntfy.invalid"


@pytest.mark.parametrize(
    "value",
    [
        "ntfy.sh",
        "http://ntfy.sh",
        "https://",
        "https://ntfy.sh/a-topic",
        "https://ntfy.sh?a-topic",
        "https://a-user:a-pass@ntfy.sh",
    ],
)
def test_an_alerts_address_that_is_not_a_bare_https_server_is_refused_unquoted(value):
    with pytest.raises(ValueError, match="NTFY_URL") as refused:
        load_settings({"NTFY_URL": value})
    assert "a-topic" not in str(refused.value) and "a-pass" not in str(refused.value)


def test_an_alerts_address_may_end_in_a_slash():
    assert load_settings({"NTFY_URL": "https://ntfy.invalid/"}).ntfy_url == "https://ntfy.invalid"


@pytest.mark.parametrize("value", ["https://ntfy.sh/secret", "secret topic", "secret" * 11])
def test_a_topic_ntfy_would_not_take_is_refused_unquoted(value):
    with pytest.raises(ValueError, match="NTFY_TOPIC") as refused:
        load_settings({"NTFY_TOPIC": value})
    assert "secret" not in str(refused.value)


def test_a_pasted_key_and_database_address_lose_their_outer_space():
    settings = load_settings({"OPENAI_API_KEY": " sk-test\r\n", "DATABASE_URL": " db-address\n"})
    assert (settings.openai_api_key, settings.database_url) == ("sk-test", "db-address")
    assert load_settings({"OPENAI_API_KEY": " \n"}).openai_api_key == ""
    with pytest.raises(ValueError, match="DATABASE_URL"):
        load_settings({"ENVIRONMENT": "production", "DATABASE_URL": " \n"})


def test_the_api_key_is_read_and_kept_out_of_repr():
    settings = load_settings({"OPENAI_API_KEY": "sk-test"})
    assert settings.openai_api_key == "sk-test"
    assert "sk-" not in repr(settings)

from narrative_rogue.settings import load_settings


def test_defaults():
    settings = load_settings({})
    assert settings.environment == "development"
    assert settings.log_level == "DEBUG"
    assert settings.anthropic_api_key == ""
    assert settings.openai_api_key == ""


def test_log_level_is_read_and_upper_cased():
    assert load_settings({"LOG_LEVEL": "info"}).log_level == "INFO"


def test_api_keys_are_read_and_kept_out_of_repr():
    settings = load_settings({"ANTHROPIC_API_KEY": "sk-ant-test", "OPENAI_API_KEY": "sk-test"})
    assert settings.anthropic_api_key == "sk-ant-test"
    assert settings.openai_api_key == "sk-test"
    assert "sk-" not in repr(settings)

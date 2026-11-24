from narrative_rogue.settings import load_settings


def test_defaults():
    settings = load_settings({})
    assert settings.environment == "development"
    assert settings.log_level == "DEBUG"
    assert settings.openai_api_key == ""


def test_log_level_is_read_and_upper_cased():
    assert load_settings({"LOG_LEVEL": "info"}).log_level == "INFO"


def test_the_api_key_is_read_and_kept_out_of_repr():
    settings = load_settings({"OPENAI_API_KEY": "sk-test"})
    assert settings.openai_api_key == "sk-test"
    assert "sk-" not in repr(settings)

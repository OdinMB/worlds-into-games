import pytest
from langchain_anthropic import ChatAnthropic
from langchain_openai import ChatOpenAI

from narrative_rogue.engine.llm import ModelTier, get_chat_model


@pytest.fixture
def api_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")


@pytest.mark.usefixtures("api_keys")
def test_small_tier_is_haiku_with_explicit_effort():
    model = get_chat_model(ModelTier.small)
    assert isinstance(model, ChatAnthropic)
    assert model.model == "claude-haiku-5-5"
    assert model.reasoning_effort is not None


@pytest.mark.usefixtures("api_keys")
def test_small_tier_backup_is_luna_with_explicit_effort():
    model = get_chat_model(ModelTier.small, backup=True)
    assert isinstance(model, ChatOpenAI)
    assert model.model_name == "gpt-6-luna"
    assert model.reasoning is not None
    assert model.reasoning.get("effort")


@pytest.mark.usefixtures("api_keys")
def test_tier_without_backup_is_refused():
    with pytest.raises(ValueError, match="No backup model"):
        get_chat_model(ModelTier.large, backup=True)


def test_missing_key_fails_where_the_model_is_built(monkeypatch: pytest.MonkeyPatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
        get_chat_model(ModelTier.small)

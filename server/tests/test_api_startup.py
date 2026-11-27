"""A live arbiter without its key refuses to start, naming the stand-ins (ADR-0025)."""

import pytest

from narrative_rogue.api.app import check_arbiter_can_tell
from narrative_rogue.settings import load_settings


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

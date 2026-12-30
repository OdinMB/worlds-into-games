"""The development stand-ins for the arbiter's model (ADR-0022): which one each ARBITER mode
builds, and that a rehearsal tells an encounter end to end, streamed and free."""

from tests.arbiter_support import dune_encounter
from worlds_into_games.api.rehearsal import RehearsalArbiter, rehearsal
from worlds_into_games.api.stand_ins import stand_in_for
from worlds_into_games.arbiter import resolve_encounter
from worlds_into_games.engine.claude_cli import ClaudeCliChatModel

DUNE = dune_encounter()


def test_live_has_no_stand_in_so_the_arbiter_is_built_live():
    assert stand_in_for("live") is None


def test_rehearsal_and_haiku_build_their_models():
    rehearse, haiku = stand_in_for("rehearsal"), stand_in_for("haiku")
    assert rehearse is not None and haiku is not None
    assert isinstance(rehearse(DUNE, "1:0:rehearsal:1"), RehearsalArbiter)
    assert isinstance(haiku(DUNE, "1:0:haiku:1"), ClaudeCliChatModel)


async def test_a_rehearsal_tells_an_encounter_streamed_at_no_cost():
    resolution = await resolve_encounter(DUNE, chat_model=rehearsal(DUNE, "seed", pause_s=0))
    assert resolution.corrections == ()
    assert resolution.usage is not None and resolution.usage.output_tokens > 0
    assert resolution.cost_usd == 0.0
    # Streamed: the first token and the first beat are timed, as for a live call.
    assert resolution.timing.first_token_s is not None
    assert resolution.timing.first_beat_s is not None


async def test_a_rehearsal_never_ends_a_turn_grave():
    for seed in range(20):
        model = rehearsal(DUNE, str(seed), pause_s=0)
        resolution = await resolve_encounter(DUNE, chat_model=model)
        assert resolution.members_lost == ()


async def test_the_same_seed_rehearses_the_same_episode():
    first = await resolve_encounter(DUNE, chat_model=rehearsal(DUNE, "same", pause_s=0))
    again = await resolve_encounter(DUNE, chat_model=rehearsal(DUNE, "same", pause_s=0))
    assert first.episode == again.episode

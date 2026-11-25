"""The parts of an episode the player is shown, in the order the book shows them."""

from narrative_rogue.arbiter.consequences import AppliedConsequence
from narrative_rogue.arbiter.episode import Episode
from narrative_rogue.arbiter.live_episode import ShownBeat, StepEnded, StepOpened, parts_of
from tests.arbiter_support import beat, dune_encounter, episode_data, make_episode

DUNE = dune_encounter()


def test_each_turn_opens_shows_its_beats_in_order_and_ends_with_its_consequence():
    data = episode_data()
    data["turns"][1]["beats"] = [beat(line="First."), beat("tariq", "Second.")]
    episode = Episode.model_validate(data)
    entry = DUNE.consequences[0]
    applied = (AppliedConsequence(turn=2, entry=entry, target="idris"),)

    parts = parts_of(episode, applied)

    assert parts == (
        StepOpened(turn=1, title="Turn 1"),
        ShownBeat(turn=1, beat=episode.turns[0].beats[0]),
        StepEnded(turn=1, consequence=None),
        StepOpened(turn=2, title="Turn 2"),
        ShownBeat(turn=2, beat=episode.turns[1].beats[0]),
        ShownBeat(turn=2, beat=episode.turns[1].beats[1]),
        StepEnded(turn=2, consequence=applied[0]),
        StepOpened(turn=3, title="Turn 3"),
        ShownBeat(turn=3, beat=episode.turns[2].beats[0]),
        StepEnded(turn=3, consequence=None),
    )


def test_a_consequence_ends_only_the_step_of_its_own_turn():
    episode = make_episode()
    first, third = DUNE.consequences[0], DUNE.consequences[-1]
    applied = (
        AppliedConsequence(turn=1, entry=first, target="idris"),
        AppliedConsequence(turn=3, entry=third, target=None),
    )
    ended = [part for part in parts_of(episode, applied) if isinstance(part, StepEnded)]
    assert [part.consequence for part in ended] == [applied[0], None, applied[1]]

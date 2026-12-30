"""The parts of an episode the player is shown, in the order the book shows them: of a finished
episode (`parts_of`), and of one streamed as it is written (`LiveEpisode`), which shows exactly
what the finished episode would, or holds the rest back."""

import json
import random
from collections.abc import Callable
from typing import Any

import pytest

from tests.arbiter_support import (
    EpisodeData,
    beat,
    dune_encounter,
    episode_data,
    judged,
    liability,
    make_episode,
)
from worlds_into_games.api.rehearsal import rehearsal
from worlds_into_games.arbiter import live_episode
from worlds_into_games.arbiter.consequences import AppliedConsequence, applied_consequences
from worlds_into_games.arbiter.encounter import Encounter
from worlds_into_games.arbiter.enforce import enforce
from worlds_into_games.arbiter.episode import Episode
from worlds_into_games.arbiter.live_episode import LiveEpisode
from worlds_into_games.arbiter.resolve import resolve_encounter
from worlds_into_games.arbiter.shown_parts import (
    ShownBeat,
    ShownPart,
    StepEnded,
    StepOpened,
    parts_of,
)

DUNE = dune_encounter()

LULLED = "singing-dune-lulled"  # good, a gift for the caravan
TAKEN = "singing-dune-whistler-taken"  # grave
DAY_LOST = "singing-dune-day-lost"  # bad, a wound
MAIN = "challenge.singing-dune.main"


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


# --- an episode streamed as it is written --------------------------------------------------------


def a_beat(actor: str = "idris", **fields: Any) -> dict[str, Any]:
    return {**beat(actor), **fields}


def streamed(
    text: str, encounter: Encounter = DUNE, cut: Callable[[int], int] = lambda _: 40
) -> tuple[ShownPart, ...]:
    """What a live episode publishes for `text` fed in chunks of `cut(n)` characters."""
    published: list[ShownPart] = []
    live = LiveEpisode(encounter, published.append)
    start = 0
    while start < len(text):
        end = start + max(cut(start), 1)
        live.on_llm_new_token(text[start:end])
        start = end
    assert live.shown == tuple(published)
    return live.shown


def finished(data: EpisodeData, encounter: Encounter = DUNE) -> tuple[ShownPart, ...]:
    """What the player is shown of the whole episode once it is enforced."""
    result = enforce(Episode.model_validate(data), encounter)
    return parts_of(result.episode, applied_consequences(encounter, result.episode))


def repaired_episode() -> EpisodeData:
    """An episode with something to repair on every page kind: beats dropped (a stranger, the
    back row), a seventh beat trimmed, bad and missing pictures, the challenge's picture as an
    actor and a target, an invented item and lights; and picks the consequence rules clamp."""
    data = episode_data(
        [
            judged(LULLED, fired=[liability("idris", "idris-work-song", crosses_forbids=False)]),
            judged(TAKEN, "idris"),  # no crossing: dropped for none
            judged(DAY_LOST, "idris"),
        ]
    )
    data["judgement"]["pieces"].append({"piece": "nadira", "effect": "helps", "reason": "No."})
    data["turns"][0]["beats"] = [
        a_beat("a-stranger"),
        a_beat("idris", pictures=["mood.nowhere"], lights=["idris", "nadira"]),
        a_beat("challenge.singing-dune.main", target="challenge.singing-dune"),
        a_beat("hasna"),
        a_beat("tariq", item="gourd-of-water", pictures=["crew.nadira", "mood.nowhere", MAIN]),
    ]
    data["turns"][1]["beats"] = [a_beat(line=f"Beat {index}.") for index in range(7)]
    data["turns"][2]["beats"] = [a_beat("crew", pictures=[]), a_beat("tariq")]
    return data


CUTS: list[Any] = [
    pytest.param(lambda _: 40, id="40-characters"),
    pytest.param(lambda _: 1, id="one-character"),
    pytest.param(lambda start: random.Random(start).randint(1, 90), id="random"),
]


@pytest.mark.parametrize("cut", CUTS)
def test_what_streams_is_what_the_finished_episode_shows(cut: Callable[[int], int]):
    data = repaired_episode()
    shown = streamed(json.dumps(data), cut=cut)
    assert shown == finished(data)
    assert sum(isinstance(part, ShownBeat) for part in shown) == 3 + 5 + 2


def test_each_step_ends_with_the_consequence_that_stands_for_its_turn():
    data = repaired_episode()
    result = enforce(Episode.model_validate(data), DUNE)
    applied = applied_consequences(DUNE, result.episode)
    ended = [part for part in streamed(json.dumps(data)) if isinstance(part, StepEnded)]
    by_turn = {consequence.turn: consequence for consequence in applied}
    assert [part.consequence for part in ended] == [by_turn.get(n) for n in (1, 2, 3)]
    assert [part.consequence is None for part in ended] == [False, True, False]


def test_reasoning_in_a_chunk_is_not_read_as_the_episode():
    data = repaired_episode()
    text = json.dumps(data)
    published: list[ShownPart] = []
    live = LiveEpisode(DUNE, published.append)
    for start in range(0, len(text), 40):
        live.on_llm_new_token(
            [
                {"type": "reasoning", "summary": [{"text": '{"turns": [{"beats": [{}]}]}'}]},
                {"type": "text", "text": text[start : start + 40]},
            ]
        )
    assert live.shown == finished(data)


@pytest.mark.parametrize(
    "turn",
    [
        pytest.param(
            judged(TAKEN, "idris", fired=[liability("idris", "tariq-quick-feet")]),
            id="another-members-trait",
        ),
        pytest.param(
            judged(TAKEN, "tariq", fired=[liability("tariq", "spent")]),
            id="spent-which-no-member-arrives",
        ),
    ],
)
def test_a_judgement_whose_dropped_invention_moved_the_outcome_shows_nothing(
    turn: dict[str, Any],
):
    # The dropped cost licensed a grave: whether the episode is kept needs its every invention.
    data = episode_data([judged(), turn, judged()])
    assert streamed(json.dumps(data)) == ()


@pytest.mark.parametrize(
    "data",
    [
        pytest.param(
            episode_data(
                [judged(), judged(fired=[liability("idris", "tariq-quick-feet")]), judged()]
            ),
            id="a-fired-cost-beside-no-pick",
        ),
        pytest.param(
            episode_data([judged(), judged(fired=[liability("nadira", "spent")]), judged()]),
            id="a-back-row-member-with-no-such-source",
        ),
        pytest.param(episode_data(spent=["gourd-of-water"]), id="an-uncarried-spent-item"),
    ],
)
def test_a_judgement_whose_dropped_invention_moved_nothing_still_streams(data: EpisodeData):
    # Such an episode is kept however many inventions it holds, so its story can show at once.
    shown = streamed(json.dumps(data))
    assert shown and shown == finished(data)


def test_a_judgement_that_dropped_only_an_invented_assessment_still_streams():
    data = episode_data()
    data["judgement"]["pieces"] = [{"piece": "nadira", "effect": "decisive", "reason": "No."}]
    shown = streamed(json.dumps(data))
    assert shown and shown == finished(data)


def test_a_judgement_without_three_turns_shows_nothing():
    data = episode_data()
    data["judgement"]["turns"] = [judged(), judged()]
    assert streamed(json.dumps(data)) == ()


def test_a_story_written_before_its_judgement_shows_nothing():
    data = episode_data()
    text = json.dumps({key: data[key] for key in ("turns", "judgement", "aftermath")})
    assert streamed(text) == ()


def test_a_judgement_that_fails_validation_shows_nothing():
    data = episode_data()
    data["judgement"]["deciding"] = "not a list"
    assert streamed(json.dumps(data)) == ()


def test_a_beat_that_fails_validation_is_skipped():
    data = episode_data()
    data["turns"][0]["beats"] = [
        a_beat(line="Before."),
        {**a_beat(line="Broken."), "pictures": "not a list"},
        a_beat(line="After."),
    ]
    shown = streamed(json.dumps(data))
    lines = [part.beat.line for part in shown if isinstance(part, ShownBeat) and part.turn == 1]
    assert lines == ["Before.", "After."]
    assert sum(isinstance(part, StepEnded) for part in shown) == 3


def test_turns_past_the_third_are_ignored():
    data = episode_data()
    told = finished(data)
    data["turns"].append({"title": "A fourth", "beats": [a_beat(line="Too many.")]})
    assert streamed(json.dumps(data)) == told


def test_a_turn_that_keeps_no_beat_ends_what_is_shown():
    data = episode_data()
    data["turns"][1]["beats"] = [a_beat("a-stranger")]
    shown = streamed(json.dumps(data))
    assert shown[-1] == StepOpened(turn=2, title="Turn 2")
    assert StepEnded(turn=1, consequence=None) in shown


def test_a_turn_told_without_its_title_first_holds_the_rest_back():
    data = episode_data()
    data["turns"][1] = {"beats": data["turns"][1]["beats"], "title": "Turn 2"}
    shown = streamed(json.dumps(data))
    assert shown == finished(episode_data())[:3]


def test_an_error_inside_the_live_episode_holds_the_rest_back(monkeypatch: pytest.MonkeyPatch):
    class Broken(live_episode.TurnRepair):
        def add(self, position: int, beat: Any) -> Any:
            raise RuntimeError("a bug")

    monkeypatch.setattr(live_episode, "TurnRepair", Broken)
    shown = streamed(json.dumps(episode_data()))
    assert shown == (StepOpened(turn=1, title="Turn 1"),)


# --- over the rehearsal arbiter's streamed call ---------------------------------------------------


@pytest.mark.parametrize("fault", [None, "uncaused_grave"])
async def test_over_the_rehearsal_what_streams_is_the_kept_episode(fault: Any):
    for seed in range(12):
        model = rehearsal(DUNE, f"seed:{seed}", pause_s=0).model_copy(update={"fault": fault})
        published: list[ShownPart] = []
        live = LiveEpisode(DUNE, published.append)
        resolution = await resolve_encounter(DUNE, chat_model=model, live=live)
        assert any(isinstance(part, ShownBeat) for part in live.shown)
        assert live.shown == parts_of(resolution.episode, resolution.consequences)

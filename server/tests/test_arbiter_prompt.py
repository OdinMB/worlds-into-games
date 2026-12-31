"""The arbiter's prompt: the user message carries only the rolled truth, false beliefs are marked
for the arbiter alone, the back row is named only, and the system prompt's worked example is a
valid episode, legal for its example-only encounter."""

import re
from collections.abc import Callable, Iterator
from dataclasses import replace

import pytest

from tests.arbiter_support import SetupData, assemble, broker_setup, dune_setup, fixture_content
from tests.run_support import shipped_content
from worlds_into_games.arbiter.encounter import Encounter
from worlds_into_games.arbiter.enforce import enforce
from worlds_into_games.arbiter.episode import Ask, Episode
from worlds_into_games.arbiter.prompt import (
    FALSE_BELIEF_MARK,
    render_encounter,
    system_prompt,
)
from worlds_into_games.arbiter.worked_example import worked_example
from worlds_into_games.content.library import Content
from worlds_into_games.content.setting import Example, Setting

CONTENT = fixture_content()


def broker_with_beliefs() -> SetupData:
    """The broker setup holding a true clue, a false clue, a false rumour and two scouted slots."""
    data = broker_setup()
    data["beliefs"] = {
        "clues": ["salt-pan-broker-clue-bright-pan", "salt-pan-broker-clue-old-account"],
        "rumours": ["salt-pan-broker-rumour-talk-of-debts"],
        "scouted": ["forbids", "third"],
    }
    return data


SETUPS: dict[str, Callable[[], SetupData]] = {"dune": dune_setup, "broker": broker_with_beliefs}


def section(text: str, tag: str) -> str:
    match = re.search(rf"<{tag}>(.*?)</{tag}>", text, re.DOTALL)
    assert match, f"no <{tag}> section"
    return match.group(1)


# --- the user message -----------------------------------------------------------------------------


@pytest.mark.parametrize("setup", list(SETUPS))
def test_the_user_message_never_holds_a_variant_that_was_not_rolled(setup: str) -> None:
    data = SETUPS[setup]()
    text = render_encounter(assemble(data))
    challenge = CONTENT.challenges[data["challenge"]]
    rolled = set(data["rolled"].values())
    held_clues = set(data["beliefs"]["clues"])
    slots = (challenge.asks, challenge.forbids, challenge.third)
    variants = [variant for slot in slots for variant in slot.variants]

    hidden = [variant for variant in variants if variant.id not in rolled]
    assert len(hidden) == 6
    for variant in hidden:
        # A held clue about a variant that was not rolled is a false belief, and shown as one.
        clues = [clue.wording for clue in variant.clues if clue.id not in held_clues]
        for leak in (variant.id, variant.facts, variant.why, *clues):
            assert leak not in text, f"{variant.id} leaked: {leak!r}"
    # The rolled truth does reach the arbiter, so the check above is not passing on silence.
    for variant in variants:
        if variant.id in rolled:
            assert variant.facts in text
            assert variant.why in text


@pytest.mark.parametrize("setup", list(SETUPS))
def test_the_user_message_never_holds_the_wait_passage_written_for_the_player(setup: str) -> None:
    data = SETUPS[setup]()
    text = render_encounter(assemble(data))
    challenge = CONTENT.challenges[data["challenge"]]
    assert challenge.wait_passage not in text
    # The challenge's fixed core does reach it, so the check above is not passing on silence.
    assert challenge.opening in text


@pytest.mark.parametrize("setup", list(SETUPS))
def test_false_beliefs_are_marked_for_the_arbiter_and_true_ones_are_not(setup: str) -> None:
    encounter = assemble(SETUPS[setup]())
    beliefs = section(render_encounter(encounter), "beliefs")
    assert {belief.true for belief in encounter.beliefs} == {True, False}
    for belief in encounter.beliefs:
        (line,) = [line for line in beliefs.splitlines() if belief.wording in line]
        assert (FALSE_BELIEF_MARK in line) is (not belief.true), line


def test_a_member_without_a_stance_is_said_to_have_none_and_what_leads_them_instead() -> None:
    data = dune_setup()
    data["loadout"]["forward"][0]["stance"] = None
    text = section(render_encounter(assemble(data)), "forward")
    first, second = [line for line in text.splitlines() if "Stance: " in line]
    assert "Stance: none chosen, so nothing leads them but their traits" in first
    assert "Stance: Lead (" in second


def consequence_line(text: str, entry_id: str) -> str:
    """The `<consequences>` line of one entry."""
    lines = section(text, "consequences").splitlines()
    (line,) = [line for line in lines if line.startswith(f"- {entry_id} ")]
    return line


def test_a_wound_line_carries_its_card_and_an_item_gained_line_its_item() -> None:
    text = render_encounter(assemble(dune_setup()))
    card = CONTENT.wound_cards["sand-in-the-lungs"]
    wound = consequence_line(text, "singing-dune-sand-swallowed")
    assert card.name in wound
    assert card.cost in wound
    assert CONTENT.items["salt-cake"].name in consequence_line(text, "singing-dune-salt-unburied")


def test_back_row_members_are_named_but_bring_nothing_into_play() -> None:
    encounter = assemble(dune_setup())
    text = render_encounter(encounter)
    assert encounter.back_row
    for member in encounter.back_row:
        assert member.crew.name in text
        for trait in member.crew.traits:
            assert trait.gift not in text
            assert trait.cost not in text
    # Forward members' traits do reach it.
    for member in encounter.forward:
        for trait in member.crew.traits:
            assert trait.cost in text


# --- the worked example ---------------------------------------------------------------------------


def with_example(example: Example | None) -> Setting:
    """The fixture's setting with another worked example, or none."""
    return replace(CONTENT.setting, example=example)


def test_a_setting_without_an_example_has_a_prompt_without_that_section() -> None:
    bare = with_example(None)
    assert worked_example(bare) is None
    assert "example" not in system_prompt(bare)
    assert "<example>" in system_prompt(with_example(shipped_content().setting.example))


def test_an_example_that_is_no_encounter_is_refused_naming_the_file_and_the_field() -> None:
    shown = shipped_content().setting.example
    assert shown is not None
    broken = Example(
        encounter={key: value for key, value in shown.encounter.items() if key != "customs"},
        episode=shown.episode,
    )
    with pytest.raises(ValueError, match=r"(?s)example\.yaml.*encounter\.customs"):
        system_prompt(with_example(broken))


def test_an_example_whose_consequences_name_a_missing_card_or_item_is_refused_naming_it() -> None:
    encounter = assemble(dune_setup())
    whole = encounter.model_dump(mode="json")
    shown = shipped_content().setting.example
    assert shown is not None
    assert worked_example(with_example(Example(encounter=whole, episode=shown.episode)))
    for field, missing in (("wound_cards", "sand-in-the-lungs"), ("spoils", "salt-cake")):
        lacking = {**whole, field: [each for each in whole[field] if each["id"] != missing]}
        broken = with_example(Example(encounter=lacking, episode=shown.episode))
        with pytest.raises(ValueError, match=rf"example\.yaml encounter\.{field}: .*{missing}"):
            system_prompt(broken)


def example_encounter() -> Encounter:
    """The shipped setting's example encounter."""
    example = worked_example(shipped_content().setting)
    assert example is not None
    return example[0]


def example_episode() -> Episode:
    """The shipped example's episode exactly as the system prompt shows it."""
    prompt = system_prompt(shipped_content().setting)
    return Episode.model_validate_json(section(prompt, "example_episode"))


def test_the_worked_example_parses_as_an_episode() -> None:
    example_episode()


def test_the_worked_example_is_legal_for_its_encounter() -> None:
    result = enforce(example_episode(), example_encounter())
    assert result.corrections == ()


def test_the_worked_example_has_everyone_forward_act_in_turn_1_and_keeps_a_met_ask_met() -> None:
    # The prompt's rules, which the one whole episode the model sees must follow.
    turns = example_episode().judgement.turns
    forward = {member.id for member in example_encounter().forward}
    assert forward <= set(turns[0].acted)
    asks = [turn.ask for turn in turns]
    assert asks == sorted(asks, key=lambda ask: ask == Ask.met)


def ids_in(value: object) -> Iterator[str]:
    """Every `id` value anywhere in a dumped structure."""
    if isinstance(value, dict):
        for key, inner in value.items():
            if key == "id" and isinstance(inner, str):
                yield inner
            yield from ids_in(inner)
    elif isinstance(value, list | tuple):
        for inner in value:
            yield from ids_in(inner)


def content_ids(content: Content) -> set[str]:
    lookups = (
        content.challenges, content.variants, content.clues, content.hooks, content.rumours,
        content.vignettes, content.wound_cards, content.traits, content.crew, content.items,
        content.rites, content.customs, content.stances, content.consequences,
        content.conditions, content.moods, content.pictures,
    )  # fmt: skip
    return {piece_id for lookup in lookups for piece_id in lookup}


def example_only_ids(example: Encounter) -> set[str]:
    """The example's own ids: all but the stances, which the whole game shares."""
    shared = {member.stance.id for member in example.forward if member.stance}
    return set(ids_in(example.model_dump())) - shared


def test_the_example_shares_no_id_with_the_game_content() -> None:
    example = example_only_ids(example_encounter())
    assert example_encounter().challenge.id in example
    for content in (CONTENT, shipped_content()):
        assert not example & content_ids(content)


def test_the_examples_stances_are_the_shipped_games_own() -> None:
    # The system prompt teaches these: a stale copy would teach an id or a description the game
    # no longer has.
    stances = [member.stance for member in example_encounter().forward if member.stance]
    assert stances
    for stance in stances:
        assert shipped_content().stances.get(stance.id) == stance, stance.id

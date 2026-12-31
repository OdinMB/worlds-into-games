"""A setting's worked example (`example.yaml`) as the arbiter's own models, so that the system
prompt renders its input exactly as it renders a real one."""

from collections.abc import Iterator

from worlds_into_games.arbiter.encounter import Encounter
from worlds_into_games.arbiter.episode import Episode
from worlds_into_games.content.library import Content
from worlds_into_games.content.problems import Problem
from worlds_into_games.content.reading import validated
from worlds_into_games.content.setting import EXAMPLE_FILE, Example, Setting

__all__ = ["example_problems", "worked_example"]


def worked_example(setting: Setting) -> tuple[Encounter, Episode] | None:
    """The example's encounter and its episode; None for a setting without one. `ValueError`
    naming all that keeps it from being shown."""
    if setting.example is None:
        return None
    problems: list[Problem] = []
    encounter, episode = _read(setting.example, setting, problems)
    if encounter is None or episode is None or problems:
        listed = "\n".join(f"  {problem}" for problem in problems)
        raise ValueError(f"the setting's worked example cannot be shown:\n{listed}")
    return encounter, episode


def example_problems(content: Content) -> tuple[Problem, ...]:
    """Everything wrong with the content's example, none without one: what keeps it from being
    shown, and each stance in it that the world does not have, which the arbiter would learn from
    and no player can take."""
    if content.setting.example is None:
        return ()
    problems: list[Problem] = []
    encounter, _ = _read(content.setting.example, content.setting, problems)
    if encounter is not None:
        for index, member in enumerate(encounter.forward):
            if member.stance is not None and member.stance.id not in content.stances:
                lacks = f"the world has no stance {member.stance.id!r}"
                path = f"encounter.forward[{index}].stance"
                problems.append(Problem(EXAMPLE_FILE, path, lacks))
    return tuple(problems)


def _read(
    example: Example, setting: Setting, problems: list[Problem]
) -> tuple[Encounter | None, Episode | None]:
    """The example's two halves, each None where it does not read, after adding every problem."""
    shown = {**example.encounter, "setting": setting}
    encounter = validated(Encounter, shown, EXAMPLE_FILE, "encounter", problems)
    episode = validated(Episode, example.episode, EXAMPLE_FILE, "episode", problems)
    if encounter is not None:
        problems.extend(_missing_pieces(encounter))
    return encounter, episode


def _missing_pieces(encounter: Encounter) -> Iterator[Problem]:
    """The wound cards and items the encounter's consequences name and it does not hold. A real
    encounter takes them from the content (`arbiter.encounter`); an example is written by hand."""
    cards = {card.id for card in encounter.wound_cards}
    spoils = {item.id for item in encounter.spoils}
    for entry in encounter.consequences:
        if entry.card is not None and entry.card not in cards:
            lacks = f"lacks {entry.card!r}, the card {entry.id!r} lays"
            yield Problem(EXAMPLE_FILE, "encounter.wound_cards", lacks)
        if entry.item is not None and entry.item not in spoils:
            lacks = f"lacks {entry.item!r}, the item {entry.id!r} gives"
            yield Problem(EXAMPLE_FILE, "encounter.spoils", lacks)

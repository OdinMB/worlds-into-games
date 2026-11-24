"""An episode's readable pages: the reveal page names each turn's pick by its entry's name and kind
from the encounter's list, with what it falls on, and says when a turn ended with none; an id the
list does not hold stays as it is.

The episodes are JSON-shaped data built by hand (`tests.arbiter_support`), as records keep them."""

from narrative_rogue.evals.pages import episode_pages
from tests.arbiter_support import dune_encounter, episode_data, judged


def reveal(lines: list[str]) -> list[str]:
    return lines[lines.index("#### Reveal") :]


def turn_line(lines: list[str], number: int) -> str:
    (line,) = [line for line in reveal(lines) if f"Turn {number}:" in line]
    return line


def test_the_reveal_names_each_turns_pick_by_its_entry_and_kind() -> None:
    encounter = dune_encounter()
    rest = encounter.consequence("singing-dune-lulled")
    day = encounter.consequence("singing-dune-day-lost")
    assert rest is not None and day is not None
    episode = episode_data(
        [judged(rest.id, "idris"), judged(), judged(day.id)]
    )

    lines = episode_pages(episode, encounter)

    first, second, third = (turn_line(lines, number) for number in (1, 2, 3))
    assert rest.name in first and rest.severity in first
    # What a pick falls on is named too, by the encounter's name for it.
    assert "Idris" in first and "idris" not in first
    assert day.name in third and day.severity in third
    assert rest.name not in second and day.name not in second
    assert "none" in second
    # The reveal never shows an entry's id where it has its name.
    assert not any(entry.id in line for line in reveal(lines) for entry in (rest, day))


def test_a_pick_the_encounter_does_not_list_keeps_its_id() -> None:
    encounter = dune_encounter()
    episode = episode_data([judged("a-consequence-from-elsewhere"), judged(), judged()])
    assert "a-consequence-from-elsewhere" in turn_line(episode_pages(episode, encounter), 1)

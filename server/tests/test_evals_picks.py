"""A turn's consequence as the bake-off sees it: a pick's kind is its entry's severity, or none for
a turn that kept no pick; a case's expectation for a turn accepts a pick by its entry's id or by a
kind it names, an id naming only itself; the expectation's kinds add each named id's severity to
the kinds it names; and only grave against good is a wide swing."""

from itertools import product

import pytest
from pydantic import ValidationError

from tests.arbiter_support import dune_encounter
from worlds_into_games.content.models import Severity
from worlds_into_games.evals.picks import (
    KIND_ORDER,
    PickKind,
    TurnExpectation,
    TurnPick,
    UnknownTokens,
    is_wide,
)

GOOD, BAD, GRAVE, NONE = PickKind.good, PickKind.bad, PickKind.grave, PickKind.none

# The entries a test expectation may name, as an encounter's list would give them.
SEVERITIES: dict[str, Severity] = {
    "dune-gift": "good",
    "dune-other-gift": "good",
    "dune-wound": "bad",
    "dune-taken": "grave",
}


def expecting(*tokens: str) -> TurnExpectation:
    return TurnExpectation.of(tokens, SEVERITIES)


def picked(entry: str | None) -> TurnPick:
    kind = NONE if entry is None else PickKind(SEVERITIES[entry])
    return TurnPick(entry=entry, kind=kind)


# --- a pick ---------------------------------------------------------------------------------------


def test_a_picks_kind_is_its_entrys_severity_and_none_without_an_entry() -> None:
    encounter = dune_encounter()
    for entry in encounter.consequences:
        assert TurnPick.of(entry) == TurnPick(entry=entry.id, kind=PickKind(entry.severity))
    assert TurnPick.of(None) == TurnPick(entry=None, kind=NONE)


@pytest.mark.parametrize(("entry", "kind"), [(None, GOOD), ("dune-gift", NONE)])
def test_a_pick_is_of_kind_none_exactly_when_it_names_no_entry(
    entry: str | None, kind: PickKind
) -> None:
    with pytest.raises(ValidationError, match="none"):
        TurnPick(entry=entry, kind=kind)


# --- what an expectation accepts ------------------------------------------------------------------


def test_an_expectation_accepts_the_entries_it_names_and_no_other_of_their_kind() -> None:
    expectation = expecting("dune-gift")
    assert expectation.accepts(picked("dune-gift"))
    assert not expectation.accepts(picked("dune-other-gift"))
    assert not expectation.accepts(picked(None))


def test_an_expectation_accepts_every_entry_of_a_kind_it_names() -> None:
    expectation = expecting("good")
    assert expectation.accepts(picked("dune-gift"))
    assert expectation.accepts(picked("dune-other-gift"))
    assert not expectation.accepts(picked("dune-wound"))
    assert not expectation.accepts(picked(None))


def test_only_an_expectation_naming_none_accepts_a_turn_without_a_pick() -> None:
    assert expecting("none", "dune-wound").accepts(picked(None))
    assert expecting("none", "dune-wound").accepts(picked("dune-wound"))
    assert not expecting("bad", "grave").accepts(picked(None))


def test_an_expectations_kinds_are_the_kinds_it_names_and_its_ids_severities() -> None:
    expectation = expecting("dune-gift", "none", "dune-taken")
    assert expectation.tokens == ("dune-gift", "none", "dune-taken")
    assert expectation.ids == {"dune-gift", "dune-taken"}
    assert expectation.named_kinds == {NONE}
    assert expectation.kinds == {GOOD, NONE, GRAVE}


def test_a_token_that_is_neither_a_kind_nor_a_listed_entry_is_refused_with_every_other() -> None:
    with pytest.raises(UnknownTokens) as caught:
        expecting("goood", "dune-gift", "dune-elsewhere")
    assert caught.value.tokens == ("goood", "dune-elsewhere")


# --- the kind order and wide swings ---------------------------------------------------------------


@pytest.mark.parametrize(("a", "b"), list(product(KIND_ORDER, repeat=2)))
def test_only_grave_against_good_is_a_wide_swing(a: PickKind, b: PickKind) -> None:
    assert is_wide(a, b) is ({a, b} == {GRAVE, GOOD})

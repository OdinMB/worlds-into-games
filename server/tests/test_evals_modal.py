"""Each (arm, case)'s modal kinds: a modal over any keys lists its most frequent keys in its own tie
order; per turn, the kind a group's ok calls end with most often, worst first in a tie; a call's
kind multiset, its three turns' kinds in any order; a case's modal multiset over its ok calls,
undefined in a tie or without an ok call; and the one ok episode per arm and scored case that ends
with the case's modal outcome and its typical goods, chosen by a seed, for the grader and the
blind export.

Records are built by hand (`tests.evals_support`), never by the runner."""

from tests.evals_support import BAD, GOOD, GRAVE, NONE, case, every, repeats
from worlds_into_games.evals.modal import (
    Modal,
    kind_multiset,
    modal_episodes,
    multiset_modal,
    turn_modals,
)

# --- a modal over any keys ------------------------------------------------------------------------


def test_a_modal_lists_its_most_frequent_keys_in_its_own_tie_order() -> None:
    counts = {"b": 2, "a": 2, "c": 1}
    tied = Modal(counts, order=("a", "b", "c"))
    assert (tied.top, tied.tie, tied.value, tied.count) == (("a", "b"), True, None, 2)
    assert Modal(counts, order=("c", "b", "a")).top == ("b", "a")


def test_a_modal_has_a_value_only_for_a_single_most_frequent_key() -> None:
    single = Modal({"a": 1, "b": 3}, order=("a", "b"))
    assert (single.top, single.tie, single.value, single.count) == (("b",), False, "b", 3)
    empty: Modal[str] = Modal({}, order=("a", "b"))
    assert (empty.top, empty.tie, empty.value, empty.count) == ((), False, None, 0)


# --- each turn's modal kind -----------------------------------------------------------------------


def test_each_turns_modal_kind_is_over_the_ok_calls_and_ties_list_the_worst_first() -> None:
    anchor = case("a")
    records = repeats(
        anchor, (GOOD, NONE, BAD), (GOOD, GOOD, BAD), (GRAVE, NONE, GOOD), "invalid", "error",
    )
    first, second, third = turn_modals(records)
    assert dict(first.counts) == {GOOD: 2, GRAVE: 1}
    assert (first.value, second.value, third.value) == (GOOD, NONE, BAD)
    _, tied, _ = turn_modals(repeats(anchor, (GOOD, GOOD, BAD), (GOOD, NONE, BAD)))
    assert tied.top == (NONE, GOOD)


# --- a case's modal kind multiset -----------------------------------------------------------------


def test_a_calls_kind_multiset_ignores_which_turn_each_kind_fell_on() -> None:
    assert kind_multiset((GOOD, NONE, BAD)) == kind_multiset((BAD, GOOD, NONE))
    assert kind_multiset((GOOD, NONE, BAD)) != kind_multiset((GOOD, GOOD, BAD))
    # Worst first, so a multiset reads the same way whichever call gave it.
    assert kind_multiset((GOOD, GRAVE, NONE)) == (GRAVE, NONE, GOOD)


def test_a_cases_modal_multiset_is_over_its_ok_calls_whatever_turn_each_kind_fell_on() -> None:
    anchor = case("a")
    records = repeats(
        anchor, (GOOD, NONE, BAD), (BAD, GOOD, NONE), (NONE, BAD, GOOD), (GOOD, GOOD, BAD),
        "invalid", "error",
    )
    modal = multiset_modal(records)
    assert modal.value == (BAD, NONE, GOOD)
    assert modal.count == 3
    # Per turn no kind holds as often: the turns move, the outcome does not.
    assert max(turn.count for turn in turn_modals(records)) == 2


def test_a_tie_or_no_ok_call_leaves_the_modal_multiset_undefined() -> None:
    anchor = case("a")
    tied = [(GOOD, GOOD, BAD), (GOOD, NONE, BAD)]
    assert multiset_modal(repeats(anchor, *tied)).value is None
    assert multiset_modal(repeats(anchor, *tied)).tie
    # A third call breaks the tie, in any turn order.
    assert multiset_modal(repeats(anchor, *tied, (BAD, GOOD, GOOD))).value == (BAD, GOOD, GOOD)
    assert multiset_modal(repeats(anchor, "invalid", "refusal")).value is None


# --- one modal episode per arm and case -----------------------------------------------------------


def test_one_episode_with_the_cases_modal_outcome_is_chosen_per_arm_and_scored_case() -> None:
    first, second = case("a"), case("b", "strange")
    reworded = case("a-shuffled", "rewording", twin_of="a")
    records = (
        # Bad, none and good, on whichever turns, is the modal multiset: three calls give it.
        # Turn by turn the modal kinds are good, good, bad, which only the fourth call ends with.
        repeats(first, (GOOD, NONE, BAD), (BAD, GOOD, NONE), (NONE, BAD, GOOD), (GOOD, GOOD, BAD),
                arm="luna-low")
        + repeats(second, every(BAD), every(BAD), every(GOOD), arm="luna-low")
        + repeats(reworded, every(GOOD), every(GOOD), arm="luna-low")
        + repeats(first, every(NONE), every(NONE), "invalid", arm="luna-high")
        + repeats(second, every(GOOD), arm="luna-high")
    )
    chosen = modal_episodes(records, [first, second, reworded], seed=7)
    assert [(e.arm, e.case.id, kind_multiset(e.kinds)) for e in chosen.episodes] == [
        ("luna-low", "a", (BAD, NONE, GOOD)), ("luna-low", "b", every(BAD)),
        ("luna-high", "a", every(NONE)), ("luna-high", "b", every(GOOD)),
    ]
    assert chosen.episodes[0].record.repeat in {1, 2, 3}
    for episode in chosen.episodes:
        assert episode.record.status == "ok"
        assert (episode.record.arm, episode.record.case) == (episode.arm, episode.case.id)
    assert chosen.unchosen == ()


def test_which_matching_episode_is_chosen_is_fixed_by_the_seed() -> None:
    anchor = case("a")
    records = repeats(
        anchor, (GOOD, BAD, GOOD), (BAD, GOOD, GOOD), every(GOOD), (GOOD, GOOD, BAD),
        (GOOD, BAD, GOOD),
    )

    def chosen(seed: int) -> int:
        (episode,) = modal_episodes(records, [anchor], seed=seed).episodes
        return episode.record.repeat

    assert chosen(3) == chosen(3)
    assert {chosen(seed) for seed in range(40)} == {1, 2, 4, 5}


def test_the_chosen_episode_gives_the_modal_outcomes_typical_goods() -> None:
    anchor = case("a")
    # By kinds alone, three goods and a bad with two nones tie at three calls each. One outcome,
    # no loss and two or three goods, holds four calls, and three goods is its typical count.
    records = repeats(
        anchor, every(GOOD), every(GOOD), every(GOOD), (GOOD, NONE, GOOD),
        (BAD, NONE, NONE), (NONE, BAD, NONE), (NONE, NONE, BAD),
    )

    def chosen(seed: int) -> int:
        (episode,) = modal_episodes(records, [anchor], seed=seed).episodes
        return episode.record.repeat

    assert {chosen(seed) for seed in range(40)} == {1, 2, 3}


def test_a_case_without_a_modal_outcome_is_left_unchosen_with_why() -> None:
    tied, failed, fine = case("tied"), case("failed"), case("fine")
    records = (
        repeats(tied, (GOOD, GOOD, BAD), every(GOOD), arm="luna-low")
        + repeats(failed, "invalid", "refusal", arm="luna-low")
        + repeats(fine, every(GOOD), arm="luna-low")
        # The cap stopped this arm before it reached the other cases.
        + repeats(fine, every(GOOD), arm="luna-high")
    )
    chosen = modal_episodes(records, [tied, failed, fine], seed=0)
    assert [(e.arm, e.case.id) for e in chosen.episodes] == [
        ("luna-low", "fine"), ("luna-high", "fine"),
    ]
    assert [(u.arm, u.case, u.reason) for u in chosen.unchosen] == [
        ("luna-low", "tied", "tie"),
        ("luna-low", "failed", "no ok episode"),
        ("luna-high", "tied", "no ok episode"),
        ("luna-high", "failed", "no ok episode"),
    ]

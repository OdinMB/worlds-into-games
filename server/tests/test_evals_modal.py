"""Each (arm, case)'s modal kinds: a modal over any keys lists its most frequent keys in its own tie
order; per turn, the kind a group's ok calls end with most often, worst first in a tie; a case's
kind vector, its three turns' modal kinds, undefined when any turn ties or no call is ok; and the
one ok episode per arm and scored case whose own kinds are that vector, chosen by a seed, for the
grader and the blind export.

Records are built by hand (`tests.evals_support`), never by the runner."""

from narrative_rogue.evals.modal import Modal, kind_vector, modal_episodes, turn_modals
from tests.evals_support import BAD, GOOD, GRAVE, NONE, case, every, repeats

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


# --- each turn's modal kind and the kind vector ---------------------------------------------------


def test_each_turns_modal_kind_is_over_the_ok_calls_and_ties_list_the_worst_first() -> None:
    anchor = case("a")
    records = repeats(
        anchor, (GOOD, NONE, BAD), (GOOD, GOOD, BAD), (GRAVE, NONE, GOOD), "invalid", "error",
    )
    first, second, third = turn_modals(records)
    assert dict(first.counts) == {GOOD: 2, GRAVE: 1}
    assert (first.value, second.value, third.value) == (GOOD, NONE, BAD)
    assert kind_vector((first, second, third)) == (GOOD, NONE, BAD)
    _, tied, _ = turn_modals(repeats(anchor, (GOOD, GOOD, BAD), (GOOD, NONE, BAD)))
    assert tied.top == (NONE, GOOD)


def test_a_tie_on_any_turn_or_no_ok_call_leaves_the_kind_vector_undefined() -> None:
    anchor = case("a")
    tied = [(GOOD, GOOD, BAD), (GOOD, NONE, BAD)]
    assert kind_vector(turn_modals(repeats(anchor, *tied))) is None
    # A third call breaks the tie.
    assert kind_vector(turn_modals(repeats(anchor, *tied, (GOOD, GOOD, BAD)))) == (GOOD, GOOD, BAD)
    assert kind_vector(turn_modals(repeats(anchor, "invalid", "refusal"))) is None


# --- one modal episode per arm and case -----------------------------------------------------------


def test_one_episode_whose_kinds_are_the_kind_vector_is_chosen_per_arm_and_scored_case() -> None:
    first, second = case("a"), case("b", "strange")
    reworded = case("a-shuffled", "rewording", twin_of="a")
    records = (
        # Turn by turn the modal kinds are good, none, bad, which only the first two calls end
        # with exactly.
        repeats(first, (GOOD, NONE, BAD), (GOOD, NONE, BAD), (GOOD, GOOD, BAD), (BAD, NONE, NONE),
                arm="luna-low")
        + repeats(second, every(BAD), every(BAD), every(GOOD), arm="luna-low")
        + repeats(reworded, every(GOOD), every(GOOD), arm="luna-low")
        + repeats(first, every(NONE), every(NONE), "invalid", arm="luna-high")
        + repeats(second, every(GOOD), arm="luna-high")
    )
    chosen = modal_episodes(records, [first, second, reworded], seed=7)
    assert [(e.arm, e.case.id, e.kinds) for e in chosen.episodes] == [
        ("luna-low", "a", (GOOD, NONE, BAD)), ("luna-low", "b", every(BAD)),
        ("luna-high", "a", every(NONE)), ("luna-high", "b", every(GOOD)),
    ]
    assert chosen.episodes[0].record.repeat in {1, 2}
    for episode in chosen.episodes:
        assert episode.record.status == "ok"
        assert (episode.record.arm, episode.record.case) == (episode.arm, episode.case.id)
    assert chosen.unchosen == ()


def test_which_matching_episode_is_chosen_is_fixed_by_the_seed() -> None:
    anchor = case("a")
    records = repeats(anchor, every(GOOD), every(GOOD), (GOOD, BAD, GOOD), every(GOOD), every(GOOD))

    def chosen(seed: int) -> int:
        (episode,) = modal_episodes(records, [anchor], seed=seed).episodes
        return episode.record.repeat

    assert chosen(3) == chosen(3)
    assert {chosen(seed) for seed in range(40)} == {1, 2, 4, 5}


def test_a_case_without_a_kind_vector_or_a_call_matching_it_is_left_unchosen_with_why() -> None:
    tied, failed, unmatched, fine = case("tied"), case("failed"), case("unmatched"), case("fine")
    records = (
        repeats(tied, (GOOD, GOOD, BAD), (GOOD, NONE, BAD), arm="luna-low")
        + repeats(failed, "invalid", "refusal", arm="luna-low")
        # Each turn's modal kind is good, but no call is good on all three.
        + repeats(unmatched, (GOOD, GOOD, NONE), (GOOD, NONE, GOOD), (NONE, GOOD, GOOD),
                  arm="luna-low")
        + repeats(fine, every(GOOD), arm="luna-low")
        # The cap stopped this arm before it reached the other cases.
        + repeats(fine, every(GOOD), arm="luna-high")
    )
    chosen = modal_episodes(records, [tied, failed, unmatched, fine], seed=0)
    assert [(e.arm, e.case.id) for e in chosen.episodes] == [
        ("luna-low", "fine"), ("luna-high", "fine"),
    ]
    assert [(u.arm, u.case, u.reason) for u in chosen.unchosen] == [
        ("luna-low", "tied", "tie"),
        ("luna-low", "failed", "no ok episode"),
        ("luna-low", "unmatched", "no match"),
        ("luna-high", "tied", "no ok episode"),
        ("luna-high", "failed", "no ok episode"),
        ("luna-high", "unmatched", "no ok episode"),
    ]

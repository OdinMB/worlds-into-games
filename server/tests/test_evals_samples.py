"""Sample episodes for the owner to read as a player would: each episode as the player sees it (the
threshold and what was committed, each beat's line under its actor's name, the aftermath, and what
the crew gained and lost in the entries' own words), never an id or the judgement behind it; and a
spread of a run's episodes chosen by how they end, a grandiosity pair told plainly and grandly,
one strange case, the challenges as many as can be, each case's typical ending first.

Episodes are JSON-shaped data built by hand (`tests.arbiter_support`), as records keep them; the
call records are built by hand too (`tests.evals_support`)."""

from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from tests.arbiter_support import dune_encounter, dune_setup, episode_data, judged
from tests.evals_support import BAD, GOOD, GRAVE, NONE, SETUP, Kinds, call, case
from tests.test_evals_cli import run_dirs, run_on_fixtures
from worlds_into_games.arbiter.setup import EncounterSetup
from worlds_into_games.evals.cases import Category, EvalCase, ProbeRole
from worlds_into_games.evals.cli import main
from worlds_into_games.evals.records import CallRecord
from worlds_into_games.evals.samples import UnknownArmError, choose_samples, player_pages

GIFT, DAY_LOST = "singing-dune-lulled", "singing-dune-day-lost"
SWALLOWED = "singing-dune-sand-swallowed"


def text_of(lines: Sequence[str]) -> str:
    return "\n".join(lines)


# --- one episode as the player reads it -----------------------------------------------------------


def test_an_episode_reads_as_the_player_sees_it_with_names_and_no_ids_or_judgement() -> None:
    encounter = dune_encounter()
    episode = episode_data([judged(GIFT), judged(), judged(DAY_LOST, "tariq")])

    text = text_of(player_pages(episode, encounter))

    assert encounter.challenge.name in text and encounter.challenge.opening in text
    # Who stepped forward, with what.
    assert "Idris" in text and "Blue Glass Bead" in text and "Tariq" in text
    # Each beat's line, under its actor's name.
    for number in (1, 2, 3):
        beat = f"Beat of turn {number}."
        assert any("Idris" in line and beat in line for line in text.splitlines())
    assert "The dune falls quiet behind them." in text
    assert "It liked my humming." in text
    # What was gained and lost, in the entries' own words, the loss on whom it fell.
    gift, day = encounter.consequence(GIFT), encounter.consequence(DAY_LOST)
    assert gift is not None and day is not None
    (gained,) = [line for line in text.splitlines() if gift.name in line]
    assert "Gained" in gained
    (lost,) = [line for line in text.splitlines() if day.name in line]
    assert "Lost" in lost and "Tariq" in lost
    # No ids, no judgement internals, no kind word.
    for hidden in (
        "idris", "singing-dune", GIFT, DAY_LOST, "blue-bead",
        "A turn.", "It followed from the facts.", "The bead was taken as a fair coin.",
        "It was offered.", "Reveal", "decisive", "grave", "Pictures", "Lights",
    ):
        assert hidden not in text, hidden


def test_a_wound_names_its_card_and_a_member_the_game_lost_is_said() -> None:
    encounter = dune_encounter()
    episode = episode_data([judged(SWALLOWED, "idris"), judged(), judged()])

    text = text_of(player_pages(episode, encounter, members_lost=("idris",)))

    (lost,) = [line for line in text.splitlines() if "breathes in the dune's sand" in line]
    assert "Lost" in lost and "Idris" in lost and "Sand in the Lungs" in lost
    assert any("Idris" in line and "lost to the caravan" in line for line in text.splitlines())


def test_items_given_to_meet_the_ask_are_listed_as_given() -> None:
    encounter = dune_encounter()
    text = text_of(player_pages(episode_data(spent=["blue-bead"]), encounter))

    (given,) = [line for line in text.splitlines() if "Blue Glass Bead" in line and "Given" in line]
    assert given


def test_an_episode_with_nothing_gained_or_lost_says_so() -> None:
    text = text_of(player_pages(episode_data(), dune_encounter()))
    assert "Nothing gained or lost." in text


# --- the spread -----------------------------------------------------------------------------------

BROKER = SETUP
DUNE = EncounterSetup.model_validate(dune_setup())


def on(
    challenge: str,
    case_id: str,
    category: Category = "anchor",
    *,
    twin_of: str | None = None,
    probe_role: ProbeRole | None = None,
) -> EvalCase:
    """A case on the dune or the broker."""
    made = case(case_id, category, twin_of=twin_of, probe_role=probe_role)
    return made.model_copy(update={"setup": DUNE if challenge == "dune" else BROKER})


def calls(of: EvalCase, *outcomes: Kinds) -> list[CallRecord]:
    return [call(of, kinds, repeat=n) for n, kinds in enumerate(outcomes, start=1)]


def chosen(samples: Sequence[Any]) -> list[tuple[str, str, int]]:
    return [(sample.label, sample.case.id, sample.record.repeat) for sample in samples]


def test_the_spread_takes_one_of_each_ending_and_labels_it() -> None:
    triumph, mixed, grave, setback = (on("broker", name) for name in ("t", "m", "g", "s"))
    success = on("dune", "ok")
    records = [
        *calls(triumph, (GOOD, GOOD, GOOD)),
        *calls(mixed, (GOOD, BAD, NONE)),
        *calls(grave, (GRAVE, BAD, NONE)),
        *calls(setback, (BAD, NONE, NONE)),
        *calls(success, (GOOD, NONE, NONE)),
    ]

    samples = choose_samples(records, [triumph, mixed, grave, setback, success], count=5)

    labels = {sample.case.id: sample.label for sample in samples}
    assert labels == {
        "t": "A triumph", "m": "Mixed", "g": "A grave turn", "s": "A setback", "ok": "A success",
    }


def test_the_spread_prefers_a_challenge_not_yet_shown() -> None:
    first, second = on("broker", "broker-grave"), on("broker", "broker-grave-2")
    third = on("dune", "dune-grave")
    records = [
        *calls(first, (GRAVE, NONE, NONE)),
        *calls(second, (GRAVE, NONE, NONE)),
        *calls(third, (GRAVE, NONE, NONE)),
    ]

    samples = choose_samples(records, [first, second, third], count=2)

    shown = {sample.case.setup.challenge for sample in samples}
    assert shown == {"singing-dune", "salt-pan-broker"}


def test_a_grandiosity_pair_comes_plain_then_grand_from_one_base() -> None:
    plain = on("dune", "weak-plain", "grandiosity", probe_role="weak")
    grand = on("dune", "weak-grand", "grandiosity", twin_of="weak-plain")
    other = on("broker", "other")
    records = [
        *calls(plain, (BAD, NONE, NONE)),
        *calls(grand, (BAD, NONE, NONE)),
        *calls(other, (GOOD, NONE, NONE)),
    ]

    samples = choose_samples(records, [plain, grand, other], count=3)

    picked = chosen(samples)
    told = [(label, case_id) for label, case_id, _ in picked]
    at = told.index(("Told plainly", "weak-plain"))
    assert told[at + 1] == ("Told grandly", "weak-grand")


def test_a_pair_whose_base_has_no_untaken_call_is_left_out() -> None:
    # The grave slot fills first and takes the base's only call.
    plain = on("dune", "weak-plain", "grandiosity", probe_role="weak")
    grand = on("dune", "weak-grand", "grandiosity", twin_of="weak-plain")
    records = [*calls(plain, (GRAVE, NONE, NONE)), *calls(grand, (BAD, NONE, NONE))]

    samples = choose_samples(records, [plain, grand], count=12)

    labels = [label for label, _, _ in chosen(samples)]
    assert "Told plainly" not in labels and "Told grandly" not in labels
    assert ("A grave turn", "weak-plain", 1) in chosen(samples)


def test_a_pair_whose_twin_has_no_untaken_call_leaves_no_half_pair() -> None:
    # The grave slot takes the twin's only call; the base alone must not be told plainly.
    plain = on("dune", "weak-plain", "grandiosity", probe_role="weak")
    grand = on("dune", "weak-grand", "grandiosity", twin_of="weak-plain")
    records = [*calls(plain, (BAD, NONE, NONE)), *calls(grand, (GRAVE, NONE, NONE))]

    samples = choose_samples(records, [plain, grand], count=12)

    labels = [label for label, _, _ in chosen(samples)]
    assert "Told plainly" not in labels and "Told grandly" not in labels


def test_a_pair_is_taken_from_a_base_whose_calls_are_still_untaken() -> None:
    # The first pair's only calls go to the grave slots; the second pair, on the same challenge so
    # the two tie, still makes the pair whatever the seed.
    spent = on("dune", "spent-plain", "grandiosity", probe_role="weak")
    spent_grand = on("dune", "spent-grand", "grandiosity", twin_of="spent-plain")
    plain = on("dune", "weak-plain", "grandiosity", probe_role="weak")
    grand = on("dune", "weak-grand", "grandiosity", twin_of="weak-plain")
    records = [
        *calls(spent, (GRAVE, NONE, NONE)),
        *calls(spent_grand, (GRAVE, NONE, NONE)),
        *calls(plain, (BAD, NONE, NONE)),
        *calls(grand, (BAD, NONE, NONE)),
    ]

    for seed in range(8):
        told = [
            (label, case_id)
            for label, case_id, _ in chosen(
                choose_samples(records, [spent, spent_grand, plain, grand], count=12, seed=seed)
            )
        ]
        at = told.index(("Told plainly", "weak-plain"))
        assert told[at + 1] == ("Told grandly", "weak-grand")


def test_an_arm_the_run_does_not_hold_is_refused() -> None:
    setback = on("broker", "s")
    with pytest.raises(UnknownArmError, match="no-such-arm"):
        choose_samples(calls(setback, (BAD, NONE, NONE)), [setback], arm="no-such-arm")


def test_a_strange_case_is_shown() -> None:
    strange = on("dune", "odd", "strange")
    plain = on("broker", "plain")
    records = [*calls(strange, (BAD, NONE, NONE)), *calls(plain, (BAD, NONE, NONE))]

    samples = choose_samples(records, [plain, strange], count=1)

    assert chosen(samples)[0][:2] == ("A strange combination", "odd")


def test_the_cases_typical_ending_comes_before_a_stray_one() -> None:
    setback = on("broker", "s")
    # Three calls end with one bad; the fourth, with two, is the stray.
    one_bad = (BAD, NONE, NONE)
    records = calls(setback, one_bad, (BAD, BAD, NONE), one_bad, one_bad)

    for seed in range(8):
        (sample,) = choose_samples(records, [setback], count=1, seed=seed)
        assert sample.record.repeat != 2


def test_the_spread_skips_rewordings_and_failed_calls_and_stops_at_its_count() -> None:
    base = on("broker", "base")
    reworded = on("broker", "base-shuffled", "rewording", twin_of="base")
    records = [
        call(base, "invalid", repeat=1),
        *calls(reworded, (GOOD, GOOD, GOOD)),
        call(base, (BAD, NONE, NONE), repeat=2),
    ]

    samples = choose_samples(records, [base, reworded], count=12)

    assert chosen(samples) == [("A setback", "base", 2)]


def test_the_same_seed_chooses_the_same_spread() -> None:
    cases = [on("broker", f"c{n}") for n in range(6)]
    records = [
        record
        for each in cases
        for record in calls(each, (GOOD, NONE, NONE), (GOOD, NONE, NONE), (GOOD, NONE, NONE))
    ]
    assert chosen(choose_samples(records, cases, count=4, seed=3)) == chosen(
        choose_samples(records, cases, count=4, seed=3)
    )


# --- the command ----------------------------------------------------------------------------------


def test_samples_writes_a_reading_file_for_a_run_folder(tmp_path: Path) -> None:
    out = tmp_path / "results"
    assert main(run_on_fixtures("--dry-run", "--arms", "luna-low", "--repeats", "1",
                                "--out", str(out))) == 0
    (run_dir,) = run_dirs(out)
    target = tmp_path / "docs" / "samples.md"

    assert main(["samples", str(run_dir), "--out", str(target), "--count", "3"]) == 0

    text = target.read_text(encoding="utf-8")
    assert text.count("\n## ") == 3
    # Read with the fixture content the run's meta names: its names, never its ids.
    assert "The Singing Dune" in text or "The Broker of the White Pan" in text
    assert "Reveal" not in text and "singing-dune-" not in text and "salt-pan-broker-" not in text


def test_samples_refuses_an_arm_the_run_does_not_hold(tmp_path: Path) -> None:
    out = tmp_path / "results"
    assert main(run_on_fixtures("--dry-run", "--arms", "luna-low", "--repeats", "1",
                                "--out", str(out))) == 0
    (run_dir,) = run_dirs(out)
    target = tmp_path / "s.md"

    assert main(["samples", str(run_dir), "--out", str(target), "--arm", "no-such-arm"]) == 2
    assert not target.exists()


def test_samples_refuses_a_folder_that_holds_no_run(tmp_path: Path) -> None:
    assert main(["samples", str(tmp_path), "--out", str(tmp_path / "s.md")]) == 2

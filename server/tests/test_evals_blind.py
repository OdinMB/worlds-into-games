"""The blind prose comparison: each pair sets two arms' modal episodes (`evals.modal`) of one scored
case side by side, every arm pairing of a case once, case by case in seeded order and around again
until the count is reached; the seed fixes which side is A; the pages never name an arm or a
model, and the key maps each side back; the owner's filled ratings are tallied per arm, and a
rating that names no pair or is malformed is refused with a clear message.

Records are made by hand. Each episode carries a marker in its epilogue naming its call by the
arm's place in the registry, so a test can tell which episode a page shows without the page ever
holding an arm's name."""

import csv
import json
import random
import re
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import pytest

from tests.arbiter_support import fixture_content
from tests.evals_support import BAD, GOOD, NONE, Kinds, Outcome, call, case, every, expecting
from worlds_into_games.evals.arms import ARMS
from worlds_into_games.evals.blind import (
    RATING_COLUMNS,
    BlindRatingError,
    export_blind_pairs,
    score_blind_ratings,
)
from worlds_into_games.evals.cases import EvalCase, build_encounter
from worlds_into_games.evals.fake_episode import write_episode
from worlds_into_games.evals.fake_model import FAKE_MODEL_NAME
from worlds_into_games.evals.records import CallRecord

FIRST, SECOND = case("first"), case("second")
REWORDED = case("first-shuffled", "rewording", twin_of="first")
# The modal kinds of each arm's calls in `run_records`, and another outcome one call gives: a loss
# the modal kinds lack, which no slack in the gains covers.
MODAL, OTHER = every(GOOD), (GOOD, BAD, GOOD)


def marker_of(arm: str, case_id: str, repeat: int) -> str:
    """The text that marks one call's episode, naming its arm only by its place in the registry."""
    return f"<<{list(ARMS).index(arm)}/{case_id}/{repeat}>>"


def episode(of: EvalCase, kinds: Kinds, marker: str) -> dict[str, Any]:
    expect = expecting(*([kind] for kind in kinds))
    data = write_episode(
        build_encounter(of, fixture_content()), expect, random.Random(marker)
    ).model_dump(mode="json")
    data["aftermath"]["epilogue"] = f"The road goes on {marker}."
    return data


def arm_calls(arm: str, of: EvalCase, *outcomes: Outcome) -> list[CallRecord]:
    """One call of `arm` per outcome on `of`, on the arm's own model; each ok call holds an
    episode ending its turns with its kinds, marked."""
    model = ARMS[arm].model
    records: list[CallRecord] = []
    for repeat, outcome in enumerate(outcomes, start=1):
        record = call(of, outcome, arm=arm, role=ARMS[arm].role, repeat=repeat)
        update: dict[str, Any] = {"model": model, "called_model": model}
        if isinstance(outcome, tuple):
            update["episode"] = episode(of, outcome, marker_of(arm, of.id, repeat))
        records.append(record.model_copy(update=update))
    return records


def run_records(arms: Sequence[str], cases: Sequence[EvalCase]) -> list[CallRecord]:
    """Each arm on each case: two ok calls with the modal kinds, one ok call with others, a
    failure."""
    return [
        record
        for arm in arms
        for of in cases
        for record in arm_calls(arm, of, MODAL, OTHER, MODAL, "invalid")
    ]


def export(
    run_dir: Path, records: list[CallRecord], cases: Sequence[EvalCase], *, pairs: int = 40,
    seed: int = 0,
) -> Path:
    return export_blind_pairs(run_dir, records, cases, fixture_content(), pairs=pairs, seed=seed)


def key_of(blind: Path) -> list[dict[str, Any]]:
    return json.loads((blind / "key.json").read_text(encoding="utf-8"))["pairs"]


def pairing(pair: dict[str, Any]) -> tuple[str, frozenset[str]]:
    return pair["case"], frozenset((pair["a"]["arm"], pair["b"]["arm"]))


THREE_ARMS = ["luna-low", "luna-high", "sol-medium"]


# --- choosing the pairs ---------------------------------------------------------------------------


def test_each_pair_sets_two_arms_modal_episodes_of_one_scored_case_side_by_side(
    tmp_path: Path,
) -> None:
    cases = [FIRST, SECOND, REWORDED]
    records = run_records(THREE_ARMS, cases)
    blind = export(tmp_path, records, cases, pairs=6)

    pairs = key_of(blind)
    assert len(pairs) == 6
    made = {(r.arm, r.case, r.repeat): r for r in records}
    for pair in pairs:
        assert pair["a"]["arm"] != pair["b"]["arm"]
        # A rewording only checks its base's kinds; it is never set against another arm.
        assert pair["case"] in {"first", "second"}
        for side in (pair["a"], pair["b"]):
            shown = made[(side["arm"], pair["case"], side["repeat"])]
            # Only a modal episode is shown.
            assert (shown.status, shown.kinds) == ("ok", MODAL)
            assert side["model"] == ARMS[side["arm"]].model
    assert len({pairing(pair) for pair in pairs}) == 6
    # The page shows exactly the episodes the key names, and no other.
    page = (blind / "pairs.md").read_text(encoding="utf-8")
    shown_markers = {
        marker_of(side["arm"], pair["case"], side["repeat"])
        for pair in pairs
        for side in (pair["a"], pair["b"])
    }
    every_marker = {marker_of(r.arm, r.case, r.repeat) for r in records if r.episode is not None}
    assert {marker for marker in every_marker if marker in page} == shown_markers


def test_the_pairs_go_round_the_cases_until_the_count_and_never_repeat_a_pairing(
    tmp_path: Path,
) -> None:
    records = run_records(THREE_ARMS, [FIRST, SECOND])

    three = key_of(export(tmp_path / "three", records, [FIRST, SECOND], pairs=3))
    assert len(three) == 3
    # Every case gets a pair before any case gets a second.
    assert {pair["case"] for pair in three[:2]} == {"first", "second"}

    # Three arms give three pairings per case: six in all, however many are asked for.
    many = key_of(export(tmp_path / "many", records, [FIRST, SECOND], pairs=40))
    assert len(many) == 6
    assert len({pairing(pair) for pair in many}) == 6


def test_a_case_without_two_arms_holding_a_modal_episode_gives_no_pair(tmp_path: Path) -> None:
    records = (
        arm_calls("luna-low", FIRST, MODAL, MODAL)
        # A tied turn leaves luna-high without a modal episode on the first case.
        + arm_calls("luna-high", FIRST, MODAL, OTHER)
        + arm_calls("luna-low", SECOND, OTHER)
        + arm_calls("luna-high", SECOND, every(NONE), every(NONE))
    )
    pairs = key_of(export(tmp_path, records, [FIRST, SECOND], pairs=10))
    assert [pair["case"] for pair in pairs] == ["second"]


# --- the seed and the key -------------------------------------------------------------------------


def test_the_seed_fixes_which_side_is_a_and_the_key_maps_each_side_back(tmp_path: Path) -> None:
    records = run_records(THREE_ARMS, [FIRST, SECOND])

    once = export(tmp_path / "once", records, [FIRST, SECOND], seed=5)
    again = export(tmp_path / "again", records, [FIRST, SECOND], seed=5)
    for name in ("key.json", "pairs.md"):
        assert (once / name).read_bytes() == (again / name).read_bytes()

    oriented = {
        (pair["case"], pair["a"]["arm"], pair["b"]["arm"])
        for seed in range(12)
        for pair in key_of(export(tmp_path / f"seed-{seed}", records, [FIRST, SECOND], seed=seed))
    }
    # Over a few seeds, some pairing is shown both ways round.
    assert any((case_id, b, a) in oriented for case_id, a, b in oriented)

    page = (once / "pairs.md").read_text(encoding="utf-8")
    pairs = key_of(once)
    starts = [page.index(pair["pair"]) for pair in pairs] + [len(page)]
    for number, pair in enumerate(pairs):
        section = page[starts[number] : starts[number + 1]]
        a = marker_of(pair["a"]["arm"], pair["case"], pair["a"]["repeat"])
        b = marker_of(pair["b"]["arm"], pair["case"], pair["b"]["repeat"])
        assert a in section and b in section
        assert section.index(a) < section.index(b)


def test_the_pages_never_name_an_arm_or_a_model(tmp_path: Path) -> None:
    records = run_records(list(ARMS), [FIRST])
    blind = export(tmp_path, records, [FIRST])

    pairs = key_of(blind)
    # Every arm of the live registry is in some pair, so the pages had each name to give away.
    assert {side["arm"] for pair in pairs for side in (pair["a"], pair["b"])} == set(ARMS)
    shown = (blind / "pairs.md").read_text(encoding="utf-8") + (
        blind / "ratings.csv"
    ).read_text(encoding="utf-8")
    for arm in ARMS.values():
        assert arm.name not in shown
        assert arm.model not in shown
    assert FAKE_MODEL_NAME not in shown


# --- the owner's ratings --------------------------------------------------------------------------


def fill(
    blind: Path, rows: list[dict[str, str]], *, delimiter: str = ",", bom: bool = False
) -> None:
    """The owner's filled sheet; a spreadsheet may save it with semicolons and a byte-order mark."""
    encoding = "utf-8-sig" if bom else "utf-8"
    with (blind / "ratings.csv").open("w", encoding=encoding, newline="") as sheet:
        columns: list[str] = list(RATING_COLUMNS)
        writer = csv.DictWriter(sheet, fieldnames=columns, delimiter=delimiter)
        writer.writeheader()
        writer.writerows(rows)


def rating(
    pair: str, better: str, enjoy_a: str, enjoy_b: str, seen_a: str = "", seen_b: str = ""
) -> dict[str, str]:
    cells = (pair, better, enjoy_a, enjoy_b, seen_a, seen_b)
    return dict(zip(RATING_COLUMNS, cells, strict=True))


def numbers_on_line(text: str, word: str) -> list[float]:
    (line,) = [line for line in text.splitlines() if word in line]
    return [float(n) for n in re.findall(r"\d+(?:\.\d+)?", line)]


def prefer_luna_high(pairs: list[dict[str, Any]]) -> list[dict[str, str]]:
    """The owner prefers luna-high wherever it is, rates it 5 and its rival 2, and sees only its
    decisive piece on screen; a pair without it is left unrated."""
    rows = []
    for pair in pairs:
        if pair["a"]["arm"] == "luna-high":
            rows.append(rating(pair["pair"], "A", "5", "2", "yes", "no"))
        elif pair["b"]["arm"] == "luna-high":
            rows.append(rating(pair["pair"], "b", "2", "5", "No", "YES"))
        else:
            rows.append(rating(pair["pair"], "", "", ""))
    return rows


@pytest.mark.parametrize(
    ("delimiter", "bom"), [(",", False), (";", True)], ids=["plain", "spreadsheet-semicolons"]
)
def test_filled_ratings_give_each_arm_its_win_rate_and_mean_rating(
    tmp_path: Path, delimiter: str, bom: bool
) -> None:
    blind = export(tmp_path, run_records(THREE_ARMS, [FIRST, SECOND]), [FIRST, SECOND], pairs=6)
    fill(blind, prefer_luna_high(key_of(blind)), delimiter=delimiter, bom=bom)

    results = score_blind_ratings(tmp_path).read_text(encoding="utf-8")

    # luna-high met each rival on each case: rated 4 times, won 4 (100%), rated 5, seen 4 of 4.
    high = numbers_on_line(results, "luna-high")
    assert {4.0, 100.0, 5.0} <= set(high)
    # Its rivals were rated twice each against it, won none (0%), rated 2, seen 0 of 2.
    for rival in ("luna-low", "sol-medium"):
        assert {2.0, 0.0} <= set(numbers_on_line(results, rival))
        assert 4.0 not in numbers_on_line(results, rival)


def test_an_unrated_sheet_is_tallied_as_nothing_rated(tmp_path: Path) -> None:
    blind = export(tmp_path, run_records(["luna-low", "luna-high"], [FIRST]), [FIRST])
    assert key_of(blind)
    # The exported sheet, untouched: every pair listed, nothing rated, so every count is 0.
    results = score_blind_ratings(tmp_path).read_text(encoding="utf-8")
    for arm in ("luna-low", "luna-high"):
        assert set(numbers_on_line(results, arm)) <= {0.0}


@pytest.mark.parametrize(
    ("better", "enjoy_a", "seen_a", "named"),
    [
        ("C", "3", "", "C"),
        ("A", "6", "", "6"),
        ("A", "three", "", "three"),
        ("A", "3", "maybe", "maybe"),
        ("", "3", "", "better"),
    ],
    ids=["no-such-side", "rating-above-5", "rating-not-a-number", "not-yes-or-no", "no-choice"],
)
def test_a_malformed_rating_is_refused_naming_its_value(
    tmp_path: Path, better: str, enjoy_a: str, seen_a: str, named: str
) -> None:
    blind = export(tmp_path, run_records(["luna-low", "luna-high"], [FIRST]), [FIRST])
    (pair,) = key_of(blind)
    fill(blind, [rating(pair["pair"], better, enjoy_a, "3", seen_a)])
    with pytest.raises(BlindRatingError, match=re.escape(named)):
        score_blind_ratings(tmp_path)


def test_a_rating_of_a_pair_the_key_does_not_hold_is_refused(tmp_path: Path) -> None:
    blind = export(tmp_path, run_records(["luna-low", "luna-high"], [FIRST]), [FIRST])
    (pair,) = key_of(blind)
    fill(blind, [rating(pair["pair"], "A", "3", "3"), rating("P99", "A", "3", "3")])
    with pytest.raises(BlindRatingError, match="P99"):
        score_blind_ratings(tmp_path)

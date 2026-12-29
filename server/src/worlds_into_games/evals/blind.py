"""The blind prose comparison (gate 7): pairs of two arms' episodes on one case for the owner to
read without knowing which arm wrote which, and the tally of his ratings.

`export_blind_pairs` takes, for every arm and scored case, the one modal episode `evals.modal`
chooses by seed, an ok call whose picks have the arm's modal kinds over the encounter, in any
order (the episode the grader saw, for the same seed). It walks the scored cases in seeded random
order, taking for each an arm pairing not yet used on that case, and goes round again until it has
the pairs asked for or no case has a pairing left. Which episode is A is random by seed. It writes
`blind/`:

- `pairs.md`: each pair's scene, then A's and B's pages, pictures as their descriptions; it never
  names an arm or a model, nor the case;
- `key.json`: the case, and each side's arm, model and repeat; not to be opened before rating;
- `ratings.csv`: one row per pair for the owner: `better` (A or B), `enjoy_a` and `enjoy_b`
  ("would I enjoy watching this", 1-5), and `decisive_on_screen_a` and `_b` (yes, no, or blank
  when the episode names no decisive piece).

`score_blind_ratings` reads the filled sheet with the key and writes `blind/results.md`: per arm,
the pairs rated, wins, win rate, mean rating, and how often its decisive piece was on screen. A
row left blank is not rated. A row naming a pair the key does not hold, or with a malformed
rating, refuses the whole sheet with every problem listed. A sheet a spreadsheet saved with
semicolons or a byte-order mark reads as well.
"""

import csv
import io
import json
import random
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from itertools import combinations
from pathlib import Path
from statistics import fmean
from typing import Any, Literal

from loguru import logger

from worlds_into_games.content.library import Content
from worlds_into_games.evals.arms import in_registry_order
from worlds_into_games.evals.cases import EvalCase, build_encounter
from worlds_into_games.evals.modal import ModalEpisode, modal_episodes
from worlds_into_games.evals.pages import episode_pages, scene
from worlds_into_games.evals.records import CallRecord

__all__ = [
    "BLIND_DIR",
    "DEFAULT_PAIRS",
    "KEY_FILE",
    "PAIRS_FILE",
    "RATINGS_FILE",
    "RATING_COLUMNS",
    "RESULTS_FILE",
    "BlindRatingError",
    "export_blind_pairs",
    "score_blind_ratings",
]

BLIND_DIR = "blind"
PAIRS_FILE = "pairs.md"
KEY_FILE = "key.json"
RATINGS_FILE = "ratings.csv"
RESULTS_FILE = "results.md"
DEFAULT_PAIRS = 40

RATING_COLUMNS = (
    "pair", "better", "enjoy_a", "enjoy_b", "decisive_on_screen_a", "decisive_on_screen_b",
)
_LOWEST, _HIGHEST = 1, 5

Side = Literal["a", "b"]
_SIDES: tuple[Side, Side] = ("a", "b")


# --- the export -----------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Pair:
    id: str
    case: EvalCase
    a: ModalEpisode
    b: ModalEpisode


def export_blind_pairs(
    run_dir: Path,
    records: Sequence[CallRecord],
    cases: Sequence[EvalCase],
    content: Content,
    *,
    pairs: int = DEFAULT_PAIRS,
    seed: int = 0,
) -> Path:
    """Write up to `pairs` blind pairs of the run `records` hold into `run_dir/blind/`, chosen and
    ordered by `seed`; return that folder."""
    episodes = modal_episodes(records, cases, seed=seed).episodes
    chosen = _choose(episodes, cases, pairs, random.Random(f"blind/{seed}"))
    blind = run_dir / BLIND_DIR
    blind.mkdir(parents=True, exist_ok=True)
    (blind / PAIRS_FILE).write_text(_pages(chosen, content), encoding="utf-8")
    (blind / KEY_FILE).write_text(json.dumps(_key(chosen, seed), indent=2) + "\n", encoding="utf-8")
    with (blind / RATINGS_FILE).open("w", encoding="utf-8", newline="") as sheet:
        writer = csv.writer(sheet)
        writer.writerow(RATING_COLUMNS)
        writer.writerows([pair.id, *([""] * (len(RATING_COLUMNS) - 1))] for pair in chosen)
    logger.info("Blind export: {} pair(s) in {}", len(chosen), blind)
    return blind


def _choose(
    episodes: Sequence[ModalEpisode], cases: Sequence[EvalCase], count: int, rng: random.Random
) -> list[_Pair]:
    """Round after round over the cases in a seeded order, one unused arm pairing per case per
    round, until `count` pairs or none is left; each pair's sides in seeded order."""
    by_case: dict[str, list[ModalEpisode]] = {}
    for episode in episodes:
        by_case.setdefault(episode.case.id, []).append(episode)
    order = [case.id for case in cases if len(by_case.get(case.id, [])) >= 2]
    rng.shuffle(order)
    unused = {case_id: list(combinations(by_case[case_id], 2)) for case_id in order}
    chosen: list[_Pair] = []
    while len(chosen) < count and any(unused.values()):
        for case_id in order:
            left = unused[case_id]
            if len(chosen) == count or not left:
                continue
            first, second = left.pop(rng.randrange(len(left)))
            if rng.random() < 0.5:
                first, second = second, first
            chosen.append(_Pair(id=f"P{len(chosen) + 1:02d}", case=first.case, a=first, b=second))
    return chosen


def _key(chosen: Sequence[_Pair], seed: int) -> dict[str, Any]:
    def side(episode: ModalEpisode) -> dict[str, Any]:
        return {"arm": episode.arm, "model": episode.record.model, "repeat": episode.record.repeat}

    return {
        "seed": seed,
        "pairs": [
            {"pair": pair.id, "case": pair.case.id, "a": side(pair.a), "b": side(pair.b)}
            for pair in chosen
        ],
    }


def _pages(chosen: Sequence[_Pair], content: Content) -> str:
    """The pages the owner reads: never an arm's or a model's name, nor the case's id."""
    lines = [
        "# Blind pairs",
        "",
        f"Each pair is two tellings of the same encounter. Rate them in {RATINGS_FILE}, one row "
        "per pair: `better` (A or B), `enjoy_a` and `enjoy_b` (would I enjoy watching this, "
        f"{_LOWEST}-{_HIGHEST}), and `decisive_on_screen_a` and `_b` (yes or no: is the piece the "
        "reveal names as decisive on screen in the story; blank if it names none). "
        f"{KEY_FILE} says who wrote which; open it only after rating.",
    ]
    if not chosen:
        lines += ["", "No pairs: no scored case has modal episodes from two arms."]
    encounters = {pair.case.id: build_encounter(pair.case, content) for pair in chosen}
    for pair in chosen:
        encounter = encounters[pair.case.id]
        lines += ["", "---", "", f"## Pair {pair.id}", "", *scene(encounter)]
        for label, side in (("A", pair.a), ("B", pair.b)):
            lines += ["", f"### {pair.id} {label}", ""]
            lines += episode_pages(side.record.episode or {}, encounter)
    return "\n".join(lines) + "\n"


# --- the tally ------------------------------------------------------------------------------------


class BlindRatingError(ValueError):
    """A ratings sheet that cannot be tallied, with every problem found in it."""

    def __init__(self, problems: Sequence[str]) -> None:
        self.problems = tuple(problems)
        listed = "\n".join(f"  {problem}" for problem in self.problems)
        super().__init__(f"{len(self.problems)} problem(s) in {RATINGS_FILE}:\n{listed}")


@dataclass(frozen=True)
class _Rating:
    pair: str
    better: Side
    enjoy: Mapping[Side, int]
    # Whether each side's decisive piece was on screen; None when left blank.
    on_screen: Mapping[Side, bool | None]


def score_blind_ratings(run_dir: Path) -> Path:
    """Tally the filled `blind/ratings.csv` of `run_dir` with its key into `blind/results.md`, and
    return its path; `BlindRatingError` listing every problem in the sheet."""
    blind = run_dir / BLIND_DIR
    pairs: dict[str, dict[Side, str]] = {
        pair["pair"]: {side: pair[side]["arm"] for side in _SIDES}
        for pair in json.loads((blind / KEY_FILE).read_text(encoding="utf-8"))["pairs"]
    }
    ratings = _read_ratings(blind / RATINGS_FILE, pairs)
    path = blind / RESULTS_FILE
    path.write_text(_results(pairs, ratings), encoding="utf-8")
    return path


def _read_ratings(path: Path, pairs: Mapping[str, object]) -> list[_Rating]:
    text = path.read_text(encoding="utf-8-sig")
    first = text.splitlines()[0] if text.strip() else ""
    delimiter = ";" if ";" in first and "," not in first else ","
    rows = list(csv.reader(io.StringIO(text), delimiter=delimiter))
    header = [cell.strip().lower() for cell in rows[0]] if rows else []
    missing = [column for column in RATING_COLUMNS if column not in header]
    if missing:
        raise BlindRatingError([f"the header lacks the column(s) {', '.join(missing)}"])
    index = {column: header.index(column) for column in RATING_COLUMNS}
    problems: list[str] = []
    ratings: list[_Rating] = []
    seen: set[str] = set()
    for number, row in enumerate(rows[1:], start=2):
        cells = {
            column: row[place].strip() if place < len(row) else ""
            for column, place in index.items()
        }
        if not any(cells.values()):
            continue
        pair = cells["pair"]
        if pair not in pairs:
            problems.append(f"line {number}: no pair {pair!r} in {KEY_FILE}")
            continue
        if pair in seen:
            problems.append(f"line {number}: pair {pair} is rated twice")
            continue
        seen.add(pair)
        if not any(value for column, value in cells.items() if column != "pair"):
            continue
        rating = _rating(pair, cells, f"line {number}", problems)
        if rating is not None:
            ratings.append(rating)
    if problems:
        raise BlindRatingError(problems)
    return ratings


def _rating(pair: str, cells: Mapping[str, str], where: str, problems: list[str]) -> _Rating | None:
    """The row's rating, or None after adding a problem for each malformed cell."""
    found: list[str] = []
    better = cells["better"].lower()
    if better not in _SIDES:
        found.append(f"{where}, better: {cells['better']!r} is not A or B")
    enjoy: dict[Side, int] = {}
    on_screen: dict[Side, bool | None] = {}
    for side in _SIDES:
        value = cells[f"enjoy_{side}"]
        if value.isdigit() and _LOWEST <= int(value) <= _HIGHEST:
            enjoy[side] = int(value)
        else:
            found.append(
                f"{where}, enjoy_{side}: {value!r} is not a rating from {_LOWEST} to {_HIGHEST}"
            )
        seen = cells[f"decisive_on_screen_{side}"].lower()
        if seen in ("yes", "no", ""):
            on_screen[side] = None if not seen else seen == "yes"
        else:
            found.append(
                f"{where}, decisive_on_screen_{side}: {cells[f'decisive_on_screen_{side}']!r} "
                f"is not yes, no or blank"
            )
    problems += found
    if found:
        return None
    return _Rating(
        pair=pair, better="a" if better == "a" else "b", enjoy=enjoy, on_screen=on_screen
    )


def _results(pairs: Mapping[str, Mapping[Side, str]], ratings: Sequence[_Rating]) -> str:
    arms = in_registry_order(sorted({arm for sides in pairs.values() for arm in sides.values()}))
    lines = [
        "# Blind ratings",
        "",
        f"{len(ratings)} of {len(pairs)} pair(s) rated.",
        "",
        "| Arm | Pairs rated | Wins | Win rate | Mean rating (would I enjoy watching this) "
        "| Decisive piece on screen |",
        "|---|---|---|---|---|---|",
    ]
    for arm in arms:
        # Every side this arm took in a rated pair.
        sides: list[tuple[_Rating, Side]] = [
            (r, side) for r in ratings for side in _SIDES if pairs[r.pair][side] == arm
        ]
        wins = sum(r.better == side for r, side in sides)
        answered = [r.on_screen[side] for r, side in sides if r.on_screen[side] is not None]
        rate = f"{wins / len(sides):.0%}" if sides else "n/a"
        mean = f"{fmean(r.enjoy[side] for r, side in sides):.2f}" if sides else "n/a"
        lines.append(
            f"| {arm} | {len(sides)} | {wins} | {rate} | {mean} "
            f"| {sum(bool(seen) for seen in answered)} of {len(answered)} |"
        )
    return "\n".join(lines) + "\n"

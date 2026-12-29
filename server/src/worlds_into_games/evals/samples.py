"""Sample episodes for the owner to read as a player would, from a run folder: a spread of the
run's episodes by how they end, each told as the storybook tells it.

`player_pages` renders one episode as the player sees it: the threshold and what the crew believe
going in, who stepped forward with what (`evals.pages.scene`), each turn's beats as lines under
their actor's name, the aftermath and its debrief, and what the crew gained and lost in the list
entries' own words, as the game's aftermath list has it (the kept picks and the items spent on the
ask), with a member the game lost. It never shows an id, a kind word or the judgement behind the
story: no reveal page, no pieces, no fired costs, no pictures. Read from a recorded episode's JSON
(`records.CallRecord.episode`), which outlives schema changes.

`choose_samples` takes one arm's ok calls on the scored cases and fills a spread, slot by slot: a
triumph (three gains, no loss), a mixed ending (a gain and a loss), two grave turns, a grandiosity
pair told plainly and then grandly from one base, a strange combination, a success (a gain, no
loss), two setbacks (a loss, no gain), then any others up to the count. Within a slot it prefers a
challenge not yet shown, then a case not yet shown, then an episode that ends as its case
typically does (`evals.outcomes`), and picks among the equals by seed. A slot nothing fits is left
out. The spread is listed in reading order, best ending first.

`write_samples` reads a run folder with the content and cases its run used and writes the reading
file; `python -m worlds_into_games.evals samples` runs it.
"""

import random
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from worlds_into_games.arbiter.encounter import Encounter
from worlds_into_games.content.library import Content
from worlds_into_games.evals.cases import EvalCase, build_encounter
from worlds_into_games.evals.measured import read_records
from worlds_into_games.evals.modal import group_calls
from worlds_into_games.evals.outcomes import OutcomeModal, outcome_modal
from worlds_into_games.evals.pages import json_list, piece_names, scene
from worlds_into_games.evals.picks import PickKind
from worlds_into_games.evals.records import CALLS_FILE, CallRecord
from worlds_into_games.evals.run_folder import run_inputs

__all__ = [
    "DEFAULT_SAMPLES",
    "Sample",
    "UnknownArmError",
    "choose_samples",
    "player_pages",
    "write_samples",
]

DEFAULT_SAMPLES = 12

# An episode as a call record keeps it.
_Json = Mapping[str, Any]

Ending = Literal["triumph", "success", "mixed", "setback", "grave", "quiet"]

_ENDING_LABELS: dict[Ending, str] = {
    "triumph": "A triumph",
    "success": "A success",
    "mixed": "Mixed",
    "setback": "A setback",
    "grave": "A grave turn",
    "quiet": "Nothing gained or lost",
}
_STRANGE = "A strange combination"
_PLAIN, _GRAND = "Told plainly", "Told grandly"

# The reading order of the labels: best ending first, the pair together.
_READING_ORDER = (
    "A triumph", "A success", "Mixed", "Nothing gained or lost", "A setback", "A grave turn",
    _STRANGE, _PLAIN, _GRAND,
)

# The spread's slots in the order they are filled, rarest first, so they get first pick of the
# challenges: an ending, the grandiosity pair, or a strange case.
_PAIR, _STRANGE_SLOT = "pair", "strange"
_SPREAD: tuple[Ending | Literal["pair", "strange"], ...] = (
    "triumph", "mixed", "grave", "grave", _PAIR, _STRANGE_SLOT, "success", "setback", "setback",
)


def ending(kinds: Sequence[PickKind]) -> Ending:
    """How a call ended the encounter, by its kept picks' kinds."""
    goods = sum(kind is PickKind.good for kind in kinds)
    bads = sum(kind is PickKind.bad for kind in kinds)
    if PickKind.grave in kinds:
        return "grave"
    if bads:
        return "mixed" if goods else "setback"
    if goods == len(kinds):
        return "triumph"
    return "success" if goods else "quiet"


class UnknownArmError(LookupError):
    """An arm the run folder holds no calls of."""


@dataclass(frozen=True)
class Sample:
    """One episode in the spread, with the label the reading file gives it."""

    label: str
    case: EvalCase
    record: CallRecord


# --- the spread -----------------------------------------------------------------------------------


@dataclass(frozen=True)
class _Candidate:
    case: EvalCase
    record: CallRecord
    typical: bool

    @property
    def challenge(self) -> str:
        return self.case.setup.challenge

    @property
    def ending(self) -> Ending:
        assert self.record.kinds is not None
        return ending(self.record.kinds)


def choose_samples(
    records: Sequence[CallRecord],
    cases: Sequence[EvalCase],
    *,
    count: int = DEFAULT_SAMPLES,
    seed: int = 0,
    arm: str | None = None,
) -> list[Sample]:
    """Up to `count` of `arm`'s ok episodes on the scored cases (the run's first arm by default),
    spread by how they end, in reading order; `UnknownArmError` for an arm `records` hold no
    call of."""
    groups = group_calls(records)
    if arm is not None and arm not in groups:
        held = ", ".join(groups) or "none"
        raise UnknownArmError(f"the run holds no calls of arm {arm!r} (its arms: {held})")
    calls = groups[arm] if arm is not None else next(iter(groups.values()), {})
    candidates = _candidates(calls, cases)
    rng = random.Random(f"samples/{seed}")
    chosen: list[Sample] = []

    def take(label: str, fits: Callable[[_Candidate], bool]) -> bool:
        pick = _best(candidates, chosen, fits, rng)
        if pick is not None:
            chosen.append(Sample(label=label, case=pick.case, record=pick.record))
        return pick is not None

    for slot in _SPREAD:
        if len(chosen) >= count:
            break
        if slot == _PAIR:
            if count - len(chosen) >= 2:
                _take_pair(candidates, cases, chosen, rng)
        elif slot == _STRANGE_SLOT:
            take(_STRANGE, lambda c: c.case.category == "strange")
        else:
            take(_ENDING_LABELS[slot], lambda c, slot=slot: c.ending == slot)
    while len(chosen) < count:
        pick = _best(candidates, chosen, lambda _: True, rng)
        if pick is None:
            break
        chosen.append(Sample(label=_ENDING_LABELS[pick.ending], case=pick.case, record=pick.record))
    return sorted(chosen, key=lambda sample: _READING_ORDER.index(sample.label))


def _candidates(
    calls: Mapping[str, Sequence[CallRecord]], cases: Sequence[EvalCase]
) -> list[_Candidate]:
    """Every ok call on a scored case, in case order and then repeat order, marked typical when it
    ends as its case typically does."""
    found: list[_Candidate] = []
    for each in cases:
        if not each.scored:
            continue
        ok = sorted(
            (r for r in calls.get(each.id, []) if r.status == "ok" and r.kinds is not None),
            key=lambda r: r.repeat,
        )
        modal: OutcomeModal = outcome_modal([r.kinds for r in ok if r.kinds is not None])
        found += [
            _Candidate(case=each, record=r, typical=modal.typical_of(r.kinds or ())) for r in ok
        ]
    return found


def _best(
    candidates: Sequence[_Candidate],
    chosen: Sequence[Sample],
    fits: Callable[[_Candidate], bool],
    rng: random.Random,
) -> _Candidate | None:
    """The fitting candidate not yet chosen whose challenge, then case, is least shown, typical
    first; among equals, one by `rng`. None when nothing fits."""
    shown_challenges = {sample.case.setup.challenge for sample in chosen}
    shown_cases = {sample.case.id for sample in chosen}
    taken = {(sample.case.id, sample.record.repeat) for sample in chosen}
    fitting = [
        c for c in candidates if (c.case.id, c.record.repeat) not in taken and fits(c)
    ]
    if not fitting:
        return None

    def rank(c: _Candidate) -> tuple[bool, bool, bool]:
        return c.challenge in shown_challenges, c.case.id in shown_cases, not c.typical

    best = min(rank(c) for c in fitting)
    return rng.choice([c for c in fitting if rank(c) == best])


def _take_pair(
    candidates: Sequence[_Candidate],
    cases: Sequence[EvalCase],
    chosen: list[Sample],
    rng: random.Random,
) -> None:
    """A grandiosity base and its grand twin, both with an ok call no earlier slot took, its
    challenge least shown first; each side's episode typical first. Both sides or neither."""
    taken = {(sample.case.id, sample.record.repeat) for sample in chosen}
    untaken = {c.case.id for c in candidates if (c.case.id, c.record.repeat) not in taken}
    shown = {sample.case.setup.challenge for sample in chosen}
    pairs = [
        (base, twin)
        for base in cases
        if base.category == "grandiosity" and base.twin_of is None and base.id in untaken
        for twin in cases
        if twin.twin_of == base.id and twin.id in untaken
    ]
    if not pairs:
        return
    best = min(base.setup.challenge in shown for base, _ in pairs)
    base, twin = rng.choice([pair for pair in pairs if (pair[0].setup.challenge in shown) == best])
    picks = [
        (label, _best(candidates, chosen, lambda c, side=side: c.case.id == side.id, rng))
        for label, side in ((_PLAIN, base), (_GRAND, twin))
    ]
    chosen += [
        Sample(label=label, case=pick.case, record=pick.record)
        for label, pick in picks
        if pick is not None
    ]


# --- one episode as the player reads it -----------------------------------------------------------


def player_pages(
    episode: _Json, encounter: Encounter, *, members_lost: Sequence[str] = ()
) -> list[str]:
    """`episode` as the player reads it: the threshold, the crew's beliefs and what was committed,
    the turns' beats under their actors' names, the aftermath, and what was gained and lost."""
    names = piece_names(encounter)

    def name(piece: object) -> str:
        return names.get(str(piece), str(piece))

    lines = scene(encounter)
    lines += [f'- The crew believe: "{belief.wording}"' for belief in encounter.beliefs]
    for number, turn in enumerate(json_list(episode.get("turns")), start=1):
        lines += ["", f"### {turn.get('title') or f'Turn {number}'}", ""]
        lines += [
            f"- **{name(beat.get('actor'))}**: {beat.get('line') or ''}"
            for beat in json_list(turn.get("beats"))
        ]
    aftermath: _Json = episode.get("aftermath") or {}
    lines += ["", "### Afterwards", "", str(aftermath.get("epilogue") or ""), ""]
    lines += [
        f'- {name(said.get("member"))}: "{said.get("line") or ""}"'
        for said in json_list(aftermath.get("debrief"))
    ]
    lines += ["", "**Gained and lost**", "", *_gains_and_losses(episode, encounter, members_lost)]
    return lines


def _gains_and_losses(
    episode: _Json, encounter: Encounter, members_lost: Sequence[str]
) -> list[str]:
    """The game's aftermath list: each kept pick in its entry's words, on whom or what it fell,
    with the wound it lays; the items given to meet the ask; and each member the game lost."""
    names = piece_names(encounter)
    cards = {card.id: card.name for card in encounter.wound_cards}
    judgement: _Json = episode.get("judgement") or {}
    lines: list[str] = []
    for turn in json_list(judgement.get("turns")):
        picked = turn.get("consequence")
        entry = encounter.consequence(picked) if isinstance(picked, str) else None
        if entry is None:
            continue
        target = turn.get("target")
        on = f", {names.get(str(target), str(target))}" if target else ""
        verb = "Gained" if entry.severity == "good" else "Lost"
        wound = f" A new wound: {cards[entry.card]}." if entry.card in cards else ""
        lines.append(f"- {verb}{on}: {entry.name}{wound}")
    given = [names.get(str(item), str(item)) for item in judgement.get("spent_on_ask") or []]
    if given:
        lines.append(f"- Given to meet the threshold: {', '.join(given)}.")
    lines += [f"- {names.get(member, member)} is lost to the caravan." for member in members_lost]
    return lines or ["- Nothing gained or lost."]


# --- the reading file -----------------------------------------------------------------------------


def samples_text(samples: Sequence[Sample], content: Content, *, title: str) -> str:
    """The reading file: a short note, then each sample under its label and challenge's name."""
    lines = [
        f"# {title}",
        "",
        f"{len(samples)} episodes, each as a player would read it. The label above each one is a "
        "guide to the spread, not something the player sees.",
    ]
    encounters = {sample.case.id: build_encounter(sample.case, content) for sample in samples}
    for number, sample in enumerate(samples, start=1):
        encounter = encounters[sample.case.id]
        lines += ["", "---", "", f"## {number}. {sample.label}: {encounter.challenge.name}", ""]
        lines += player_pages(
            sample.record.episode or {}, encounter, members_lost=sample.record.members_lost
        )
    return "\n".join(lines) + "\n"


def write_samples(
    run_dir: Path, out: Path, *, count: int = DEFAULT_SAMPLES, seed: int = 0, arm: str | None = None
) -> Path:
    """Write the reading file for `run_dir`'s run to `out`, read with the content and cases the
    run used; `FileNotFoundError` for a folder that holds no run."""
    content, cases = run_inputs(run_dir)
    records = read_records(run_dir / CALLS_FILE, CallRecord)
    samples = choose_samples(records, cases, count=count, seed=seed, arm=arm)
    out.parent.mkdir(parents=True, exist_ok=True)
    text = samples_text(samples, content, title=f"Sample episodes: {run_dir.name}")
    out.write_text(text, encoding="utf-8")
    return out

"""The night before a threshold: its job slots, the two jobs, asking what a member remembers, and
exchanging items (the first-playable plan's questions 3 and 5-9, 13 and 21).

Each action is a pure function from one `RunState` to the next, or `NightRefused` with every
problem found, and every action is refused once the run has ended. A job takes effect as soon as
it is given and cannot be taken back. Set out ends the night: once the crew set out from it and
the threshold was left untold, it is `closed` (`run.aftermath.record_spend`) and takes no job or
ask, while an exchange stays free (questions 3 and 16). The rules read only the run's `Night`,
never an effect or a record: the consequences that land in the night are applied when it opens
(`run.aftermath`).

- Slots: two at a wild camp, three at a settlement, plus the job change carried in, never fewer
  than one. The camp after every third threshold is a settlement; there are no holy places.
- Scout: a member who is not wounded turns a part of the threshold ahead face-up, the one the
  player chose.
- Tend: a patient's wound becomes its scar. A wounded worker tends only themselves. It costs one
  item from the spares, or nothing while a good word is left to waive it; the player moves a held
  item to the spares first, since exchange is free.
- Ask: free, once a night, and the member asked works no job. They tell one clue of the rolled
  variant of a part still face-down, drawn from the seed, so it is always true.
- Exchange: free. A member takes a spare, swaps with another walking member, or puts their item
  down among the spares.
"""

from collections.abc import Iterator, Sequence

from narrative_rogue.content.library import Content
from narrative_rogue.content.models import SLOT_NAMES, SlotName
from narrative_rogue.run.roll import rng_for
from narrative_rogue.run.state import (
    CrewState,
    HeardClue,
    Job,
    RunState,
    ScoutJob,
    TendJob,
    ThresholdRoll,
)

__all__ = [
    "JOBS_AT_CAMP",
    "JOBS_AT_SETTLEMENT",
    "MIN_JOBS",
    "SETTLEMENT_EVERY",
    "NightRefused",
    "ask",
    "assign_job",
    "exchange",
    "is_settlement",
    "job_slots",
]

# Job slots at a wild camp and at a settlement's good hearth, and the fewest a night ever has.
JOBS_AT_CAMP = 2
JOBS_AT_SETTLEMENT = 3
MIN_JOBS = 1
# The camp after every third threshold is a settlement: after 3 and 6 on the 8-road.
SETTLEMENT_EVERY = 3


class NightRefused(Exception):
    """A night action the run cannot take, with every problem found."""

    def __init__(self, problems: Sequence[str]) -> None:
        self.problems = tuple(problems)
        super().__init__("; ".join(self.problems))


def is_settlement(position: int) -> bool:
    """Whether the camp before threshold `position` is a settlement: it follows every third."""
    return position > 0 and position % SETTLEMENT_EVERY == 0


def job_slots(state: RunState) -> int:
    """Tonight's job slots, the carried change included, never fewer than `MIN_JOBS`."""
    base = JOBS_AT_SETTLEMENT if is_settlement(state.position) else JOBS_AT_CAMP
    return max(base + state.night.job_change, MIN_JOBS)


def assign_job(state: RunState, content: Content, job: Job) -> RunState:
    """The run after `job` was worked tonight, or `NightRefused`."""
    _ahead(state)
    problems = [
        *_closed_problems(state),
        *_worker_problems(state, job.member),
        *_job_problems(state, job),
    ]
    if problems:
        raise NightRefused(problems)
    night = state.night.model_copy(update={"jobs": (*state.night.jobs, job)})
    match job:
        case ScoutJob():
            night = night.model_copy(update={"face_up": (*night.face_up, job.part)})
            return state.model_copy(update={"night": night})
        case TendJob():
            return _tended(state.model_copy(update={"night": night}), content, job)


def ask(state: RunState, content: Content, member_id: str) -> RunState:
    """The run after `member_id` was asked what they remember, or `NightRefused`."""
    threshold = _ahead(state)
    problems = [*_closed_problems(state), *_walking_problems(state, member_id, "be asked")]
    if state.night.asked is not None:
        problems.append(f"{state.night.asked!r} was asked tonight already; one ask a night")
    face_down: list[SlotName] = [slot for slot in SLOT_NAMES if slot not in state.night.face_up]
    if not face_down:
        problems.append("every part of the threshold ahead is face-up; nothing is left to ask")
    if problems:
        raise NightRefused(problems)
    clue = _drawn_clue(state, content, threshold, face_down)
    heard = HeardClue(member=member_id, clue=clue)
    night = state.night.model_copy(update={"clues": (*state.night.clues, heard)})
    return state.model_copy(update={"night": night})


def exchange(state: RunState, member_id: str, item: str | None) -> RunState:
    """The run after `member_id` came to hold `item` (None: nothing), or `NightRefused`. A spare
    is taken first, the held item going among the spares in its place; else the two swap with
    the walking member who holds it."""
    _ahead(state)
    problems = list(_walking_problems(state, member_id, "exchange items"))
    if problems:
        raise NightRefused(problems)
    member = _member(state, member_id)
    if member.item == item:
        raise NightRefused([f"{member_id!r} already holds {_named(item)}"])
    spares = list(state.spares)
    crew = {m.member: m for m in state.crew}
    if item is None or item in spares:
        if item is not None:
            spares.remove(item)
        if member.item is not None:
            spares.append(member.item)
    else:
        holder = next(
            (m for m in state.walking if m.item == item and m.member != member_id), None
        )
        if holder is None:
            raise NightRefused([f"{item!r} is neither among the spares nor held by a walker"])
        crew[holder.member] = holder.model_copy(update={"item": member.item})
    crew[member_id] = member.model_copy(update={"item": item})
    return state.model_copy(
        update={"crew": tuple(crew[m.member] for m in state.crew), "spares": tuple(spares)}
    )


def _ahead(state: RunState) -> ThresholdRoll:
    """The threshold the night comes before; `NightRefused` once the run has ended."""
    threshold = state.next_threshold
    if threshold is None:
        raise NightRefused(["the run has ended; there is no night before a threshold"])
    return threshold


def _closed_problems(state: RunState) -> Iterator[str]:
    """Set out ended the night: after an untold threshold no job or ask is taken."""
    if state.night.closed:
        yield "the crew have set out; the night is over, so no job or ask is taken"


def _member(state: RunState, member_id: str) -> CrewState:
    member = state.member(member_id)
    assert member is not None, "checked by _walking_problems"
    return member


def _named(item: str | None) -> str:
    return "nothing" if item is None else repr(item)


def _walking_problems(state: RunState, member_id: str, doing: str) -> Iterator[str]:
    member = state.member(member_id)
    if member is None:
        yield f"{member_id!r} is not in this run's crew"
    elif not member.walking:
        yield f"{member_id!r} stayed behind and cannot {doing}"


def _worker_problems(state: RunState, member_id: str) -> Iterator[str]:
    yield from _walking_problems(state, member_id, "work a job")
    if member_id in state.night.workers:
        yield f"{member_id!r} works a job tonight already"
    if len(state.night.jobs) >= job_slots(state):
        yield f"every job slot tonight is taken ({job_slots(state)})"


def _job_problems(state: RunState, job: Job) -> Iterator[str]:
    worker = state.member(job.member)
    wounded = worker is not None and bool(worker.wounds)
    match job:
        case ScoutJob():
            if job.part in state.night.face_up:
                yield f"the {job.part} part is face-up already"
            if wounded:
                yield f"{job.member!r} is wounded and may only tend themselves"
        case TendJob():
            if wounded and job.patient != job.member:
                yield f"{job.member!r} is wounded and may only tend themselves"
            yield from _patient_problems(state, job)
            yield from _payment_problems(state, job)


def _patient_problems(state: RunState, job: TendJob) -> Iterator[str]:
    patient = state.member(job.patient)
    if patient is None or not patient.walking:
        yield f"{job.patient!r} does not walk with the crew to be tended"
    elif job.wound not in patient.wounds:
        yield f"{job.patient!r} holds no {job.wound!r} wound to tend"


def _payment_problems(state: RunState, job: TendJob) -> Iterator[str]:
    waived = state.night.waivers_left > 0
    if waived and job.item is not None:
        yield f"a good word waives Tend's item tonight; {job.item!r} is not paid"
    elif not waived and job.item is None:
        yield "Tend costs an item from the spares, and no good word is left to waive it"
    elif job.item is not None and job.item not in state.spares:
        yield f"{job.item!r} is not among the spares; move it there to pay with it"


def _tended(state: RunState, content: Content, job: TendJob) -> RunState:
    """The patient's wound turned into its scar, and the item paid out of the spares."""
    card = content.wound_cards.get(job.wound)
    if card is None:
        raise NightRefused([f"the content no longer has the wound card {job.wound!r}"])
    patient = _member(state, job.patient)
    wounds = list(patient.wounds)
    wounds.remove(job.wound)
    tended = patient.model_copy(
        update={"wounds": tuple(wounds), "scars": (*patient.scars, card.scar.id)}
    )
    spares = list(state.spares)
    if job.item is not None:
        spares.remove(job.item)
    return state.model_copy(
        update={
            "crew": tuple(tended if m.member == job.patient else m for m in state.crew),
            "spares": tuple(spares),
        }
    )


def _drawn_clue(
    state: RunState, content: Content, threshold: ThresholdRoll, face_down: list[SlotName]
) -> str:
    """One clue of a face-down part's rolled variant: the part first, then the clue, so a
    variant with two clues is not favoured."""
    rng = rng_for(state.seed, state.position, "ask")
    variant_id = threshold.rolled.of(rng.choice(face_down))
    variant = content.variants.get(variant_id)
    if variant is None:
        raise NightRefused([f"the content no longer has the variant {variant_id!r}"])
    return rng.choice(variant.clues).id

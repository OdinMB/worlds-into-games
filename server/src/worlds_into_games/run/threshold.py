"""Turning the player's Set out into the arbiter's setup for the run's next threshold.

First the run's own rules, which only the run can check: the run goes on, each member sent
forward walks with this crew and is sent once, a member carries only the one item they hold, the
same item id goes forward at most once, at most one custom is sworn, and the rite and customs
are ones the run has learned. Then the setup is built from the run as it stands: the walking crew
as the roster; what the crew know of this threshold as beliefs (the clues recon told of it, the
rumours heard on the road, and the parts recon turned face-up; ADR-0031); and the run-tied hook,
drawn from the seed among every (hook, subject) pair that holds (`arbiter.hook_subjects`), else
the challenge's `nobody` hook. Last, the arbiter's own check, whose problems join the same
refusal, which also catches any id the content no longer has.
"""

from collections import Counter
from collections.abc import Iterator

from worlds_into_games.arbiter import (
    Beliefs,
    EncounterSetup,
    ForwardPick,
    Loadout,
    RosterEntry,
    find_setup_problems,
    hook_subjects,
)
from worlds_into_games.content.library import Content
from worlds_into_games.run.refused import RunRefused
from worlds_into_games.run.roll import rng_for
from worlds_into_games.run.state import RunState, SetOut, ThresholdRoll

__all__ = ["MAX_CUSTOMS", "LoadoutRefused", "encounter_setup"]

# Customs the crew may swear at one threshold.
MAX_CUSTOMS = 1


class LoadoutRefused(RunRefused):
    """A Set out the run or the arbiter cannot take, with every problem found."""


def encounter_setup(state: RunState, content: Content, set_out: SetOut) -> EncounterSetup:
    """The arbiter's setup for the next threshold under `set_out`, or `LoadoutRefused`."""
    threshold = state.next_threshold
    if threshold is None:
        raise LoadoutRefused(["the run has ended; there is no threshold ahead"])
    problems = list(_run_problems(state, content, set_out))
    if problems:
        raise LoadoutRefused(problems)
    setup = _with_hook(state, content, threshold, _unhooked(state, threshold, set_out))
    problems = find_setup_problems(content, setup)
    if problems:
        raise LoadoutRefused(problems)
    return setup


def _run_problems(state: RunState, content: Content, set_out: SetOut) -> Iterator[str]:
    yield from _forward_problems(state, set_out)
    yield from _rite_and_custom_problems(state, content, set_out)


def _forward_problems(state: RunState, set_out: SetOut) -> Iterator[str]:
    """Who is sent forward, and what they carry."""
    counts = Counter(choice.member for choice in set_out.forward)
    for member_id, count in counts.items():
        if count > 1:
            yield f"{member_id!r} is sent forward twice"
    carried: list[str] = []
    for choice in set_out.forward:
        member = state.member(choice.member)
        if member is None:
            yield f"{choice.member!r} is not in this run's crew"
            continue
        if not member.walking:
            yield f"{choice.member!r} stayed behind and cannot step forward"
        if choice.carries_item:
            if member.item is None:
                yield f"{choice.member!r} holds no item to carry"
            else:
                carried.append(member.item)
    for item_id, count in Counter(carried).items():
        if count > 1:
            yield f"the item {item_id!r} goes forward twice; one of a kind per threshold"


def _rite_and_custom_problems(
    state: RunState, content: Content, set_out: SetOut
) -> Iterator[str]:
    """The rite performed and the customs sworn: as many as the rules allow, all learned. The
    arbiter's own check, which follows, knows only the content, not what this run learned."""
    words = content.setting.words
    if len(set_out.customs) > MAX_CUSTOMS:
        yield f"{len(set_out.customs)} {words.customs} are sworn; at most one may be"
    if set_out.rite is not None and set_out.rite not in state.rites:
        yield f"the crew have not learned the {words.the_rite} {set_out.rite!r}"
    for custom in set_out.customs:
        if custom not in state.customs:
            yield f"the crew have not learned the {words.the_custom} {custom!r}"


def _unhooked(state: RunState, threshold: ThresholdRoll, set_out: SetOut) -> EncounterSetup:
    """The setup without its hook: the run's rules have passed, so every forward member is in
    the crew and holds what they carry."""

    def items(member_id: str, carries: bool) -> tuple[str, ...]:
        member = state.member(member_id)
        return (member.item,) if carries and member and member.item else ()

    return EncounterSetup(
        challenge=threshold.challenge,
        rolled=threshold.rolled,
        conditions=threshold.conditions,
        roster=tuple(
            RosterEntry(member=member.member, wounds=member.wounds, scars=member.scars)
            for member in state.walking
        ),
        beliefs=Beliefs(
            clues=tuple(known.clue for known in state.clues_at(state.position)),
            rumours=threshold.rumours,
            scouted=tuple(face.part for face in state.face_up_at(state.position)),
        ),
        loadout=Loadout(
            forward=tuple(
                ForwardPick(
                    member=choice.member,
                    stance=choice.stance,
                    items=items(choice.member, choice.carries_item),
                )
                for choice in set_out.forward
            ),
            rite=set_out.rite,
            customs=set_out.customs,
        ),
    )


def _with_hook(
    state: RunState, content: Content, threshold: ThresholdRoll, setup: EncounterSetup
) -> EncounterSetup:
    """The setup with its run-tied hook: one (hook, subject) pair that holds, drawn from the
    seed; else the challenge's `nobody` hook; else none. A challenge the content lost takes no
    hook, and the arbiter's check names it."""
    challenge = content.challenges.get(threshold.challenge)
    if challenge is None:
        return setup
    pairs = [
        (hook.id, subject)
        for hook in challenge.hooks
        if hook.requirement != "nobody"
        for subject in hook_subjects(content, setup, hook.id)
    ]
    if pairs:
        hook, subject = rng_for(state.seed, state.position, "hook").choice(pairs)
        return setup.model_copy(update={"hook": hook, "hook_subject": subject})
    fallback = next((hook.id for hook in challenge.hooks if hook.requirement == "nobody"), None)
    return setup.model_copy(update={"hook": fallback, "hook_subject": None})

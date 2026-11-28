"""Exchanging items: who in the crew holds what (the first-playable plan's questions 3 and 16).

Exchange is part of setting the loadout: free at any time before the run ends, at a resting place
or not, closed or open. A member takes a spare, the item they held going among the spares in its
place; swaps with another walking member who holds the item; or puts their item down among the
spares. A pure function from one `RunState` to the next, or `ExchangeRefused` with every problem
found.
"""

from collections.abc import Iterator, Sequence

from narrative_rogue.run.state import RunState

__all__ = ["ExchangeRefused", "exchange", "walking_problems"]


class ExchangeRefused(Exception):
    """An exchange the run cannot take, with every problem found."""

    def __init__(self, problems: Sequence[str]) -> None:
        self.problems = tuple(problems)
        super().__init__("; ".join(self.problems))


def walking_problems(state: RunState, member_id: str, doing: str) -> Iterator[str]:
    """Why `member_id` cannot do something that needs a member walking with the crew, if they
    cannot: they are not in the crew, or they stayed behind. `doing` completes "cannot ..."."""
    member = state.member(member_id)
    if member is None:
        yield f"{member_id!r} is not in this run's crew"
    elif not member.walking:
        yield f"{member_id!r} stayed behind and cannot {doing}"


def exchange(state: RunState, member_id: str, item: str | None) -> RunState:
    """The run after `member_id` came to hold `item` (None: nothing), or `ExchangeRefused`. A spare
    is taken first, the held item going among the spares in its place; else the two swap with
    the walking member who holds it."""
    if state.next_threshold is None:
        raise ExchangeRefused(["the run has ended; nothing is exchanged any more"])
    problems = list(walking_problems(state, member_id, "exchange items"))
    member = state.member(member_id)
    if problems or member is None:
        raise ExchangeRefused(problems)
    if member.item == item:
        raise ExchangeRefused([f"{member_id!r} already holds {_named(item)}"])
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
            raise ExchangeRefused([f"{item!r} is neither among the spares nor held by a walker"])
        crew[holder.member] = holder.model_copy(update={"item": member.item})
    crew[member_id] = member.model_copy(update={"item": item})
    return state.model_copy(
        update={"crew": tuple(crew[m.member] for m in state.crew), "spares": tuple(spares)}
    )


def _named(item: str | None) -> str:
    return "nothing" if item is None else repr(item)

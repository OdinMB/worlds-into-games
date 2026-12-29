"""A run rolled on content that has since lost some of its ids.

The content is fixed at ship, but a run outlives a release: a run saved on one build is read
by the next. A changed content hash alone is no reason to drop a run, since most changes keep
every id (`api.loaded_run` only warns of it). What makes a run dead is an id it still stands on that
its world's content no longer has: the run's projection looks those up strictly
(`api.views.run`), and the arbiter's check refuses every Set out that names one.
"""

from collections.abc import Iterator, Mapping

from worlds_into_games.content.library import Content
from worlds_into_games.content.models import SLOT_NAMES
from worlds_into_games.run.state import RunState

__all__ = ["missing_ids"]


def missing_ids(state: RunState, content: Content) -> tuple[str, ...]:
    """Each id the run still stands on that `content` lacks, once, in the order the run names
    them; empty for a run the content can still show and play."""
    missing = (piece_id for piece_id, pieces in _stood_on(state, content) if piece_id not in pieces)
    return tuple(dict.fromkeys(missing))


def _stood_on(state: RunState, content: Content) -> Iterator[tuple[str, Mapping[str, object]]]:
    """Every id the run still stands on, with the lookup of its kind: the road ahead (each
    threshold's challenge, rolled parts, conditions, rumours and resting place), the crew (who,
    what they hold, their wounds and scars), the spares, the rites and customs known, the visit
    open now and the clues heard about the road ahead. A crossed threshold's record, and a clue
    heard about one, are left out: the History reads them by name where the content still has
    one, and by id or not at all where it does not."""
    for threshold in state.road[state.position :]:
        yield threshold.challenge, content.challenges
        yield from ((threshold.rolled.of(slot), content.variants) for slot in SLOT_NAMES)
        yield from ((condition, content.conditions) for condition in threshold.conditions)
        yield from ((rumour, content.rumours) for rumour in threshold.rumours)
        if threshold.rest is not None:
            yield threshold.rest, content.resting_places
    for member in state.crew:
        yield member.member, content.crew
        if member.item is not None:
            yield member.item, content.items
        yield from ((wound, content.wound_cards) for wound in member.wounds)
        yield from ((scar, content.traits) for scar in member.scars)
    yield from ((spare, content.items) for spare in state.spares)
    yield from ((rite, content.rites) for rite in state.rites)
    yield from ((custom, content.customs) for custom in state.customs)
    if state.rest is not None:
        yield state.rest.place, content.resting_places
    yield from (
        (known.clue, content.clues) for known in state.clues if known.threshold >= state.position
    )

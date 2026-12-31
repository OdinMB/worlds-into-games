"""How a telling ends (ADR-0019): its outcome applied to the run (or, for an untold one, its spend
recorded), the run saved, and `told` or `untold` published with the run view.

Nothing raised on that path leaves a listener hanging: it is logged with its traceback and the
telling ends as `untold`, with the run as saved where its outcome was, else as it was with only the
calls' spend recorded, so the spend cap per run counts a paid call unless no save goes through at
all. A save that fails is tried once more first, since the story is paid for and mostly read by
then.

The run's spend reaches the log here: each telling logs its threshold's calls and dollars with the
run's total so far, and a run that ends logs one line with its whole spend (`log_run_end`, which
the route that ends a run on the player's word calls too).
"""

from loguru import logger

from worlds_into_games.api.feed import TellingFeed
from worlds_into_games.api.store_calls import in_thread
from worlds_into_games.api.views import told_event, untold_event
from worlds_into_games.arbiter import EncounterSetup
from worlds_into_games.content.library import Content
from worlds_into_games.run.aftermath import apply_resolution, record_spend
from worlds_into_games.run.state import RunState, SetOut
from worlds_into_games.run.store import RunStore
from worlds_into_games.run.telling import Told, Untold

__all__ = ["end_broken_telling", "end_telling", "log_run_end"]


def log_run_end(state: RunState) -> None:
    """The one line a run's end leaves in the log, whichever way it ended: its reason, the
    thresholds crossed and the run's whole spend; none for a run still open. Unreported calls make
    the dollars a lower bound, as on each threshold's line."""
    ended = state.ended
    if ended is None:
        return
    spend = state.spend
    logger.info(
        "Run {} ended ({}) after {} threshold(s): {} call(s), ${:.6f}, {} unreported",
        state.id,
        ended.reason,
        len(state.history),
        spend.calls,
        spend.dollars,
        spend.unreported,
    )


async def end_telling(
    state: RunState,
    setup: EncounterSetup,
    set_out: SetOut,
    outcome: Told | Untold,
    *,
    store: RunStore,
    content: Content,
    feed: TellingFeed,
) -> bool:
    """Apply `outcome` to `state`, the run as it set out, save it and publish it; whether the player
    was shown the story as told. Called inside the run's hold."""
    saved: RunState | None = None
    try:
        _log_spend(state, outcome)
        after = _after(state, setup, set_out, outcome)
        await _save(store, after)
        saved = after
        log_run_end(after)
        if isinstance(outcome, Told):
            feed.publish(*told_event(after, content))
            return True
        feed.publish(*untold_event(after, content, outcome.failure))
    except Exception:
        logger.exception("Telling of run {} threshold {} failed", state.id, state.position)
        shown = saved or await _with_spend_only(store, state, outcome)
        feed.publish(*untold_event(shown, content, "error"))
    return False


async def end_broken_telling(
    state: RunState, *, store: RunStore, content: Content, feed: TellingFeed
) -> None:
    """End a telling that broke before it had an outcome: `untold`, with the run as last saved.
    Called inside the run's hold."""
    feed.publish(*untold_event(await _last_saved(store, state), content, "error"))


def _after(
    state: RunState, setup: EncounterSetup, set_out: SetOut, outcome: Told | Untold
) -> RunState:
    """The run after the telling: across the threshold, or before it still and only poorer."""
    if isinstance(outcome, Untold):
        return record_spend(state, outcome.spend)
    return apply_resolution(
        state,
        setup,
        set_out,
        outcome.resolution,
        attempts=outcome.attempts,
        spend=outcome.spend,
    )


async def _save(store: RunStore, state: RunState) -> None:
    """Save the run, a second time where the first fails. A save replaces the whole run and nobody
    else changes it inside the hold, so saving twice does no harm."""
    try:
        await in_thread(store.save, state)
    except Exception:
        logger.opt(exception=True).warning("Run {} was not saved; trying once more", state.id)
        await in_thread(store.save, state)


async def _with_spend_only(store: RunStore, state: RunState, outcome: Told | Untold) -> RunState:
    """The run as it was with the calls' spend recorded and saved, and no resolution applied, so
    the spend cap counts calls that were paid for; as last saved if that save fails too."""
    spent = record_spend(state, outcome.spend)
    try:
        await in_thread(store.save, spent)
    except Exception:
        logger.exception("Run {} could not record the spend of its failed telling", state.id)
        return await _last_saved(store, state)
    return spent


async def _last_saved(store: RunStore, state: RunState) -> RunState:
    """The run as the store has it, or as it was where it cannot be read."""
    try:
        return await in_thread(store.load, state.id)
    except Exception:
        logger.exception("Run {} could not be read back; showing it as it was", state.id)
        return state


def _log_spend(state: RunState, outcome: Told | Untold) -> None:
    """The one line each telling leaves in the log: how it went, what its calls cost, and the
    run's total with them."""
    total = state.spend.plus(outcome.spend)
    logger.info(
        "Run {} threshold {}: {} after {} attempt(s), {} call(s), ${:.6f}, {} unreported;"
        " the run so far {} call(s), ${:.6f}, {} unreported",
        state.id,
        state.position,
        "told" if isinstance(outcome, Told) else f"untold ({outcome.failure})",
        outcome.attempts,
        outcome.spend.calls,
        outcome.spend.dollars,
        outcome.spend.unreported,
        total.calls,
        total.dollars,
        total.unreported,
    )

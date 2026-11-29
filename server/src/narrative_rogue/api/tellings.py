"""The tellings in progress, and the task that carries a Set out to a saved run (ADR-0019).

A Set out hands its telling to `Tellings`, built once in the app's lifespan. Each run has at
most one telling task at a time, held here by a strong reference so it is never collected
mid-call, and its `TellingFeed`, kept until the run's next Set out so a reloaded page can follow
the story again. A closed tab does not stop the task: it tells the threshold, applies the outcome
(or records the spend of an untold one), saves the run, publishes `told` or `untold` with the run
view, and closes the feed. The run file changes only then, so a restart mid-story leaves the run
before its threshold with nothing lost but the call. Any exception on that path is logged with its
traceback and ends the telling as `untold`, so no listener hangs: with the run as saved where its
outcome was, else, once the model was called, as it was with only the calls' spend recorded, so
the spend cap per run never misses a paid call; else as last saved.

The run's spend reaches the log here: each telling logs its threshold's calls and dollars with
the run's total so far, and a run that ends logs one line with its whole spend (`log_run_end`,
which the route that ends a run on the player's word calls too).
"""

import asyncio
from collections.abc import Sequence

from loguru import logger

from narrative_rogue.api.feed import TellingFeed
from narrative_rogue.api.stand_ins import ModelFor
from narrative_rogue.api.views import part_event, told_event, untold_event
from narrative_rogue.arbiter import Encounter, EncounterSetup, ShownPart, assemble_encounter
from narrative_rogue.content.library import Content
from narrative_rogue.run.aftermath import apply_resolution, record_spend
from narrative_rogue.run.state import RunState, SetOut
from narrative_rogue.run.store import RunStore
from narrative_rogue.run.telling import RETRY_PAUSES_S, ModelFactory, Retold, Told, Untold, tell

__all__ = ["TellingRunning", "Tellings", "log_run_end"]


class TellingRunning(Exception):
    """The run's threshold is being told already."""


def log_run_end(state: RunState) -> None:
    """The one line a run's end leaves in the log, whichever way it ended: its reason, the
    thresholds crossed and the run's whole spend. Unreported calls make the dollars a lower
    bound, as on each threshold's line."""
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


class Tellings:
    """The running tellings. `model_for` builds each attempt's model from its seed, or is None
    for the live arbiter; `retry_pauses` are the pauses after a timeout or transport error."""

    def __init__(
        self,
        store: RunStore,
        content: Content,
        model_for: ModelFor | None,
        *,
        retry_pauses: Sequence[float] = RETRY_PAUSES_S,
    ) -> None:
        self._store = store
        self._content = content
        self._model_for = model_for
        self._retry_pauses = tuple(retry_pauses)
        self._tasks: dict[str, asyncio.Task[None]] = {}
        self._feeds: dict[str, TellingFeed] = {}

    def is_running(self, run_id: str) -> bool:
        return run_id in self._tasks

    def feed(self, run_id: str) -> TellingFeed | None:
        """The run's latest telling's feed, running or closed; None before its first Set out."""
        return self._feeds.get(run_id)

    def start(self, state: RunState, setup: EncounterSetup, set_out: SetOut) -> None:
        """Tell the run's next threshold as `setup`, which `run.threshold.encounter_setup` built
        from `set_out`. Synchronous, so the check and the start cannot interleave with another
        Set out on the event loop; `TellingRunning` if one is under way."""
        if self.is_running(state.id):
            raise TellingRunning(state.id)
        encounter = assemble_encounter(self._content, setup)
        feed = TellingFeed()
        self._feeds[state.id] = feed
        self._tasks[state.id] = asyncio.create_task(
            self._carry(state, setup, set_out, encounter, feed),
            name=f"telling {state.id} threshold {state.position}",
        )

    async def close(self) -> None:
        """Cancel every running telling and wait for each to finish."""
        tasks = list(self._tasks.values())
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)

    async def _carry(
        self,
        state: RunState,
        setup: EncounterSetup,
        set_out: SetOut,
        encounter: Encounter,
        feed: TellingFeed,
    ) -> None:
        def publish(part: ShownPart | Retold) -> None:
            feed.publish(*part_event(part))

        outcome: Told | Untold | None = None
        saved: RunState | None = None
        try:
            outcome = await tell(
                encounter,
                model_for=self._attempts_of(state),
                publish=publish,
                pauses=self._retry_pauses,
            )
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
            if isinstance(outcome, Told):
                after = apply_resolution(
                    state,
                    setup,
                    set_out,
                    outcome.resolution,
                    attempts=outcome.attempts,
                    spend=outcome.spend,
                )
                self._store.save(after)
                saved = after
                if after.ended is not None:
                    log_run_end(after)
                feed.publish(*told_event(after, self._content))
            else:
                after = record_spend(state, outcome.spend)
                self._store.save(after)
                saved = after
                feed.publish(*untold_event(after, self._content, outcome.failure))
        except Exception:
            logger.exception("Telling of run {} threshold {} failed", state.id, state.position)
            shown = self._after_failure(state, outcome, saved)
            feed.publish(*untold_event(shown, self._content, "error"))
        finally:
            feed.close()
            self._tasks.pop(state.id, None)

    def _attempts_of(self, state: RunState) -> ModelFactory | None:
        """Each attempt's model, seeded by the run, its threshold and the attempt, so a
        rehearsal tells the same story again for the same run."""
        model_for = self._model_for
        if model_for is None:
            return None
        index = state.position
        return lambda encounter, attempt: model_for(
            encounter, f"{state.seed}:{index}:rehearsal:{attempt}"
        )

    def _after_failure(
        self, state: RunState, outcome: Told | Untold | None, saved: RunState | None
    ) -> RunState:
        """The run to show once its telling failed with an exception. The run as saved, if its
        outcome was. Otherwise, once the model was called, the run as it was with the calls'
        spend recorded and saved, and no resolution applied, so the spend cap counts calls that
        were paid for (as last saved if that save fails too). Before any call, as last saved."""
        if saved is not None:
            return saved
        if outcome is None:
            return self._last_saved(state)
        spent = record_spend(state, outcome.spend)
        try:
            self._store.save(spent)
        except Exception:
            logger.exception("Run {} could not record the spend of its failed telling", state.id)
            return self._last_saved(state)
        return spent

    def _last_saved(self, state: RunState) -> RunState:
        try:
            return self._store.load(state.id)
        except Exception:
            logger.exception("Run {} could not be read back; showing it as it was", state.id)
            return state

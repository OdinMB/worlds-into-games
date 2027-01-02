"""The tellings in progress, the task that carries a Set out to a saved run (ADR-0019), and the
hold that keeps two changes of one run apart (ADR-0047).

A Set out hands its telling to `Tellings`, built once in the app's lifespan. Each run has at
most one telling task at a time, held here by a strong reference so it is never collected
mid-call, and its `TellingFeed`, kept until the run's next Set out so a reloaded page can follow
the story again, or until `KEPT_FEEDS` other stories have ended since. A closed tab does not stop
the task: it tells the threshold, ends the telling (`api.telling_end`: the outcome applied, the run
saved, `told` or `untold` published) and closes the feed, whatever goes wrong, so no listener
hangs. The saved run changes only then, so a restart mid-story leaves the run before its threshold
with nothing lost but the call.

The store is called in worker threads, so anything may run between a run's load and its save.
Whoever loads a run therefore takes its hold first and keeps it to the save, or to the check
whether the run is being told. A telling is told outside the hold, for the minute it takes, while
`is_running` keeps changes away, and takes it to end: apply, save, publish, and leave the running
tellings before anyone who waited for the hold goes on.
"""

import asyncio
from collections.abc import Mapping, Sequence
from weakref import WeakValueDictionary

from loguru import logger

from worlds_into_games.alerts.kinds import AlertKind
from worlds_into_games.alerts.owner import NO_ALERTS, Alerts
from worlds_into_games.api.feed import TellingFeed
from worlds_into_games.api.stand_ins import ModelFor
from worlds_into_games.api.telling_end import end_broken_telling, end_telling
from worlds_into_games.api.views import part_event
from worlds_into_games.arbiter import Encounter, EncounterSetup, ShownPart, assemble_encounter
from worlds_into_games.content.library import Content
from worlds_into_games.run.state import RunState, SetOut
from worlds_into_games.run.store import RunStore
from worlds_into_games.run.telling import RETRY_PAUSES_S, ModelFactory, Told, Untold, tell
from worlds_into_games.run.untold import Retold

__all__ = ["TellingRunning", "Tellings"]


# The closed feeds kept, over all runs, the last to close: whole stories in memory, for a page that
# reloads soon after. Past them the page reads the run again, which has the story once it was told.
# Must be above zero: `[:-0]` is empty, so nothing would be dropped.
KEPT_FEEDS = 200


class TellingRunning(Exception):
    """The run's threshold is being told already."""


class Tellings:
    """The running tellings and the holds on their runs. Each run is told in its own world, one of
    `worlds`, which the caller has checked it is (`api.loaded_run`; ADR-0064). `model_for` builds
    each attempt's model from its seed, or is None for the live arbiter; `retry_pauses` are the
    pauses after a timeout or transport error; `alerts` hears of each telling that ends whether its
    story was told, and of each run its first told story."""

    def __init__(
        self,
        store: RunStore,
        worlds: Mapping[str, Content],
        model_for: ModelFor | None,
        *,
        retry_pauses: Sequence[float] = RETRY_PAUSES_S,
        alerts: Alerts = NO_ALERTS,
    ) -> None:
        self._store = store
        self._worlds = worlds
        self._model_for = model_for
        self._retry_pauses = tuple(retry_pauses)
        self._alerts = alerts
        self._tasks: dict[str, asyncio.Task[None]] = {}
        self._feeds: dict[str, TellingFeed] = {}
        # The runs whose telling is over and is being applied and saved: shutdown waits for these.
        self._finishing: set[str] = set()
        # A lock lives as long as somebody holds it or waits for it, so none outlives its use.
        self._holds: WeakValueDictionary[str, asyncio.Lock] = WeakValueDictionary()

    def hold(self, run_id: str) -> asyncio.Lock:
        """The run's lock, the same one for everybody who asks while it is in use: `async with`
        it around loading the run, whatever is decided from it, and its save. It cannot be taken
        twice, so nothing called inside may take it again."""
        lock = self._holds.get(run_id)
        if lock is None:
            lock = asyncio.Lock()
            self._holds[run_id] = lock
        return lock

    def is_running(self, run_id: str) -> bool:
        return run_id in self._tasks

    def feed(self, run_id: str) -> TellingFeed | None:
        """The run's latest telling's feed, running or closed; None before its first Set out, and
        once `KEPT_FEEDS` others have closed after it."""
        return self._feeds.get(run_id)

    def start(self, state: RunState, setup: EncounterSetup, set_out: SetOut) -> None:
        """Tell the run's next threshold as `setup`, which `run.threshold.encounter_setup` built
        from `set_out`. The caller has the run's hold since it loaded `state`, so no other Set out
        has told this threshold since; `TellingRunning` if one is telling it now."""
        if self.is_running(state.id):
            raise TellingRunning(state.id)
        encounter = assemble_encounter(self._worlds[state.world], setup)
        feed = TellingFeed()
        self._feeds[state.id] = feed
        self._tasks[state.id] = asyncio.create_task(
            self._carry(state, setup, set_out, encounter, feed),
            name=f"telling {state.id} threshold {state.position}",
        )

    async def close(self) -> None:
        """Cancel every telling the model is still writing, and wait for all to end: one that is
        over, and paid for, is saved first."""
        tasks = dict(self._tasks)
        for run_id, task in tasks.items():
            if run_id not in self._finishing:
                task.cancel()
        await asyncio.gather(*tasks.values(), return_exceptions=True)
        # A task cancelled before its first step never ran, so it has not left by itself.
        for run_id in list(self._tasks):
            self._leave(run_id)

    async def _carry(
        self,
        state: RunState,
        setup: EncounterSetup,
        set_out: SetOut,
        encounter: Encounter,
        feed: TellingFeed,
    ) -> None:
        """Tell the threshold, then finish the telling. Nothing awaits between the end of `tell`
        and the mark that shutdown must wait for this run, nor between `_finish` letting go of the
        hold and leaving the running tellings."""

        def publish(part: ShownPart | Retold) -> None:
            feed.publish(*part_event(part))

        outcome: Told | Untold | None = None
        try:
            try:
                outcome = await tell(
                    encounter,
                    model_for=self._attempts_of(state),
                    publish=publish,
                    pauses=self._retry_pauses,
                )
            except Exception:
                logger.exception(
                    "Telling of run {} threshold {} broke", state.id, state.position
                )
            self._finishing.add(state.id)
            await self._finish(state, setup, set_out, outcome, feed)
        finally:
            self._leave(state.id)

    def _leave(self, run_id: str) -> None:
        """The run's telling is over: close its feed, which stands last among the closed ones from
        here on, and take it off the running tellings. Only closed feeds make room, so a telling
        that runs is never dropped, however long it takes."""
        feed = self._feeds.pop(run_id)
        feed.close()
        self._feeds[run_id] = feed
        closed = [run for run, kept in self._feeds.items() if kept.closed]
        for run in closed[:-KEPT_FEEDS]:
            del self._feeds[run]
        self._finishing.discard(run_id)
        self._tasks.pop(run_id, None)

    async def _finish(
        self,
        state: RunState,
        setup: EncounterSetup,
        set_out: SetOut,
        outcome: Told | Untold | None,
        feed: TellingFeed,
    ) -> None:
        """End the telling under the run's hold, then tell the owner whether the story reached the
        player, and of a run's first one that somebody plays: a run merely started may be a
        crawler's. `outcome` is None where `tell` itself failed."""
        store, content = self._store, self._worlds[state.world]
        told = False
        try:
            async with self.hold(state.id):
                if outcome is None:
                    await end_broken_telling(state, store=store, content=content, feed=feed)
                else:
                    told = await end_telling(
                        state, setup, set_out, outcome, store=store, content=content, feed=feed
                    )
        except Exception:
            logger.exception(
                "The end of run {} threshold {} could not be shown", state.id, state.position
            )
        if told:
            self._alerts.recovered(AlertKind.stories_failing)
            if not state.history:
                self._alerts.notify(AlertKind.run_played)
        else:
            self._alerts.notify(AlertKind.stories_failing)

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
